from dataclasses import dataclass, field

from ..schemas import Case


class EpisodeClosed(RuntimeError):
    """Reset before making another attempt."""


@dataclass
class State:
    case: Case
    seed: int
    revealed: list[str]
    units: int
    history: list[dict] = field(default_factory=list)
    differential: list[str] | None = None
    critical: bool = False
    end: str | None = None

    @property
    def step(self):
        return len(self.history)
