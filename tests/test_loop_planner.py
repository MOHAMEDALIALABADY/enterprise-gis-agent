import unittest

from enterprise_gis_agent.adapter import MockAdapter
from enterprise_gis_agent.audit import AuditLog, verify
from enterprise_gis_agent.gateway import Gateway
from enterprise_gis_agent.loop import Limits, run
from enterprise_gis_agent.planner import OfflinePlanner
from enterprise_gis_agent.tools import build_handlers


def execute(question, params=None, approvals=None, limits=Limits()):
    audit = AuditLog()
    gateway = Gateway(build_handlers(MockAdapter()), audit, approvals)
    result = run(question, OfflinePlanner(question, params), gateway, audit, limits)
    return result, audit


class LoopTests(unittest.TestCase):
    def test_full_review_is_answered_with_report(self):
        result, audit = execute("full review of the site")
        self.assertEqual(result.status, "answered")
        self.assertIn("Service health", result.summary)
        self.assertTrue(verify(audit.entries))

    def test_architecture_question_includes_plan(self):
        result, _ = execute("recommend an architecture", {"users": 1200, "hosted_layers": 5})
        self.assertIn("Recommended deployment", result.summary)

    def test_unapproved_write_is_reported_not_done(self):
        params = {"apply": ("CHG-9", "restart", "FloodZones")}
        result, audit = execute("check service health", params)
        self.assertEqual(result.status, "answered")
        self.assertEqual(result.denied, ["apply_change"])
        self.assertNotIn("apply_change", [e.get("tool") for e in audit.events if e["event"] == "tool_call"])

    def test_approved_write_runs_only_when_approved(self):
        params = {"apply": ("CHG-9", "restart", "FloodZones")}
        result, _ = execute("check service health", params, {"CHG-9": ("restart", "FloodZones")})
        self.assertEqual(result.denied, [])

    def test_step_limit_hands_off(self):
        result, _ = execute("full review", limits=Limits(max_steps=2))
        self.assertEqual(result.status, "handoff")
        self.assertEqual(result.reason, "step limit reached")

    def test_tool_budget_hands_off(self):
        result, _ = execute("full review", limits=Limits(max_tool_calls=1))
        self.assertEqual(result.status, "handoff")


class PlannerTests(unittest.TestCase):
    def test_arabic_keywords_pick_tools(self):
        plan = OfflinePlanner("أعطني حالة الخدمات ومشاركة الطبقات").plan
        self.assertIn("check_service_health", plan)
        self.assertIn("audit_sharing", plan)
        self.assertEqual(plan[-1], "admin_report")

    def test_unknown_question_gets_default_review(self):
        plan = OfflinePlanner("hello").plan
        self.assertEqual(plan, ["inspect_inventory", "check_service_health", "audit_sharing", "admin_report"])


if __name__ == "__main__":
    unittest.main()
