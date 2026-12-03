"""Permission policy (handbook: policy plane). Reads are allowed. A write needs an approval the operator recorded
for that exact change_id, action and target. The model never supplies approvals."""
from dataclasses import dataclass

from .contracts import TOOLS


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def decide(tool, args, approvals):
    """approvals maps change_id to an (action, target) pair the operator approved."""
    if TOOLS[tool].read_only:
        return Decision(True, "read-only tool")
    change_id = args.get("change_id", "")
    if approvals.get(change_id) == (args.get("action"), args.get("target")):
        return Decision(True, "change approved by the operator")
    return Decision(False, "write needs an explicit operator approval for this change")
