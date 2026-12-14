"""Thread and drive data for the fasteners drawn by this library.

Sources (all mm):

- Metric threads: ISO 261 / ISO 724 (major diameter, pitch) and the ISO 2306
  tap drill (≈ the internal minor diameter) for the tapped holes.
- Unified (UNC) threads: ASME B1.1 major diameter / TPI and the standard tap
  drill (#7 for 1/4-20, F for 5/16-18, #21 for 10-32).
- Hex socket keys: ISO 7380-1 (button head) and ISO 4762 (socket head cap
  screw) ``s`` and minimum key engagement ``t``; ASME B18.3 for inch
  button head / socket head cap screws.

``Estimated:`` the inch button-head key engagement ``t`` (B18.3 lists a
minimum; the drawn value is that minimum).
"""

from __future__ import annotations

from dataclasses import dataclass

IN = 25.4


@dataclass(frozen=True)
class ThreadData:
    major: float
    pitch: float
    tap_drill: float  # ≈ internal minor diameter, the drawn tapped-hole bore
    button_key: float  # hex socket across flats, button head
    button_key_depth: float
    cap_key: float  # hex socket across flats, socket head cap screw
    cap_key_depth: float
    cap_head: float  # ISO 4762 / B18.3 head diameter dk
    cap_height: float  # head height k


THREADS: dict[str, ThreadData] = {
    "M4": ThreadData(4.0, 0.7, 3.3, 2.5, 1.3, 3.0, 2.0, 7.0, 4.0),
    "M5": ThreadData(5.0, 0.8, 4.2, 3.0, 1.3, 4.0, 2.5, 8.5, 5.0),
    "M6": ThreadData(6.0, 1.0, 5.0, 4.0, 1.5, 5.0, 3.0, 10.0, 6.0),
    "M8": ThreadData(8.0, 1.25, 6.8, 5.0, 2.3, 6.0, 4.0, 13.0, 8.0),
    "M12": ThreadData(12.0, 1.75, 10.2, 8.0, 4.3, 10.0, 6.0, 18.0, 12.0),
    "10-32": ThreadData(
        0.190 * IN,
        IN / 32,
        0.159 * IN,
        0.125 * IN,
        0.060 * IN,
        0.156 * IN,
        0.095 * IN,
        0.312 * IN,
        0.190 * IN,
    ),
    "1/4-20": ThreadData(
        0.250 * IN,
        IN / 20,
        0.201 * IN,
        0.156 * IN,
        0.080 * IN,
        0.188 * IN,
        0.120 * IN,
        0.375 * IN,
        0.250 * IN,
    ),
    "5/16-18": ThreadData(
        0.3125 * IN,
        IN / 18,
        0.257 * IN,
        0.188 * IN,
        0.100 * IN,
        0.250 * IN,
        0.151 * IN,
        0.469 * IN,
        0.3125 * IN,
    ),
}


def thread_data(thread: str | None) -> ThreadData:
    if thread not in THREADS:
        raise ValueError(f"unknown thread {thread!r}; known: {', '.join(THREADS)}")
    return THREADS[thread]
