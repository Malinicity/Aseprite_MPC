"""Semantic, immutable acknowledgement from an evidence adapter."""
from dataclasses import dataclass
import re


@dataclass(frozen=True, slots=True)
class Publication:
    directory: str
    frame_digests: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.directory) is not str or not self.directory.strip():
            raise ValueError('Publication requires a location')
        if type(self.frame_digests) is not tuple or not self.frame_digests:
            raise ValueError('Publication requires immutable frame digests')
        if not all(type(d) is str and re.fullmatch(r'[0-9a-f]{64}', d) for d in self.frame_digests):
            raise ValueError('Invalid frame digest')
