import json
import os
import tempfile
import unittest
from unittest.mock import patch

import httpx
from dotenv import dotenv_values
from openai import AsyncOpenAI
from starlette.testclient import TestClient

import main
import document_retrieval as retrieval


class RuntimeTests(unittest.TestCase):
    def test_required_env_uses_first_configured_name(self):
        with patch.dict(os.environ, {"PRIMARY": " custom-deployment ", "FALLBACK": "legacy"}, clear=True):
            self.assertEqual(main.required_env("PRIMARY", "FALLBACK"), "custom-deployment")

    def test_required_env_skips_empty_and_placeholder_values(self):
        for value in ("", " ", "${DEPLOYMENT}", "<deployment-name>"):
            with self.subTest(value=value), patch.dict(
                os.environ, {"PRIMARY": value, "FALLBACK": "actual-deployment"}, clear=True
            ):
                self.assertEqual(main.required_env("PRIMARY", "FALLBACK"), "actual-deployment")

    def test_required_env_fails_explicitly_without_a_deployment(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "PRIMARY, FALLBACK"):
                main.required_env("PRIMARY", "FALLBACK")

    def test_instructions_include_full_prompt_and_all_skills(self):
        expected = (
            (main.PROMPT_DIR / "postpilot.system.md").read_text(encoding="utf-8").strip()
            + "\n\n"
            + (main.SKILL_DIR / "ict-campus-materials" / "SKILL.md").read_text(encoding="utf-8").strip()
            + "\n\n"
            + (main.SKILL_DIR / "exam-preparation" / "SKILL.md").read_text(encoding="utf-8").strip()
            + "\n\n"
            + (main.SKILL_DIR / "usage-boundaries" / "SKILL.md").read_text(encoding="utf-8").strip()
        )
        self.assertEqual(main.build_instructions(), expected)

    def test_missing_prompt_is_not_silently_ignored(self):
        with self.assertRaises(FileNotFoundError):
            main.load_prompt("missing-prompt.md")

    def test_missing_exam_skill_fails_explicitly(self):
        with patch.object(
            main, "load_skill", side_effect=["material policy", FileNotFoundError("exam-preparation")]
        ) as load_skill:
            with self.assertRaises(FileNotFoundError):
                main.build_instructions()
        self.assertEqual(load_skill.call_args.args, ("exam-preparation",))

    def test_missing_usage_skill_fails_explicitly(self):
        with patch.object(
            main,
            "load_skill",
            side_effect=["material policy", "exam policy", FileNotFoundError("usage-boundaries")],
        ) as load_skill:
            with self.assertRaises(FileNotFoundError):
                main.build_instructions()
        self.assertEqual(load_skill.call_args.args, ("usage-boundaries",))

    def test_exam_skill_has_matching_name_and_discoverable_triggers(self):
        skill = main.load_skill("exam-preparation")
        metadata = skill.split("---", 2)[1]
        self.assertIn("name: exam-preparation", metadata)
        self.assertIn("description: Use when", metadata)
        for trigger in ("mock exams", "knowledge checks", "standalone courses"):
            self.assertIn(trigger, metadata)

    def test_module_source_policy_uses_indexed_description_folder(self):
        for text in (
            main.load_prompt("postpilot.system.md"),
            main.load_skill("ict-campus-materials"),
            main.load_skill("exam-preparation"),
        ):
            self.assertIn("000 Modulbeschrieb", text)
        skill = main.load_skill("exam-preparation")
        self.assertIn("000 Modulbeschrieb 187", skill)
        self.assertIn("not an enforced folder filter", skill)

    def test_instructions_match_question_language_and_preserve_original_quotes(self):
        instructions = main.build_instructions()
        self.assertIn("answer English questions in English and German questions in German", instructions)
        self.assertIn('informal "du"', instructions)
        self.assertIn("Keep direct quotations verbatim in the document's original language", instructions)
        self.assertIn("preserving German search terms", instructions)

    def test_example_targets_astra_deployment(self):
        example = dotenv_values(main.PROMPT_DIR.parent.parent / ".env.example")
        self.assertEqual(example["AZURE_AI_MODEL_DEPLOYMENT_NAME"], "gpt-6.2-astra")

    def test_agent_wires_configured_model_instructions_and_search(self):
        for model_variable in ("AZURE_AI_MODEL_DEPLOYMENT_NAME", "MODEL_DEPLOYMENT_NAME"):
            with (
                self.subTest(model_variable=model_variable),
                patch.dict(
                    os.environ,
                    {
                        "FOUNDRY_PROJECT_ENDPOINT": "https://example.test/api/projects/test",
                        model_variable: "my-astra-deployment",
                    },
                    clear=True,
                ),
                patch.object(main, "ProjectChatClient") as client,
                patch.object(main, "Agent") as agent,
            ):
                result = main.create_agent()

                client.assert_called_once_with("https://example.test/api/projects/test", "my-astra-deployment")
                options = agent.call_args.kwargs
                self.assertEqual(options["instructions"], main.build_instructions())
                self.assertNotIn("tools", options)
                self.assertIsInstance(options["context_providers"][-1], main.CourseMaterialContext)
                self.assertEqual(options["name"], "postpilot")
                self.assertNotIn("middleware", options)
                self.assertEqual(options["default_options"], {"store": False})
                self.assertIs(result, agent.return_value)

    def test_missing_model_deployment_fails_before_client_creation(self):
        with patch.dict(
            os.environ,
            {"FOUNDRY_PROJECT_ENDPOINT": "https://example.test"},
            clear=True,
        ), patch.object(main, "ProjectChatClient") as client:
            with self.assertRaisesRegex(RuntimeError, "AZURE_AI_MODEL_DEPLOYMENT_NAME"):
                main.create_agent()
        client.assert_not_called()

    def test_host_serves_the_configured_agent(self):
        with (
            patch.object(main, "create_agent") as create_agent,
            patch.object(main, "ResponsesHostServer") as host,
        ):
            main.main()

        create_agent.assert_called_once_with(hosted=True)
        host.assert_called_once_with(create_agent.return_value, prepare_options=main.ignore_caller_options)
        host.return_value.run.assert_called_once_with()

    def test_hosted_responses_to_chat_completions_with_optional_course_context(self):
        requests = []
        replies = iter(["DNS resolves names.", '{"queries":["000 Modulbeschrieb 187 Lernziele"]}', "See 187.pdf."])

        def completion(request):
            self.assertEqual(request.url.path, "/v1/chat/completions")
            body = json.loads(request.content)
            self.assertFalse(body.get("tools"))
            self.assertEqual(body["model"], "test-astra")
            requests.append(body)
            content = next(replies)
            if not body.get("stream"):
                return httpx.Response(200, json={
                    "id": "chatcmpl-test", "object": "chat.completion", "created": 1, "model": "test-astra",
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": content}}],
                })
            # The hosting layer runs the agent in streaming mode even for non-streaming Responses requests.
            chunks = [
                {"index": 0, "delta": {"role": "assistant", "content": content}, "finish_reason": None},
                {"index": 0, "delta": {}, "finish_reason": "stop"},
            ]
            sse = "".join(
                "data: " + json.dumps({"id": "chatcmpl-test", "object": "chat.completion.chunk", "created": 1,
                                       "model": "test-astra", "choices": [choice]}) + "\n\n"
                for choice in chunks
            )
            return httpx.Response(200, text=sse + "data: [DONE]\n\n", headers={"content-type": "text/event-stream"})

        sdk = AsyncOpenAI(base_url="https://example.test/v1", api_key="offline",
                          http_client=httpx.AsyncClient(transport=httpx.MockTransport(completion)))
        # Copilot/Foundry send Responses fields that Chat Completions rejects; the host must not forward them.
        copilot_fields = {"model": "CampusGPT", "metadata": {"channel": "msteams"}, "truncation": "auto",
                          "include": ["reasoning.encrypted_content"], "text": {"format": {"type": "text"}},
                          "reasoning": {"effort": "low"}}
        with (
            tempfile.TemporaryDirectory() as state_root,
            patch.dict(os.environ, {"FOUNDRY_PROJECT_ENDPOINT": "https://example.test/api/projects/test",
                                    "AZURE_AI_MODEL_DEPLOYMENT_NAME": "test-astra",
                                    "AGENTSERVER_STATE_ROOT": state_root}, clear=True),
            patch.object(main.AIProjectClient, "get_openai_client", return_value=sdk),
            patch.object(retrieval, "search_learning_materials", return_value=json.dumps({
                "status": "ok", "results": [{"file_name": "187.pdf", "excerpt": "Example objective."}],
            })) as search,
            TestClient(main.ResponsesHostServer(main.create_agent(hosted=True), configure_observability=None,
                                                prepare_options=main.ignore_caller_options)) as http,
        ):
            for prompt, answer in [("What is DNS?", "DNS resolves names."),
                                   ("Explain module 187 objectives with a source.", "See 187.pdf.")]:
                result = http.post("/responses", json={"input": prompt, "stream": False, **copilot_fields})
                self.assertEqual(result.status_code, 200, result.text)
                self.assertEqual(result.json()["status"], "completed", result.text)
                self.assertIn(answer, str(result.json()["output"]))
        self.assertEqual(len(requests), 3)
        for body in requests:
            self.assertFalse((set(copilot_fields) - {"model"}) & set(body))
        search.assert_called_once()
        self.assertTrue(any("Example objective." in str(m["content"]) and m["role"] == "user"
                            for m in requests[-1]["messages"]))


if __name__ == "__main__":
    unittest.main()
