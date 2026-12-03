import json
import tempfile
import unittest
from pathlib import Path

from enterprise_gis_agent.adapter import MockAdapter
from enterprise_gis_agent.audit import AuditLog, verify, verify_file
from enterprise_gis_agent.contracts import ContractError
from enterprise_gis_agent.gateway import Gateway, ToolDenied
from enterprise_gis_agent.tools import build_handlers

APPLY = {"change_id": "CHG-1", "action": "restart", "target": "FloodZones"}


def make_gateway(approvals=None, audit=None):
    audit = audit or AuditLog()
    return Gateway(build_handlers(MockAdapter()), audit, approvals), audit


class PolicyTests(unittest.TestCase):
    def test_write_is_denied_without_approval(self):
        gateway, audit = make_gateway()
        with self.assertRaises(ToolDenied):
            gateway.call("apply_change", APPLY, 1)
        self.assertEqual(audit.events[-1]["decision"], "deny")

    def test_write_is_denied_when_target_differs(self):
        gateway, _ = make_gateway({"CHG-1": ("restart", "Parcels")})
        with self.assertRaises(ToolDenied):
            gateway.call("apply_change", APPLY, 1)

    def test_approved_write_runs_on_the_mock_only(self):
        gateway, _ = make_gateway({"CHG-1": ("restart", "FloodZones")})
        result = gateway.call("apply_change", APPLY, 1)
        self.assertEqual(result["items"][0]["status"], "simulated")

    def test_model_cannot_add_approval_fields(self):
        gateway, _ = make_gateway()
        with self.assertRaises(ContractError):
            gateway.call("list_services", {"approved": True}, 1)

    def test_unknown_tool_is_denied(self):
        gateway, _ = make_gateway()
        with self.assertRaises(ToolDenied):
            gateway.call("delete_service", {}, 1)


class GatewayTests(unittest.TestCase):
    def test_repeat_call_is_replayed_not_resent(self):
        gateway, audit = make_gateway()
        first = gateway.call("list_services", {}, 1)
        second = gateway.call("list_services", {}, 2)
        self.assertEqual(first, second)
        self.assertEqual(audit.events[-1]["status"], "replayed")


class AuditTests(unittest.TestCase):
    def test_chain_verifies_and_detects_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trail.jsonl"
            audit = AuditLog(path)
            audit.record("run_start", question="q")
            audit.record("run_end", status="answered")
            self.assertTrue(verify_file(path))
            lines = path.read_text(encoding="utf-8").splitlines()
            tampered = json.loads(lines[0])
            tampered["body"]["question"] = "changed"
            self.assertFalse(verify([tampered, json.loads(lines[1])]))

    def test_existing_file_continues_the_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trail.jsonl"
            AuditLog(path).record("run_start", question="a")
            AuditLog(path).record("run_start", question="b")
            self.assertTrue(verify_file(path))
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
