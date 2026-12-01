"""Where to cut a recording into windows for Phonon-2.

Copyright 2026 Subtitld contributors
SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations


def _quietest(samples, start: int, end: int, rate: int) -> int:
    """The middle of the quietest tenth of a second in samples[start:end]."""
    frame = rate // 10
    best, best_at = None, (start + end) // 2
    view = memoryview(samples)
    for at in range(start, max(start + 1, end - frame), frame):
        chunk = view[at:at + frame]
        energy = sum(x * x for x in chunk[::4])
        if best is None or energy < best:
            best, best_at = energy, at + frame // 2
    return best_at


def windows(samples, spans: list[tuple[int, int]], rate: int, max_sec: float,
            min_sec: float) -> list[tuple[int, int]]:
    """The whole recording, cut into windows of at most `max_sec`.

    Silero VAD misses speech under music and effects, so it does not decide
    what is transcribed: every window goes to Phonon-2, which hears what
    it hears. VAD's pauses (`spans` are its stretches of speech) only
    decide where a window ends, as late as one falls between `min_sec` and
    `max_sec`; where it found none, the quietest moment there.
    """
    total = len(samples)
    gaps = [(a_end, b_start) for (_a, a_end), (b_start, _b) in zip(spans, spans[1:])]
    if spans:
        gaps = [(0, spans[0][0])] + gaps + [(spans[-1][1], total)]
    else:
        gaps = []
    out: list[tuple[int, int]] = []
    start = 0
    longest, shortest = int(max_sec * rate), int(min_sec * rate)
    while start < total:
        if total - start <= longest:
            out.append((start, total))
            break
        low, high = start + shortest, start + longest
        inside = [(max(a, low), min(b, high)) for a, b in gaps if b > low and a < high]
        if inside:
            # The latest pause: cut in its middle, or as near as the range allows.
            a, b = max((g for g in gaps if g[1] > low and g[0] < high), key=lambda g: g[1])
            cut = min(max((a + b) // 2, low), high)
        else:
            cut = _quietest(samples, low + (high - low) // 2, high, rate)
        out.append((start, cut))
        start = cut
    return out


def silent(samples, start: int, end: int, floor: float = 1e-3) -> bool:
    """True when samples[start:end] is all but digital silence (under -60 dBFS)."""
    view = memoryview(samples)[start:end:8]
    return not any(abs(x) > floor for x in view)
