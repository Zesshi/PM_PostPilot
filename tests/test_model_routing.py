import asyncio
import json
import unittest
from unittest.mock import AsyncMock, Mock, patch

from agent_framework import Agent, ChatResponse, ChatResponseUpdate, Content, Message, ResponseStream, tool
from agent_framework.foundry import FoundryChatClient
from pydantic import ValidationError

import model_routing as routing


def files(count):
    return [Content.from_hosted_file(f"file-{index}", name=f"document-{index}.pdf") for index in range(count)]


class RoutingPolicyTests(unittest.TestCase):
    def test_images_and_opaque_image_file_ids_route_directly(self):
        for content in (
            Content.from_data(b"image", "image/png"),
            Content.from_uri("https://example.test/screenshot.png"),
            Content.from_hosted_file("image-id", media_type="image/jpeg"),
            Content.from_hosted_file("image-id"),
            Content.from_hosted_file("image-id", name="screenshot.PNG"),
        ):
            with self.subTest(content=content.type):
                self.assertIn(routing.direct_route([Message("user", [content])]), {"screenshot", "untyped_attachment"})

    def test_file_batch_boundary_counts_distinct_actual_attachments(self):
        self.assertIsNone(routing.direct_route([Message("user", files(20))]))
        self.assertEqual(routing.direct_route([Message("user", files(21))]), "file_batch")
        self.assertIsNone(routing.direct_route([Message("user", files(20) + files(20))]))
        self.assertIsNone(routing.direct_route([Message("user", ["Analyze 30 files: a.pdf, b.pdf"])]))
        self.assertIsNone(routing.direct_route([Message("assistant", files(21))]))

    def test_classifier_payload_is_bounded_and_excludes_instructions_tools_and_binary_data(self):
        current = [Message("user", ["FIRST" + "x" * 20000 + "LAST"])]
        history = [
            Message("system", ["SECRET SYSTEM INSTRUCTIONS"]),
            Message("tool", ["SECRET TOOL DATA"]),
            Message("user", ["y" * 10000, Content.from_data(b"BINARY_MARKER", "image/png")]),
            Message("assistant", ["z" * 10000]),
            *current,
        ]
        payload = routing.classifier_input(current, history)
        decoded = json.loads(payload)
        self.assertLessEqual(len(decoded["current"]["text"]), routing.CURRENT_TEXT_LIMIT)
        self.assertTrue(decoded["current"]["text"].startswith("FIRST"))
        self.assertTrue(decoded["current"]["text"].endswith("LAST"))
        self.assertLessEqual(sum(len(item["text"]) for item in decoded["recent_context"]), routing.HISTORY_TEXT_LIMIT)
        self.assertNotIn("SECRET", payload)
        self.assertNotIn("QklOQVJZX01BUktFUg", payload)
        self.assertIn("image", payload)


class RecordingFoundryClient(FoundryChatClient):
    def __init__(self, use_tool=False):
        super().__init__(
            project_endpoint="https://example.test/api/projects/test",
            model="sol",
            credential=Mock(),
        )
        self.calls = []
        self.use_tool = use_tool

    def _inner_get_response(self, *, messages, stream, options, **kwargs):
        self.calls.append({"messages": list(messages), "options": dict(options), "kwargs": kwargs})
        if self.use_tool and not any(message.role == "tool" for message in messages):
            content = Content.from_function_call(call_id="call-1", name="lookup", arguments="{}")
        else:
            content = Content.from_text("A helpful answer.")
        if stream:
            async def updates():
                yield ChatResponseUpdate(
                    role="assistant", contents=[content], model=options["model"], response_id="test-response"
                )
            return ResponseStream(updates(), finalizer=ChatResponse.from_updates)

        async def response():
            return ChatResponse(messages=[Message("assistant", [content])], model=options["model"])
        return response()


class RoutingIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def make_agent(self, decisions, use_tool=False):
        client = RecordingFoundryClient(use_tool)
        classifier = AsyncMock(side_effect=decisions)

        @tool
        def lookup() -> str:
            return "Referenced course material."

        agent = Agent(
            client=client,
            instructions="Preserve student coaching rules.",
            tools=[lookup],
            middleware=[
                routing.RoutingTurnMiddleware(),
                routing.ModelRoutingMiddleware("sol", "astra", classifier),
            ],
            default_options={"store": False, "verbosity": "low"},
        )
        await self.enterAsyncContext(agent)
        return agent, client, classifier

    async def test_sol_astra_sol_across_session_preserves_history_and_options(self):
        agent, client, classifier = await self.make_agent([
            routing.RoutingDecision(model="sol", reason="simple"),
            routing.RoutingDecision(model="astra", reason="complexity"),
            routing.RoutingDecision(model="sol", reason="simple"),
        ])
        session = agent.create_session()
        for prompt in ("What is DNS?", "Compare these architectural trade-offs.", "What is a byte?"):
            result = await agent.run(prompt, session=session, options={"model": "unapproved-model"})
            self.assertIn("helpful", result.text)
        self.assertEqual([call["options"]["model"] for call in client.calls], ["sol", "astra", "sol"])
        self.assertEqual(classifier.await_count, 3)
        self.assertIn("DNS", json.loads(classifier.await_args_list[1].args[0])["recent_context"][0]["text"])
        for call in client.calls:
            self.assertFalse(call["options"]["store"])
            self.assertEqual(call["options"]["verbosity"], "low")
            self.assertTrue(call["options"]["tools"])
            self.assertIn("coaching", call["options"]["instructions"])
            self.assertNotIn(routing.ROUTING_STATE_KEY, call["kwargs"])
        self.assertEqual(client.model, "sol")

    async def test_tool_loop_classifies_once_and_keeps_model_for_stream_and_nonstream(self):
        for stream in (False, True):
            with self.subTest(stream=stream):
                agent, client, classifier = await self.make_agent(
                    [routing.RoutingDecision(model="astra", reason="widget")], use_tool=True
                )
                if stream:
                    result = await agent.run("Help analyze this interactive UI.", stream=True).get_final_response()
                else:
                    result = await agent.run("Help analyze this interactive UI.")
                self.assertIn("helpful", result.text)
                self.assertEqual([call["options"]["model"] for call in client.calls], ["astra", "astra"])
                classifier.assert_awaited_once()
                self.assertTrue(any(message.role == "tool" for message in client.calls[-1]["messages"]))

    async def test_image_skips_classifier_and_next_simple_turn_can_return_to_sol(self):
        agent, client, classifier = await self.make_agent([
            routing.RoutingDecision(model="sol", reason="simple")
        ])
        session = agent.create_session()
        image = Content.from_data(b"test", "image/png")
        await agent.run(Message("user", ["Explain this screenshot.", image]), session=session)
        classifier.assert_not_awaited()
        self.assertTrue(any(image in message.contents for message in client.calls[0]["messages"]))
        await agent.run("Unrelated question: what is DNS?", session=session)
        self.assertEqual([call["options"]["model"] for call in client.calls], ["astra", "sol"])
        classifier.assert_awaited_once()

    async def test_twenty_files_classifies_and_twenty_one_bypasses_classifier(self):
        for count in (20, 21):
            with self.subTest(count=count):
                agent, client, classifier = await self.make_agent([
                    routing.RoutingDecision(model="sol", reason="simple")
                ])
                await agent.run(Message("user", ["Review the attached files.", *files(count)]))
                self.assertEqual(client.calls[0]["options"]["model"], "astra" if count == 21 else "sol")
                self.assertEqual(classifier.await_count, 0 if count == 21 else 1)

    async def test_classifier_failure_does_not_generate_or_silently_fallback(self):
        agent, client, classifier = await self.make_agent([RuntimeError("classifier unavailable")])
        with self.assertLogs("model_routing", level="ERROR"):
            with self.assertRaisesRegex(RuntimeError, "classifier unavailable"):
                await agent.run("What is DNS?")
        self.assertFalse(client.calls)

    async def test_concurrent_turns_do_not_share_route_state(self):
        agent, client, classifier = await self.make_agent([
            routing.RoutingDecision(model="sol", reason="simple")
        ])
        await asyncio.gather(
            agent.run("What is DNS?"),
            agent.run(Message("user", ["Explain the screenshot.", Content.from_data(b"image", "image/png")])),
        )
        self.assertCountEqual([call["options"]["model"] for call in client.calls], ["sol", "astra"])
        classifier.assert_awaited_once()

    async def test_astra_generation_error_is_not_retried_on_sol(self):
        agent, client, classifier = await self.make_agent([
            routing.RoutingDecision(model="astra", reason="complexity")
        ])
        def fail(**kwargs):
            client.calls.append({"options": dict(kwargs["options"])})
            raise RuntimeError("Astra deployment unavailable")
        with patch.object(client, "_inner_get_response", side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, "Astra deployment unavailable"):
                await agent.run("Analyze these architecture trade-offs.")
        self.assertEqual([call["options"]["model"] for call in client.calls], ["astra"])
        classifier.assert_awaited_once()

    async def test_full_transcript_does_not_make_old_attachments_force_astra(self):
        agent, client, classifier = await self.make_agent([
            routing.RoutingDecision(model="sol", reason="simple")
        ])
        await agent.run([
            Message("user", ["Old screenshot.", Content.from_data(b"image", "image/png")]),
            Message("assistant", ["We discussed that image."]),
            Message("user", ["Unrelated: what is a byte?"]),
        ])
        self.assertEqual(client.calls[0]["options"]["model"], "sol")
        classifier.assert_awaited_once()
        payload = json.loads(classifier.await_args.args[0])
        self.assertEqual(payload["current"]["attachments"], [])
        self.assertIn("image", payload["recent_context"][0]["attachments"])


