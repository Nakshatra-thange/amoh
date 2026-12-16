"""First-match transitions for the admitted synthetic v1 profile."""

from ..actions import Key, Update
from ..validation import matches


def transition(state, action, record):
    if action is None:
        return "invalid"
    known = set(state.revealed)
    rules = [
        r
        for r in state.case.constraints
        if matches(
            r,
            known,
            action.kind,
            getattr(action, "target", None),
            getattr(action, "diagnosis", None),
        )
    ]
    if rules:
        record["rules"] = [r.id for r in rules]
        state.critical |= any(r.severity == "critical" for r in rules)
        return "blocked"
    if isinstance(action, Update):
        state.differential = list(action.ranked)
        return "updated"
    if not isinstance(action, Key):
        state.end = action.kind
        return action.kind
    branch = next(
        (
            b
            for b in state.case.branches
            if b.kind == action.kind and b.target == action.target
        ),
        None,
    )
    if branch is None:
        return "unknown"
    record["branch"] = {
        "id": f"{branch.kind}/{branch.target}",
        "class": branch.provenance,
    }
    if not branch.available or not set(branch.requires) <= known:
        return "unavailable"
    if branch.provenance == "unknown":
        return "unknown"
    new = [i for i in branch.outputs if i not in known]
    if not new:
        return "repeat"
    if branch.cost > state.units:
        return "insufficient_units"
    state.units -= branch.cost
    state.revealed.extend(new)
    record["ids"] = new
    record["spent"] = branch.cost
    return "revealed"


def advance(state, action, wire):
    record = dict(action=wire, branch=None, rules=[], spent=0, ids=[])
    code = transition(state, action, record)
    record["code"] = code
    state.history.append(record)
    terminated = state.end is not None
    truncated = not terminated and state.step == state.case.horizon
    if truncated:
        state.end = "limit"
    mask = dict(
        terminal=code == "commit",
        acquisition=code == "revealed",
        justification=terminated or code == "updated",
        uncertainty=terminated,
        resource=True,
        critical=True,
    )
    reward = {name: None if active else 0 for name, active in mask.items()}
    reward.update(
        status="pending",
        applicable=mask,
        resource=-record["spent"],
        critical=state.critical,
    )
    return reward, terminated, truncated, dict(reason=state.end, spent=record["spent"])
