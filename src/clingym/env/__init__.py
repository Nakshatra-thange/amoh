"""Trusted API. Policies get only detached observations and completion flags."""

from copy import deepcopy

from ..actions import attempt
from ..validation import public_initial, require
from .kernel import advance
from .projection import observe
from .registry import Registry
from .state import EpisodeClosed, State

__all__ = ["ClinicalEnv", "EpisodeClosed", "Registry"]


class ClinicalEnv:
    def __init__(self, registry=None):
        self.registry = registry or Registry()
        self._catalog = self.registry.catalog()
        self._state = None

    @property
    def state(self):
        """Private debug snapshot, never a policy input."""
        return deepcopy(self._state)

    def reset(self, seed, case_id):
        require(type(seed) is int and seed >= 0, "invalid seed")
        case = self.registry.case(case_id)
        self._state = State(case, seed, list(case.initial), case.units)
        return public_initial(case), dict(reason=None, spent=0)

    def step(self, action):
        s = self._state
        if s is None or s.end is not None:
            raise EpisodeClosed
        parsed, wire = attempt(action, self._catalog)
        reward, terminated, truncated, info = advance(s, parsed, wire)
        obs = observe(s.case, s.revealed, s.step, s.units, s.history[-1])
        s.history[-1].update(
            deepcopy(
                dict(
                    post=obs,
                    reward=reward,
                    terminated=terminated,
                    truncated=truncated,
                    info=info,
                )
            )
        )
        return obs, reward, terminated, truncated, info
