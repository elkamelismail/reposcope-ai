import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
from agent.tools import query_tool
from agent.analyst import ask

class AgentTests(unittest.TestCase):
    def test_arbitrary_sql_tool_rejected(self):
        with self.assertRaises(ValueError):
            query_tool("execute_sql", {"sql": "DROP TABLE x"})

    def test_unbounded_rows_rejected(self):
        with self.assertRaises(ValueError):
            query_tool("get_repository_status", {"limit": 100000})

    def test_repository_injection_rejected(self):
        with self.assertRaises(ValueError):
            query_tool("get_repository_status", {"repository": "x' OR TRUE --"})

    def test_question_size_bounded(self):
        with self.assertRaises(ValueError):
            ask("x" * 4001)

    def test_function_call_results_are_returned_as_evidence(self):
        from google.genai import types
        client = Mock()
        call = SimpleNamespace(name="get_repository_status", args={})
        client.models.generate_content.side_effect = [SimpleNamespace(function_calls=[call], candidates=[SimpleNamespace(content=types.Content(role="model", parts=[types.Part.from_function_call(name=call.name, args={})]))]), SimpleNamespace(function_calls=[], text="Observed sample: 3 issues")]
        result = ask("Show status", client=client, executor=lambda name,args: {"rows": [{"n":3}]})
        self.assertEqual(len(result['evidence']), 1)
        self.assertIn('3 issues', result['answer'])
