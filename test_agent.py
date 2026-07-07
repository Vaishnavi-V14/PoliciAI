import os
import unittest
from agent import PolicyAgent

class TestPolicyAgentAdvanced(unittest.TestCase):
    def setUp(self):
        # Initializing agent with space-padded key to verify sanitization
        self.agent = PolicyAgent(api_key="  clean-key-123\n ")
        self.temp_file = "test_policy.md"
        with open(self.temp_file, "w", encoding="utf-8") as f:
            f.write("# Health Insurance Policy\n\nEmployees are eligible for premium health insurance from day one.")

    def tearDown(self):
        if os.path.exists(self.temp_file):
            os.remove(self.temp_file)

    def test_api_key_sanitization(self):
        # Verify keys are correctly stripped of spaces and newlines
        self.assertEqual(self.agent.api_key, "clean-key-123")

    def test_document_loading(self):
        self.agent.load_document(self.temp_file)
        # Verify single markdown section loads correctly
        self.assertEqual(len(self.agent.documents), 1)
        self.assertEqual(self.agent.documents[0]["source"], "test_policy.md")
        self.assertIn("premium health insurance", self.agent.documents[0]["content"])

    def test_semantic_chunking(self):
        self.agent.load_document(self.temp_file)
        self.assertGreater(len(self.agent.chunks), 0)
        # Verify content exists in chunks
        all_chunk_contents = " ".join([c["content"] for c in self.agent.chunks])
        self.assertIn("premium health insurance", all_chunk_contents)

    def test_bm25_retrieval(self):
        self.agent.load_document(self.temp_file)
        results = self.agent.retrieve_context_bm25("health insurance")
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["source"], "test_policy.md")

if __name__ == "__main__":
    unittest.main()
