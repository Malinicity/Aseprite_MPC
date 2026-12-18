"""The procedural sound generator: deterministic PCM, and the tool that writes it."""

from __future__ import annotations

import asyncio
import hashlib
import wave
from pathlib import Path

import pytest

import aseprite_mcp.server  # noqa: F401
from aseprite_mcp.app import mcp
from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.core.sfx import synthesize

pytestmark = pytest.mark.pure

# SHA-256 of the samples at seed 7, 240 ms, 22050 Hz. A sound a game already ships must
# come out of the same call unchanged.
FINGERPRINTS = {
    "step": "691eb6ccb3917aaa432991276d82c78df786aac07ca1ff8a073c843d4d0a1236",
    "spark": "ac394022cc4fa563a29f3bde284fad018bc9fd027e2b32e2ddeabe452ddf2439",
    "chime": "042241e8e624a26ba3cb88e7a7dbb0276837f9a2c160573e54bd23c517434bef",
}


@pytest.mark.parametrize("kind,digest", sorted(FINGERPRINTS.items()))
def test_a_seeded_sound_is_reproducible(kind: str, digest: str) -> None:
    pcm = synthesize(kind, seed=7)
    assert len(pcm) == 2 * (22050 * 240 // 1000)
    assert hashlib.sha256(pcm).hexdigest() == digest


@pytest.mark.parametrize(
    "bad",
    [{"kind": "bang"}, {"duration_ms": 10}, {"duration_ms": 9000}, {"rate": 8000}, {"seed": -1}],
)
def test_an_impossible_request_is_refused(bad: dict) -> None:
    request = {"kind": "step", "seed": 0, "duration_ms": 240, "rate": 22050, **bad}
    with pytest.raises(ValidationFailed):
        synthesize(**request)


def test_the_tool_writes_a_playable_wav_and_does_not_clobber_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(tmp_path))

    def call() -> dict:
        args = {"filename": "sfx/chime.wav", "kind": "chime", "seed": 7}
        return asyncio.run(mcp.call_tool("pgf_synthesize_sfx", args)).structured_content

    out = call()
    with wave.open(out["file"], "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 2, 22050)
        assert hashlib.sha256(wav.readframes(wav.getnframes())).hexdigest() == FINGERPRINTS["chime"]

    with pytest.raises(Exception, match="already exists"):
        call()
