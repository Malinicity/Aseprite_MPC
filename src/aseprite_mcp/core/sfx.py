"""Deterministic procedural sound: integer oscillators and envelopes, 16-bit mono PCM.

Nothing here depends on floating point or a random generator, so a seeded sound comes out
byte for byte the same on every machine.
"""

from __future__ import annotations

from hashlib import sha256

from .errors import ValidationFailed, shown

KINDS = ("step", "spark", "chime")
RATES = (22050, 44100)
MIN_DURATION_MS, MAX_DURATION_MS = 20, 4000
_BASE_HZ = {"step": 95, "spark": 440, "chime": 660}


def _check(kind: str, seed: int, duration_ms: int, rate: int) -> None:
    if kind not in KINDS:
        raise ValidationFailed(f"kind must be one of {list(KINDS)} (got {shown(kind)}).")
    if not 0 <= seed < 2**64:
        raise ValidationFailed(f"seed must be 0 to 2**64-1 (got {shown(seed)}).")
    if not MIN_DURATION_MS <= duration_ms <= MAX_DURATION_MS:
        raise ValidationFailed(
            f"duration_ms must be {MIN_DURATION_MS} to {MAX_DURATION_MS} (got {shown(duration_ms)})."
        )
    if rate not in RATES:
        raise ValidationFailed(f"rate must be one of {list(RATES)} (got {shown(rate)}).")


def synthesize(kind: str, seed: int = 0, duration_ms: int = 240, rate: int = 22050) -> bytes:
    """Little-endian signed 16-bit mono samples for one effect."""
    _check(kind, seed, duration_ms, rate)
    count = rate * duration_ms // 1000
    base = _BASE_HZ[kind]
    key = seed.to_bytes(8, "little")
    noise = 0
    samples = bytearray()

    def triangle(frequency: int, index: int) -> int:
        phase = (frequency * index * 65536 // rate) % 65536
        return 32767 - 2 * abs(phase - 32768)

    for i in range(count):
        if i % 16 == 0:
            block = sha256(key + (i // 16).to_bytes(4, "little")).digest()
            noise = int.from_bytes(block[:2], "little") - 32768
        attack = min(1024, i * 1024 // max(1, count // 20))
        decay = (count - i) * 1024 // count
        fundamental = triangle(base, i)
        overtone = triangle(base * 3 // 2 if kind == "chime" else base * 2, i)
        if kind == "step":
            signal = (fundamental * 45 + noise * 45) // 100
        elif kind == "spark":
            signal = (fundamental * 55 + overtone * 22 + noise * 10) // 100
        else:
            signal = (fundamental * 65 + overtone * 20) // 100
        sample = signal * attack * decay * decay // (1024**3)
        samples.extend(sample.to_bytes(2, "little", signed=True))
    return bytes(samples)