class ClassifierTests(unittest.IsolatedAsyncioTestCase):
    def make_client(self, response=None):
        client = FoundryChatClient(
            project_endpoint="https://example.test/api/projects/test", model="sol", credential=Mock()
        )
        client.get_response = AsyncMock(return_value=response)
        client.client.close = AsyncMock()
        client.project_client.close = AsyncMock()
        return client

    async def test_classifier_is_sol_only_tool_free_and_bounded(self):
        client = self.make_client(ChatResponse(
            messages=[Message("assistant", ['{"model":"astra","reason":"complexity"}'])]
        ))
        classifier = routing.SolComplexityClassifier("https://example.test", "custom-sol", Mock())
        with patch.object(routing, "FoundryChatClient", return_value=client) as factory:
            decision = await classifier('{"current":{"text":"difficult task"}}')
        self.assertEqual(decision.model, "astra")
        self.assertEqual(factory.call_args.kwargs["model"], "custom-sol")
        options = client.get_response.call_args.kwargs["options"]
        self.assertEqual(options["model"], "custom-sol")
        self.assertNotIn("tools", options)
        self.assertFalse(options["store"])
        self.assertEqual(options["max_tokens"], 256)
        self.assertEqual(options["reasoning"], {"effort": "low"})
        client.client.close.assert_awaited_once()
        client.project_client.close.assert_awaited_once()

    async def test_invalid_or_inconsistent_classification_is_rejected(self):
        for text in ('not json', '{"model":"unknown","reason":"simple"}', '{"model":"sol","reason":"widget"}'):
            with self.subTest(text=text):
                client = self.make_client(ChatResponse(messages=[Message("assistant", [text])]))
                with patch.object(routing, "FoundryChatClient", return_value=client):
                    with self.assertRaises((ValueError, ValidationError)):
                        await routing.SolComplexityClassifier("https://example.test", "sol", Mock())("request")
                client.client.close.assert_awaited_once()
                client.project_client.close.assert_awaited_once()

    async def test_classifier_closes_clients_after_provider_error(self):
        client = self.make_client()
        client.get_response.side_effect = RuntimeError("provider unavailable")
        with patch.object(routing, "FoundryChatClient", return_value=client):
            with self.assertRaisesRegex(RuntimeError, "provider unavailable"):
                await routing.SolComplexityClassifier("https://example.test", "sol", Mock())("request")
        client.client.close.assert_awaited_once()
        client.project_client.close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
