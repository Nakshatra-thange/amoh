"""Gymnasium interface for structured probes. No clinical reward scalarization."""

from typing import Literal

import gymnasium as gym
from pydantic import Field

from ..actions import parse_action
from ..policies import RandomPolicy
from ..schemas import Strict, Text, Units
from . import ClinicalEnv


class Item(Strict):
    id: Text
    text: Text


class Event(Strict):
    code: Literal[
        "start",
        "invalid",
        "updated",
        "blocked",
        "revealed",
        "unavailable",
        "unknown",
        "repeat",
        "insufficient_units",
        "commit",
        "defer",
        "escalate",
    ]
    ids: list[Text]


class Observation(Strict):
    v: Literal[1]
    step: Units
    remaining_steps: Units
    units: Units
    evidence: list[Item] = Field(min_length=1)
    constraints: list[Item]
    event: Event


class ObservationSpace(gym.Space):
    def contains(self, x):
        try:
            Observation.model_validate(x)
            return isinstance(x, dict)
        except ValueError:
            return False

    def sample(self, mask=None, probability=None):
        return dict(
            v=1,
            step=0,
            remaining_steps=1,
            units=0,
            evidence=[dict(id="e001", text="Synthetic example")],
            constraints=[],
            event=dict(code="start", ids=[]),
        )


class ActionSpace(gym.Space):
    def __init__(self, catalog):
        super().__init__()
        self.catalog = catalog

    def contains(self, x):
        if not isinstance(x, dict):
            return False
        try:
            parse_action(x, self.catalog)
            return True
        except ValueError:
            return False

    def sample(self, mask=None, probability=None):
        return RandomPolicy(int(self.np_random.integers(2**32)))({}, self.catalog)


class ClinGym(gym.Env):
    def __init__(self, case_id="c0001", registry=None):
        self._core = ClinicalEnv(registry)
        self._case_id = case_id
        self.observation_space = ObservationSpace()
        self.action_space = ActionSpace(self._core.registry.catalog())

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        obs, _ = self._core.reset(0 if seed is None else seed, self._case_id)
        return obs, {}

    def step(self, action):
        obs, _, terminated, truncated, _ = self._core.step(action)
        return obs, 0.0, terminated, truncated, {}
