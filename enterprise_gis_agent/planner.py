"""Offline planner: deterministic rules that turn a question into an ordered tool plan. It only proposes; the loop
and the gateway decide. English and Arabic keywords are both recognised."""

ALL_READS = ["inspect_inventory", "list_services", "check_service_health", "audit_sharing"]
INTENTS = [
    (("architecture", "deploy", "design", "تصميم", "بنية", "معمارية"), "recommend_architecture"),
    (("publish", "نشر"), "plan_publish"),
    (("share", "sharing", "permission", "access", "مشاركة", "صلاحي"), "audit_sharing"),
    (("health", "status", "down", "stopped", "صحة", "حال", "متوقف"), "check_service_health"),
    (("service", "layer", "خدم", "طبق"), "list_services"),
    (("inventory", "portal", "server", "machine", "data store", "جرد", "بوابة", "خادم"), "inspect_inventory"),
]
FULL_REVIEW = ("full", "review", "audit all", "مراجعة", "كامل")


class OfflinePlanner:
    name = "offline-rules"

    def __init__(self, question, params=None):
        self.question = question
        self.params = dict(params or {})
        self.plan = self._build_plan(question.lower())
        self.cursor = 0

    def _build_plan(self, text):
        if any(word in text for word in FULL_REVIEW):
            tools = list(ALL_READS)
        else:
            tools = []
            for words, tool in INTENTS:
                if any(word in text for word in words) and tool not in tools:
                    tools.append(tool)
            if not tools:
                tools = ["inspect_inventory", "check_service_health", "audit_sharing"]
        if "architecture" in tools or "recommend_architecture" in tools:
            tools = [t for t in tools if t != "recommend_architecture"] + ["recommend_architecture"]
        if "publish" in self.params or "plan_publish" in tools:
            tools = [t for t in tools if t != "plan_publish"] + ["plan_publish"]
        if "apply" in self.params:
            tools.append("apply_change")
        tools.append("admin_report")
        return tools

    def _args(self, tool):
        if tool == "recommend_architecture":
            return {"users": self.params.get("users", 500), "hosted_layers": self.params.get("hosted_layers", 0),
                    "high_availability": self.params.get("high_availability", True),
                    "tile_cache": self.params.get("tile_cache", False)}
        if tool == "plan_publish":
            name, kind = self.params.get("publish", ("new_layer", "feature service"))
            return {"item_name": name, "kind": kind}
        if tool == "apply_change":
            change_id, action, target = self.params["apply"]
            return {"change_id": change_id, "action": action, "target": target}
        return {}

    def propose(self, state):
        if self.cursor >= len(self.plan):
            return {"action": "finish"}
        tool = self.plan[self.cursor]
        self.cursor += 1
        return {"action": "tool", "tool": tool, "args": self._args(tool)}
