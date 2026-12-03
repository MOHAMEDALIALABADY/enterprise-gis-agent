"""Bounded loop (handbook: bounded loops). The planner proposes, the gateway and policy decide, and every step is audited.
Two end states: "answered" (the admin report was produced) or "handoff" (the reason is recorded for a person)."""
import time
from dataclasses import asdict, dataclass

from .contracts import ContractError, validate_proposal
from .gateway import ToolDenied, ToolFailure
from .report import section

PLAN_TITLES = {"recommend_architecture": "Recommended deployment", "plan_publish": "Publishing plan"}


@dataclass
class Limits:
    max_steps: int = 12
    max_tool_calls: int = 10
    timeout_s: float = 120.0
    max_stalls: int = 2


@dataclass
class Result:
    status: str
    reason: str
    summary: str
    denied: list
    failed: list
    steps: int


def run(question, planner, gateway, audit, limits=Limits(), clock=time.monotonic):
    started = clock()
    state = {"question": question, "attempted": [], "completed": [], "denied": [], "failed": [], "report": None,
             "plans": {}}
    stalls = tool_calls = 0
    audit.record("run_start", question=question, planner=planner.name, limits=asdict(limits))

    def finish(status, reason, steps):
        summary = state["report"]["summary"] if state["report"] else ""
        for tool, title in PLAN_TITLES.items():
            if tool in state["plans"]:
                summary += "\n" + section(title, state["plans"][tool]["items"])
        audit.record("run_end", status=status, reason=reason, steps=steps)
        return Result(status, reason, summary, state["denied"], state["failed"], steps)

    for step in range(1, limits.max_steps + 1):
        if clock() - started > limits.timeout_s:
            return finish("handoff", "time limit reached", step - 1)
        try:
            proposal = validate_proposal(planner.propose(state))
        except ContractError as err:
            audit.record("proposal_rejected", step, reason=str(err))
            stalls += 1
            if stalls >= limits.max_stalls:
                return finish("handoff", "no usable proposals from the planner", step)
            continue
        audit.record("proposal", step, action=proposal["action"], tool=proposal.get("tool"))
        if proposal["action"] == "finish":
            if state["report"] is not None:
                return finish("answered", "admin report produced", step)
            return finish("handoff", "the report was not produced", step)
        if tool_calls >= limits.max_tool_calls:
            return finish("handoff", "tool-call budget used up", step)
        tool_calls += 1
        tool = proposal["tool"]
        state["attempted"].append(tool)
        try:
            result = gateway.call(tool, proposal["args"], step)
        except ToolDenied:
            state["denied"].append(tool)
            continue
        except ContractError:
            state["failed"].append(tool)
            continue
        except ToolFailure:
            state["failed"].append(tool)
            continue
        state["completed"].append(tool)
        if tool == "admin_report":
            state["report"] = result
        elif tool in PLAN_TITLES:
            state["plans"][tool] = result
    return finish("handoff", "step limit reached", limits.max_steps)
