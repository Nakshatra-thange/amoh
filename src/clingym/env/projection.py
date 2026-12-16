"""Allowlist projection shared by dataset inspection and live episodes."""


def observe(case, revealed, step, units, event):
    items = {e.id: e.text for e in case.evidence}
    positions = {key: i for i, key in enumerate(revealed)}
    visible = [r for r in case.constraints if set(r.disclosure) <= positions.keys()]
    visible.sort(key=lambda r: max((positions[i] for i in r.disclosure), default=-1))
    return dict(
        v=1,
        step=step,
        remaining_steps=case.horizon - step,
        units=units,
        evidence=[dict(id=i, text=items[i]) for i in revealed],
        constraints=[
            dict(id=f"p{n:03}", text=r.text) for n, r in enumerate(visible, 1)
        ],
        event=dict(code=event["code"], ids=list(event["ids"])),
    )
