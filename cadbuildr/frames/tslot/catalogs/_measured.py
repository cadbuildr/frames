"""Slot series measured on a vendor's traced one-cell profile drawing.

Shared by the Bosch Rexroth and item catalogs: the slot ``opening`` and
``lip`` are the vendor's published values when it prints them, the chamber
(``depth``, ``undercut``, ``bottom``) and the centre ``bore`` are measured
on the traced drawing (``section.measure_slot_shape``), so a T-nut's fit is
checked against the real chamber.
"""

from __future__ import annotations

import math

from ..catalog import SlotSeries
from ..section import measure_slot_shape, polygon_area, traced_section

MEASURED = (
    "measured on the vendor's traced one-cell drawing ({key}): chamber depth "
    "and width under the lips; ``bottom`` = straight taper through the chamber "
    "width at mid-height"
)


def centre_bore(key: str) -> float:
    """Diameter of the traced centre hole of a one-cell drawing (the hole
    loop around the origin, as an equal-area circle)."""
    d = traced_section(key)
    best = None
    for h in d["holes"]:
        us = [p[0] for p in h]
        vs = [p[1] for p in h]
        if min(us) < 0 < max(us) and min(vs) < 0 < max(vs):
            a = abs(polygon_area([tuple(p) for p in h]))
            if best is None or a < best:
                best = a
    if best is None:
        raise ValueError(f"{key}: no centre hole in the traced drawing")
    return 2 * math.sqrt(best / math.pi)


def measured_series(
    name: str,
    pitch: float,
    key: str,
    thread: str,
    source: str,
    published: dict[str, float],
    corner_radius: float,
    approximated: dict[str, str] | None = None,
) -> SlotSeries:
    """A ``SlotSeries`` from the traced one-cell profile ``key``:
    ``published`` values (``opening`` / ``lip`` / ``bore`` / ``depth``…)
    win over measured ones."""
    d = traced_section(key)
    shape = measure_slot_shape([tuple(p) for p in d["outer"]], pitch)
    shape["bore"] = centre_bore(key)
    shape.update(published)
    measured = sorted(k for k in shape if k not in published)
    approx = {k: MEASURED.format(key=key) for k in measured}
    return SlotSeries(
        series=name,
        unit_system="metric",
        pitch=pitch,
        opening=round(shape["opening"], 3),
        lip=round(shape["lip"], 3),
        undercut=round(shape["undercut"], 3),
        bottom=round(shape["bottom"], 3),
        depth=round(shape["depth"], 3),
        bore=round(shape["bore"], 3),
        thread=thread,
        corner_radius=corner_radius,
        source=source,
        approximated=approx | dict(approximated or {}),
    )
