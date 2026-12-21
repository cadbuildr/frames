"""Frames & T-slot interface types and mate rules.

Conventions (every anchor's +Z is the outward normal of its face):

* ``TSlotChannel(slot, series)`` (slot opening along an extrusion face, +Z
  outward, +X along the extrusion) <-> ``TSlotNut(slot, series, thread)``
  (T-nut seat): **planar** (slides along the channel), matching ``slot`` and
  ``series``.
* ``TSlotChannel(slot, series)`` <-> ``GussetSeat(slot, series)`` (corner
  bracket / gusset mounting face): **planar**, matching ``slot`` and
  ``series``.
* ``ExtrusionEnd(width, height, series)`` (cut end of an extrusion or hollow
  member, +Z outward) <-> ``EndCap(width, height, series)`` (end cap seat,
  +Z into the member): **rigid**, matching ``width`` and ``height``.
"""

from __future__ import annotations

from cadbuildr.foundation.interfaces import Interface, mate_rule

__all__ = [
    "EndCap",
    "ExtrusionEnd",
    "GussetSeat",
    "TSlotChannel",
    "TSlotNut",
]


class TSlotChannel(Interface):
    """T-slot channel along an extrusion face (+Z outward, +X along the slot)."""

    PARAMS = ("slot", "series")
    ROLE = "female"


class TSlotNut(Interface):
    """T-nut mating seat that slides inside a T-slot channel."""

    PARAMS = ("slot", "series", "thread")
    ROLE = "male"


class GussetSeat(Interface):
    """Mounting face of a corner bracket or gusset sitting on a T-slot channel."""

    PARAMS = ("slot", "series")
    ROLE = "male"


class ExtrusionEnd(Interface):
    """Cut end face of an extrusion or structural member (+Z outward)."""

    PARAMS = ("width", "height", "series")
    ROLE = "female"


class EndCap(Interface):
    """Mating seat of an end cap closing a matching extrusion/member end."""

    PARAMS = ("width", "height", "series")
    ROLE = "male"


@mate_rule(TSlotChannel, TSlotNut, joint="planar", equal=["slot", "series"])
def tslot_nut_in_channel(channel, nut, ctx):
    """A T-nut seated in a T-slot channel of matching slot width and series."""
    return None


@mate_rule(TSlotChannel, GussetSeat, joint="planar", equal=["slot", "series"])
def gusset_on_channel(channel, gusset, ctx):
    """A corner bracket or gusset seated against a T-slot channel."""
    return None


@mate_rule(ExtrusionEnd, EndCap, equal=["width", "height"])
def end_cap_on_extrusion(end, cap, ctx):
    """An end cap closing an extrusion or tube end of matching width and height."""
    return None
