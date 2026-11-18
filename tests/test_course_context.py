import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent_framework import Message, SessionContext

import course_context


class CourseContextTests(unittest.IsolatedAsyncioTestCase):
    async def lookup(self, plan, *messages):
        client = SimpleNamespace(get_response=AsyncMock(return_value=SimpleNamespace(text=plan)))
        provider = course_context.CourseMaterialContext()
        context = SessionContext(input_messages=list(messages))
        await provider.before_run(agent=SimpleNamespace(client=client), context=context, state={}, session=None)
        return [m.text for m in context.get_messages()]

    async def test_invalid_plan_discloses_lookup_failure_without_searching(self):
        with patch.object(course_context.retrieval, "search_learning_materials") as search:
            with self.assertLogs("course_context", level="WARNING"):
                refs = await self.lookup('{"queries":["a","b","c"]}', Message("user", ["Show the course materials"]))
            search.assert_not_called()
        self.assertIn("retrieval_error", refs[0])

    async def test_skip_plan_and_followup_with_missing_sources(self):
        messages = [Message("assistant", ["Soll ich die Kursunterlagen nachschauen?"]), Message("user", ["Ja"])]
        with patch.object(course_context.retrieval, "search_learning_materials",
                          return_value=json.dumps({"status": "not_found", "results": []})) as search:
            self.assertEqual(await self.lookup('{"queries":[]}', Message("user", ["Create a slide deck"])), [])
            search.assert_not_called()
            refs = await self.lookup('{"queries":["DNS Theorie","DNS Theorie"]}', *messages)
            search.assert_called_once()
        self.assertIn("not_found", refs[0])
