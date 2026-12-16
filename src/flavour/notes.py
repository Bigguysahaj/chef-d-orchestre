"""Shared note type. Times are seconds unless a function says beats."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    start: float
    duration: float
    midi: int
    velocity: int = 80

    @property
    def end(self) -> float:
        return self.start + self.duration

    def shifted(self, seconds: float) -> "Note":
        return Note(self.start + seconds, self.duration, self.midi, self.velocity)
