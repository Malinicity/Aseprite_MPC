"""Procedural sound effects for a game's placeholder and retro audio."""

from __future__ import annotations

import wave
from typing import Any

from ..app import mcp
from ..core import sfx
from ..core.errors import ExportError
from ..core.paths import ensure_output_path


@mcp.tool()
def pgf_synthesize_sfx(
    filename: str,
    kind: str = "step",
    seed: int = 0,
    duration_ms: int = 240,
    rate: int = 22050,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Synthesize a deterministic procedural 16-bit PCM WAV sound effect (step, spark, chime).

    The same kind, seed, duration and rate always give the same samples. `duration_ms` is
    20 to 4000, `rate` is 22050 or 44100.
    """
    name = kind.strip().lower()
    pcm = sfx.synthesize(name, int(seed), int(duration_ms), int(rate))
    out = ensure_output_path(filename, overwrite=overwrite, error_type=ExportError)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(int(rate))
        wav.writeframes(pcm)
    return {
        "file": str(out),
        "kind": name,
        "seed": int(seed),
        "duration_ms": int(duration_ms),
        "rate": int(rate),
        "bytes": len(pcm),
    }
