"""Tool handlers. Each returns {"items": [...], "summary": str}. Reads go through the adapter; only apply_change writes."""

RECENT_ERROR = "recent error"


def inspect_inventory(adapter, args):
    inv = adapter.inventory()
    users = inv.get("users", {})
    items = [{"kind": "portal", **inv["portal"]}]
    items += [{"kind": "machine", **m} for m in inv.get("machines", [])]
    items += [{"kind": "data store", **d} for d in inv.get("data_stores", [])]
    summary = f"{len(inv.get('machines', []))} server machines, {len(inv.get('data_stores', []))} data stores"
    if users:
        summary += f", {users.get('total', 0)} users ({users.get('admins', 0)} admins)"
    return {"items": items, "summary": summary}


def list_services(adapter, args):
    services = adapter.services()
    folder, kind = args.get("folder"), args.get("service_type")
    if folder is not None:
        services = [s for s in services if s.get("folder") == folder]
    if kind is not None:
        services = [s for s in services if s.get("type") == kind]
    return {"items": services, "summary": f"{len(services)} services listed"}


def _health_issues(service):
    issues = []
    if service.get("state") != "STARTED":
        issues.append(f"state is {service.get('state') or 'unknown'}")
    instances = service.get("instances") or {}
    if instances and instances.get("started", 0) < instances.get("total", 0):
        issues.append(f"{instances.get('started', 0)} of {instances.get('total', 0)} instances running")
    if service.get("last_error"):
        issues.append(RECENT_ERROR)
    return issues


def check_service_health(adapter, args):
    services = adapter.services()
    if "service" in args:
        wanted = args["service"].lower()
        services = [s for s in services if s["name"].lower() == wanted]
        if not services:
            return {"items": [], "summary": "no service with that name"}
    if hasattr(adapter, "service_status"):
        services = [adapter.service_status(s) for s in services]
    rows = []
    for service in services:
        issues = _health_issues(service)
        rows.append({"name": service["name"], "type": service.get("type", ""),
                     "state": service.get("state", ""), "issues": issues,
                     "healthy": not issues})
    unhealthy = sum(1 for row in rows if not row["healthy"])
    return {"items": rows, "summary": f"{len(rows)} checked, {unhealthy} need attention"}


def audit_sharing(adapter, args):
    limit = args.get("max_items", 100)
    findings = []
    for item in adapter.items()[:limit]:
        if item.get("access") == "public" and not item.get("owner_active", True):
            findings.append({"item": item["title"], "risk": "high",
                             "finding": "public item whose owner account is inactive"})
        elif item.get("access") == "public":
            findings.append({"item": item["title"], "risk": "medium",
                             "finding": "public item, confirm it should be open to everyone"})
        for group in item.get("groups", []):
            if group.get("members", 0) == 0:
                findings.append({"item": item["title"], "risk": "medium",
                                 "finding": f"shared to empty group {group['name']}"})
    return {"items": findings, "summary": f"{len(findings)} sharing findings"}


PUBLISH_STEPS = [
    "confirm the target folder and owner account",
    "confirm the data source is registered and reachable from the hosting machines",
    "publish from the desktop project to the site",
    "set sharing to the narrowest audience that works",
    "open the item and run one query to confirm the result",
    "record the change in the change log before anyone relies on it",
]


def plan_publish(adapter, args):
    steps = [{"step": i + 1, "action": text} for i, text in enumerate(PUBLISH_STEPS)]
    return {"items": steps, "summary": f"plan for {args['kind']} '{args['item_name']}', nothing written"}


def recommend_architecture(adapter, args):
    users, layers = args["users"], args.get("hosted_layers", 0)
    ha, cache = args.get("high_availability", False), args.get("tile_cache", False)
    two = ha or users >= 500
    rows = [
        {"component": "Portal", "recommendation": "2 machines behind a load balancer" if two else "1 machine",
         "why": "sign-in and catalogue stay up when one machine is down" if two else "small audience"},
        {"component": "Server site", "recommendation": "2 machines with the hosting role" if two else "1 machine",
         "why": "hosted layers run on the hosting role"},
        {"component": "Web Adaptor", "recommendation": "one on each Portal and Server machine",
         "why": "single front address for users and the admin endpoint"},
        {"component": "Federation", "recommendation": "federate the server site with the portal",
         "why": "the portal manages the services"},
        {"component": "Security", "recommendation": "trusted certificate; keep the admin endpoint private",
         "why": "limits who can change the site"},
    ]
    if layers > 0:
        rows.append({"component": "Relational data store", "recommendation": "register one for hosted feature data",
                     "why": f"{layers} hosted layers planned"})
    if cache:
        rows.append({"component": "Tile data store", "recommendation": "register one for cached tiles",
                     "why": "cached map tiles need their own store"})
    rows.append({"component": "Backup", "recommendation": "scheduled backups of portal and data stores, tested restores",
                 "why": "recovery needs proven backups"})
    return {"items": rows, "summary": "starting point only; check sizing against the official guidance for your version"}


def apply_change(adapter, args):
    result = adapter.apply(args["action"], args["target"])
    return {"items": [result], "summary": result.get("status", "unknown")}


def admin_report(adapter, args):
    sections = {
        "inventory": inspect_inventory(adapter, {})["items"],
        "services": check_service_health(adapter, {})["items"],
        "sharing": audit_sharing(adapter, {})["items"],
    }
    from .report import render
    text = render(sections, adapter.name)
    return {"items": [{"sections": {k: len(v) for k, v in sections.items()}}], "summary": text}


def build_handlers(adapter):
    names = {
        "inspect_inventory": inspect_inventory, "list_services": list_services,
        "check_service_health": check_service_health, "audit_sharing": audit_sharing,
        "plan_publish": plan_publish, "recommend_architecture": recommend_architecture,
        "admin_report": admin_report, "apply_change": apply_change,
    }
    return {name: (lambda args, fn=fn: fn(adapter, args)) for name, fn in names.items()}
