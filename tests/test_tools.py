import unittest

from enterprise_gis_agent.adapter import MockAdapter
from enterprise_gis_agent.tools import audit_sharing, check_service_health, plan_publish, recommend_architecture, admin_report, list_services


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.adapter = MockAdapter()

    def test_health_flags_stopped_service_with_reason(self):
        rows = {r["name"]: r for r in check_service_health(self.adapter, {})["items"]}
        self.assertTrue(rows["Parcels"]["healthy"])
        self.assertFalse(rows["FloodZones"]["healthy"])
        self.assertIn("recent error", rows["FloodZones"]["issues"])
        self.assertIn("1 of 2 instances running", rows["Hydrants"]["issues"][0])

    def test_single_service_lookup_is_case_insensitive(self):
        result = check_service_health(self.adapter, {"service": "parcels"})
        self.assertEqual([r["name"] for r in result["items"]], ["Parcels"])
        self.assertEqual(check_service_health(self.adapter, {"service": "nope"})["items"], [])

    def test_service_filters(self):
        result = list_services(self.adapter, {"service_type": "FeatureServer"})
        self.assertEqual({s["name"] for s in result["items"]}, {"Hydrants", "RoadsHosted"})

    def test_sharing_rules(self):
        findings = audit_sharing(self.adapter, {})["items"]
        high = [f for f in findings if f["risk"] == "high"]
        self.assertEqual([f["item"] for f in high], ["Old Survey Points"])
        self.assertTrue(any("empty group Archive Review" in f["finding"] for f in findings))

    def test_architecture_scales_with_users_and_layers(self):
        small = recommend_architecture(self.adapter, {"users": 50, "high_availability": False})["items"]
        self.assertEqual(small[0]["recommendation"], "1 machine")
        big = recommend_architecture(self.adapter, {"users": 1500, "hosted_layers": 20, "tile_cache": True})["items"]
        components = [r["component"] for r in big]
        self.assertIn("Relational data store", components)
        self.assertIn("Tile data store", components)
        self.assertEqual(big[0]["recommendation"], "2 machines behind a load balancer")

    def test_publish_plan_writes_nothing(self):
        result = plan_publish(self.adapter, {"item_name": "Trees", "kind": "feature service"})
        self.assertTrue(result["items"])
        self.assertIn("nothing written", result["summary"])

    def test_report_names_the_data_source(self):
        text = admin_report(self.adapter, {})["summary"]
        self.assertIn("data source: mock", text)
        self.assertIn("Service health (4)", text)


if __name__ == "__main__":
    unittest.main()
