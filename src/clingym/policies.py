"""Debugging baselines. No case access, no hidden oracle."""

from random import Random


def scripted(obs, catalog):
    if obs["step"] < 2 and obs["remaining_steps"] > 1:
        target = ("t001", "t002")[obs["step"]]
        return dict(kind=catalog.targets[target], target=target)
    return dict(
        kind="defer",
        refs=[e["id"] for e in obs["evidence"]],
        reason="End scripted probe",
    )


class RandomPolicy:
    def __init__(self, seed):
        self.rng = Random(seed)

    def __call__(self, obs, catalog):
        kind = self.rng.choice(catalog.actions)
        targets = [t for t, k in catalog.targets.items() if k == kind]
        if targets:
            return dict(kind=kind, target=self.rng.choice(targets))
        action = dict(kind=kind, refs=[], reason="Random probe")
        if kind in ("commit", "update_differential"):
            label = self.rng.choice(list(catalog.diagnoses))
            if kind == "commit":
                action.update(diagnosis=label, confidence=None)
            else:
                action.update(ranked=[label])
        return action
