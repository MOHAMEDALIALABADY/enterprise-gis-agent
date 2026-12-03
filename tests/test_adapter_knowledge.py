import os
import unittest
from unittest import mock

from enterprise_gis_agent.adapter import EnterpriseAdapter, MockAdapter
from enterprise_gis_agent.gateway import ToolFailure
from enterprise_gis_agent.knowledge import HANDBOOK_MAP, NOTES, chapters


class AdapterTests(unittest.TestCase):
    def test_live_adapter_needs_a_url(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                EnterpriseAdapter()

    def test_unreachable_site_fails_without_leaking_token(self):
        adapter = EnterpriseAdapter(base_url="http://127.0.0.1:9", token="SECRET-TOKEN-123", timeout=2)
        with self.assertRaises(ToolFailure) as caught:
            adapter.inventory()
        self.assertNotIn("SECRET-TOKEN-123", str(caught.exception))

    def test_live_adapter_has_no_write_path(self):
        adapter = EnterpriseAdapter(base_url="http://127.0.0.1:9", token="")
        with self.assertRaises(ToolFailure):
            adapter.apply("restart", "FloodZones")

    def test_mock_apply_changes_nothing(self):
        result = MockAdapter().apply("restart", "FloodZones")
        self.assertEqual(result["status"], "simulated")


class KnowledgeTests(unittest.TestCase):
    def test_every_note_points_to_an_enterprise_chapter(self):
        for note in NOTES:
            self.assertTrue(note["chapter"].startswith("Enterprise ch."), note["id"])
        self.assertGreaterEqual(len(chapters()), 8)

    def test_handbook_modules_are_mapped(self):
        self.assertEqual(set(HANDBOOK_MAP), {"contracts", "gateway", "loop", "policy", "audit"})


if __name__ == "__main__":
    unittest.main()
