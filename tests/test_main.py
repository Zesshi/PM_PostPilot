import os
import unittest
from unittest.mock import patch

from dotenv import dotenv_values

import main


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

    def test_example_targets_sol_deployment(self):
        example = dotenv_values(main.PROMPT_DIR.parent.parent / ".env.example")
        self.assertEqual(example["AZURE_AI_MODEL_DEPLOYMENT_NAME"], "gpt-6.1-sol")

    def test_agent_wires_configured_model_instructions_and_search(self):
        for model_variable in ("AZURE_AI_MODEL_DEPLOYMENT_NAME", "MODEL_DEPLOYMENT_NAME"):
            with (
                self.subTest(model_variable=model_variable),
                patch.dict(
                    os.environ,
                    {
                        "FOUNDRY_PROJECT_ENDPOINT": "https://example.test/api/projects/test",
                        model_variable: "sol-test",
                        "POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME": "astra-test",
                    },
                    clear=True,
                ),
                patch.object(main, "DefaultAzureCredential") as credential,
                patch.object(main, "FoundryChatClient") as client,
                patch.object(main, "make_ict_campus_material_search_tool") as search_tool,
                patch.object(main, "Agent") as agent,
            ):
                result = main.create_agent()

                client.assert_called_once_with(
                    project_endpoint="https://example.test/api/projects/test",
                    model="sol-test",
                    credential=credential.return_value,
                )
                options = agent.call_args.kwargs
                self.assertEqual(options["instructions"], main.build_instructions())
                self.assertEqual(options["tools"], [search_tool.return_value])
                self.assertEqual(options["name"], "postpilot")
                router = options["middleware"][1]
                self.assertEqual(router.sol_model, "sol-test")
                self.assertEqual(router.astra_model, "astra-test")
                self.assertEqual(options["default_options"], {"store": False, "verbosity": "low"})
                self.assertIs(result, agent.return_value)

    def test_missing_astra_deployment_fails_before_client_creation(self):
        with patch.dict(
            os.environ,
            {"FOUNDRY_PROJECT_ENDPOINT": "https://example.test", "AZURE_AI_MODEL_DEPLOYMENT_NAME": "sol-test"},
            clear=True,
        ), patch.object(main, "FoundryChatClient") as client:
            with self.assertRaisesRegex(RuntimeError, "POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME"):
                main.create_agent()
        client.assert_not_called()

    def test_equal_deployments_fail_explicitly(self):
        with patch.dict(
            os.environ,
            {
                "FOUNDRY_PROJECT_ENDPOINT": "https://example.test",
                "AZURE_AI_MODEL_DEPLOYMENT_NAME": "sol-test",
                "POSTPILOT_ASTRA_MODEL_DEPLOYMENT_NAME": "sol-test",
            },
            clear=True,
        ):
            with self.assertRaisesRegex(RuntimeError, "different model deployment names"):
                main.create_agent()

    def test_host_serves_the_configured_agent(self):
        with (
            patch.object(main, "create_agent") as create_agent,
            patch.object(main, "ResponsesHostServer") as host,
        ):
            main.main()

        host.assert_called_once_with(create_agent.return_value)
        host.return_value.run.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
