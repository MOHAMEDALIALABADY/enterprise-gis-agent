"""Command line. Offline by default. Use --live only with ENTERPRISE_GIS_URL and ENTERPRISE_GIS_TOKEN set (reads only)."""
import argparse
import sys

from .adapter import EnterpriseAdapter, MockAdapter
from .audit import AuditLog
from .gateway import Gateway
from .loop import run
from .planner import OfflinePlanner
from .tools import build_handlers


def build_parser():
    parser = argparse.ArgumentParser(prog="enterprise_gis_agent", description=__doc__)
    parser.add_argument("question", help="what to check, in English or Arabic")
    parser.add_argument("--live", action="store_true", help="read from a live site (reads only)")
    parser.add_argument("--users", type=int, default=500)
    parser.add_argument("--hosted-layers", type=int, default=0)
    parser.add_argument("--ha", action="store_true", help="plan for high availability")
    parser.add_argument("--tile-cache", action="store_true")
    parser.add_argument("--publish", nargs=2, metavar=("NAME", "KIND"), help="plan a publish")
    parser.add_argument("--apply", nargs=3, metavar=("CHANGE_ID", "ACTION", "TARGET"),
                        help="request a write; it runs only with a matching --approve")
    parser.add_argument("--approve", nargs=3, metavar=("CHANGE_ID", "ACTION", "TARGET"),
                        help="operator approval for exactly one change")
    parser.add_argument("--audit", help="write the hash-chained audit trail to this file")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        adapter = EnterpriseAdapter() if args.live else MockAdapter()
    except ValueError as err:
        print(f"cannot start: {err}", file=sys.stderr)
        return 1
    approvals = {}
    if args.approve:
        change_id, action, target = args.approve
        approvals[change_id] = (action, target)
    params = {"users": args.users, "hosted_layers": args.hosted_layers, "high_availability": args.ha,
              "tile_cache": args.tile_cache}
    if args.publish:
        params["publish"] = tuple(args.publish)
    if args.apply:
        params["apply"] = tuple(args.apply)
    audit = AuditLog(args.audit)
    gateway = Gateway(build_handlers(adapter), audit, approvals)
    result = run(args.question, OfflinePlanner(args.question, params), gateway, audit)
    print(f"status: {result.status} ({result.reason})")
    if result.denied:
        print("not done, needs operator approval: " + ", ".join(result.denied))
    print()
    print(result.summary or "No report was produced.")
    return 0 if result.status == "answered" else 2
