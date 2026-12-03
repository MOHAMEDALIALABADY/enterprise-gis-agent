"""Typed contracts for tool arguments and model proposals (handbook: tool contracts). Mismatches are rejected before any call."""
from dataclasses import dataclass

TYPES = {"string": str, "int": int, "bool": bool}


class ContractError(ValueError):
    """Arguments or a proposal do not match the declared contract."""


def validate(value, schema):
    """Check a dict against {field: rule}. A rule may set type, required, min_len, max_len, min, max."""
    if not isinstance(value, dict):
        raise ContractError("arguments must be an object")
    unknown = set(value) - set(schema)
    if unknown:
        raise ContractError(f"unknown fields: {sorted(unknown)}")
    clean = {}
    for field, rule in schema.items():
        if field not in value:
            if rule.get("required"):
                raise ContractError(f"missing field: {field}")
            continue
        item = value[field]
        if type(item) is not TYPES[rule["type"]]:
            raise ContractError(f"{field} must be a {rule['type']}")
        if "min_len" in rule and len(item) < rule["min_len"]:
            raise ContractError(f"{field} is too short")
        if "max_len" in rule and len(item) > rule["max_len"]:
            raise ContractError(f"{field} is too long")
        if "min" in rule and item < rule["min"]:
            raise ContractError(f"{field} must be at least {rule['min']}")
        if "max" in rule and item > rule["max"]:
            raise ContractError(f"{field} must be at most {rule['max']}")
        clean[field] = item
    return clean


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    schema: dict
    read_only: bool = True


NAME = {"type": "string", "max_len": 200}
TOOLS = {
    spec.name: spec for spec in [
        ToolSpec("inspect_inventory", "Portal, server machines, server roles, data stores and users.", {}),
        ToolSpec("list_services", "Services and their folders, optionally filtered.",
                 {"folder": {"type": "string", "max_len": 100}, "service_type": {"type": "string", "max_len": 30}}),
        ToolSpec("check_service_health", "State and instance health of one service, or all services.",
                 {"service": dict(NAME)}),
        ToolSpec("audit_sharing", "Flags public items, items of inactive owners and empty sharing groups.",
                 {"max_items": {"type": "int", "min": 1, "max": 500}}),
        ToolSpec("plan_publish", "Ordered publishing checklist for a new item. Plans only, writes nothing.",
                 {"item_name": {"type": "string", "required": True, "min_len": 1, "max_len": 120},
                  "kind": {"type": "string", "required": True, "min_len": 1, "max_len": 40}}),
        ToolSpec("recommend_architecture", "Base deployment recommendation from user and layer counts.",
                 {"users": {"type": "int", "min": 1, "max": 100000},
                  "hosted_layers": {"type": "int", "min": 0, "max": 100000},
                  "high_availability": {"type": "bool"}, "tile_cache": {"type": "bool"}}),
        ToolSpec("admin_report", "Admin report built from inventory, services, health and sharing.", {}),
        ToolSpec("apply_change", "Write to the site. Denied unless the operator approved this exact change.",
                 {"change_id": {"type": "string", "required": True, "min_len": 3, "max_len": 64},
                  "action": {"type": "string", "required": True, "min_len": 1, "max_len": 60},
                  "target": {"type": "string", "required": True, "min_len": 1, "max_len": 200}},
                 read_only=False),
    ]
}


def validate_proposal(proposal):
    """The planner may only propose one known tool call or a finish, with a well-formed body."""
    if not isinstance(proposal, dict):
        raise ContractError("proposal must be an object")
    action = proposal.get("action")
    if action == "tool":
        if (set(proposal) != {"action", "tool", "args"} or not isinstance(proposal["tool"], str)
                or not isinstance(proposal["args"], dict)):
            raise ContractError("a tool proposal needs exactly: action, tool, args")
    elif action == "finish":
        if set(proposal) != {"action"}:
            raise ContractError("a finish proposal takes no other fields")
    else:
        raise ContractError("action must be 'tool' or 'finish'")
    return proposal
