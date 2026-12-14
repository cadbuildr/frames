"""Frame accessories: leveling feet, casters, door hinges and handles.

Generic hardware of the T-slot world (no vendor part numbers: each part's
``part_number`` is our designation, e.g. ``FOOT-M8-40``, and its row in
``SIZES`` lists typical dimensions). Each one is a ``Connector`` (so the
BOM counts it) with anchors and interfaces:

- ``LevelingFoot`` / ``Caster``: threaded stem into a profile's tapped end
  bore. Anchor ``mount`` at the top of the base, +Z up the stem (into the
  profile): ``PlaneFace`` that mates face-to-face on a member's ``end_a`` /
  ``end_b``. ``TSlotFrame.add_feet()`` puts one under every downward
  member end.
- ``Hinge`` (assembly: two leaves, pin, revolute joint): surface-mount hinge, pivot
  along +Y at ``pivot``. ``leaf_a`` / ``leaf_b`` (``PlaneFace``, +Z into the
  profile they sit on) connect to a member's ``TSlot`` (planar: slide dx).
- ``DoorHandle``: U handle; ``mount`` (``PlaneFace``) on a slot, grip +Z.
"""

from __future__ import annotations

from typing import ClassVar

import math

from cadbuildr.foundation import (
    Assembly,
    BoolParameter,
    FloatParameter,
    RevoluteJoint,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.frames._library import assembly, part  # ids frames.tslot:<Class>

from .catalog import ConnectorSpec
from .connectors import ZINC_BLACK, Connector, thread_diameter
from .fastener_data import thread_data

FOOT_COLOR = "#3a3d42"
GRIP_COLOR = "#26292d"
WHEEL_COLOR = "#30343a"
_GENERIC = (
    "generic part: typical dimensions, our designation (not a vendor part number)"
)

# thread: (pad diameter, pad + base height, stem length)
FOOT_SIZES: dict[str, tuple[float, float, float]] = {
    "M5": (25.0, 12.0, 15.0),
    "M6": (30.0, 14.0, 20.0),
    "M8": (40.0, 16.0, 25.0),
    "M12": (60.0, 20.0, 30.0),
    "1/4-20": (32.0, 14.0, 19.0),
    "5/16-18": (40.0, 16.0, 25.0),
}

# wheel diameter: (wheel width, overall height incl. swivel housing, housing size)
CASTER_SIZES: dict[str, tuple[float, float, float]] = {
    "50": (20.0, 72.0, 38.0),
    "75": (24.0, 102.0, 50.0),
    "100": (30.0, 128.0, 60.0),
}

# leaf length along the profile: (leaf width each side, thickness, knuckle diameter)
HINGE_SIZES: dict[str, tuple[float, float, float]] = {
    "20": (20.0, 3.0, 8.0),
    "30": (30.0, 4.0, 10.0),
    "40": (40.0, 4.0, 12.0),
}

# handle centre distance: (grip height, bar diameter)
HANDLE_SIZES: dict[str, tuple[float, float]] = {
    "100": (30.0, 10.0),
    "120": (35.0, 12.0),
    "180": (40.0, 14.0),
}


def _spec(part_number: str, kind: str, description: str, dims: dict, thread=None):
    return ConnectorSpec(
        part_number=part_number,
        kind=kind,
        series="",
        description=description,
        dims=dims,
        source="generic",
        thread=thread,
        approximated={"dims": _GENERIC},
    )


@part(
    category="Caps & feet/Feet",
    name="Leveling foot (envelope)",
    description="Envelope (keep-out) of a swivel leveling foot with a threaded stem for a profile's "
    "tapped end bore; PlaneFace mount on a member end.",
    configurations={
        "M8 (40 series)": {"thread": "M8"},
        "1/4-20 (10 series)": {"thread": "1/4-20"},
    },
)
class LevelingFoot(Connector):
    """Leveling foot: pad below z = 0, stem up +Z into the profile end.

    Args:
        thread: stem thread; must match the profile's end tap (its series'
            fastener thread: 1/4-20 for 10 series, 5/16-18 for 15, M5 for
            20 mm, M8 for 40 mm).
    """

    kind: ClassVar[str] = "foot"

    def __init__(self, thread: OneOf[FOOT_SIZES] = "M8"):
        if thread not in FOOT_SIZES:
            raise ValueError(
                f"no leveling foot for thread {thread!r}; sizes: {', '.join(FOOT_SIZES)}"
            )
        pad, height, stem = FOOT_SIZES[thread]
        spec = _spec(
            f"FOOT-{thread}-{pad:g}",
            "foot",
            f"leveling foot {thread}, {pad:g} mm pad",
            {"pad": pad, "height": height, "stem": stem},
            thread,
        )
        super().__init__(spec)
        self.thread = thread
        self.height = height
        self.cylinder((0, 0, 0), (0, 0, 1), pad / 2, -height, -height * 0.45)
        self.cylinder((0, 0, 0), (0, 0, 1), pad * 0.3, -height * 0.45, 0.0)
        self.cylinder((0, 0, 0), (0, 0, 1), thread_diameter(thread) / 2, 0.0, stem)
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0)))
        self.add_anchor(make_anchor("floor", (0.0, 0.0, -height), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="foot_mount"), "mount")
        self.paint(FOOT_COLOR)


@part(
    category="Caps & feet/Casters",
    name="Caster (envelope)",
    description="Envelope (keep-out) of a swivel caster with a threaded stem for a profile's tapped end "
    "bore; PlaneFace mount on a member end.",
)
class Caster(Connector):
    """Swivel caster: housing and wheel below z = 0, stem up +Z.

    Args:
        wheel: wheel diameter, mm.
        thread: stem thread (the profile's end tap).
    """

    kind: ClassVar[str] = "caster"

    def __init__(
        self, wheel: OneOf[CASTER_SIZES] = "75", thread: OneOf[FOOT_SIZES] = "M8"
    ):
        wheel = str(wheel)
        if wheel not in CASTER_SIZES:
            raise ValueError(f"no {wheel} mm caster; sizes: {', '.join(CASTER_SIZES)}")
        thread_diameter(thread)
        d = float(wheel)
        width, height, housing = CASTER_SIZES[wheel]
        spec = _spec(
            f"CASTER-{wheel}-{thread}",
            "caster",
            f"swivel caster, {wheel} mm wheel, {thread} stem",
            {"wheel": d, "height": height, "housing": housing},
            thread,
        )
        super().__init__(spec)
        self.thread = thread
        self.height = height
        h = housing
        self.box(-h / 2, h / 2, -h / 2, h / 2, -6.0, 0.0)  # top plate / swivel
        self.box(-width / 2 - 3, width / 2 + 3, -4.0, 4.0, -height + d / 2, -6.0)
        self.cylinder((0, -width / 2, -height + d / 2), (0, 1, 0), d / 2, 0.0, width)
        self.cylinder((0, 0, 0), (0, 0, 1), thread_diameter(thread) / 2, 0.0, 20.0)
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0)))
        self.add_anchor(make_anchor("floor", (0.0, 0.0, -height), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="foot_mount"), "mount")
        self.paint(WHEEL_COLOR)


class HingeLeaf(Connector):
    """One leaf of a ``Hinge`` (not inserted on its own). Leaf ``a`` lies on
    -X, leaf ``b`` on +X, plate z in [0, t], pivot along +Y at (0, 0, k/2).
    Leaf a carries knuckles 1, 3, 5 of 5 and the pin; leaf b knuckles 2, 4,
    bored for the pin. Each leaf has one counterbored screw hole."""

    kind: ClassVar[str] = "hinge"

    def __init__(self, spec, side: str):
        super().__init__(spec, f"hinge_leaf_{side}")
        L, w, t, k = (spec.dims[n] for n in ("length", "leaf", "thickness", "knuckle"))
        sgn = -1.0 if side == "a" else 1.0
        x0, x1 = sorted((sgn * k / 2, sgn * w))
        self.box(x0, x1, -L / 2, L / 2, 0.0, t)
        seg = L / 5
        gap = 0.2  # running clearance between knuckles
        own = (0, 2, 4) if side == "a" else (1, 3)
        for i in own:
            y0 = -L / 2 + i * seg + (gap / 2 if i else 0.0)
            y1 = -L / 2 + (i + 1) * seg - (gap / 2 if i < 4 else 0.0)
            self.cylinder((0, y0, k / 2), (0, 1, 0), k / 2, 0.0, y1 - y0)
            bx0, bx1 = sorted((0.0, sgn * k / 2))
            self.box(bx0, bx1, y0, y1, 0.0, t)  # web: knuckle to plate
        pin_r = k / 4
        if side == "a":
            self.cylinder((0, -L / 2, k / 2), (0, 1, 0), pin_r, 0.0, L)
        else:
            self.cylinder(
                (0, -L / 2 - 1, k / 2), (0, 1, 0), pin_r + 0.1, 0.0, L + 2, cut=True
            )
        td = thread_data(spec.thread)
        hx = sgn * (w / 2 + k / 4)
        self.cylinder(
            (hx, 0, 0), (0, 0, 1), td.major * 1.1 / 2, -1.0, t + 1.0, cut=True
        )
        self.cylinder(
            (hx, 0, 0), (0, 0, 1), (td.cap_head + 0.5) / 2, t / 2, t + 1.0, cut=True
        )
        self.add_anchor(
            make_anchor(
                f"leaf_{side}", (hx, 0.0, 0.0), z_axis=(0, 0, -1), x_axis=(0, 1, 0)
            )
        )
        self.add_anchor(
            make_anchor("pivot", (0.0, 0.0, k / 2), z_axis=(0, 1, 0), x_axis=(1, 0, 0))
        )
        self.add_interface(PlaneFace(name="hinge_leaf"), f"leaf_{side}")
        self.paint(ZINC_BLACK)


@assembly(
    category="Doors/Hinges",
    name="Profile hinge",
    description="Surface-mount hinge for T-slot doors: two leaves with "
    "interleaved knuckles on a pin, a revolute joint between them (angle), "
    "counterbored screw holes; leaf faces are PlaneFace (planar on a TSlot).",
)
class Hinge(Assembly):
    """Hinge: leaf A grounded, leaf B on a revolute joint about the pin
    (+Y), ``angle`` degrees from flat (0 = both leaves in one plane).
    ``leaf_a`` (assembly anchor + PlaneFace interface): +Z into the profile
    leaf A sits on, +X along the pivot. ``hinge.leaf_b`` is leaf B's Part
    (its ``leaf_b`` interface follows the rotation).

    Estimated: knuckle count (5), pin diameter (knuckle / 2), counterbore
    for a socket head screw of the thread; the sizes table is generic.

    Args:
        size: leaf length along the pivot (mm) = the profile size it suits.
        thread: screw thread of the mounting holes.
        angle: opening angle of leaf B, degrees.
    """

    kind: ClassVar[str] = "hinge"

    def __init__(
        self,
        size: OneOf[HINGE_SIZES] = "30",
        thread: OneOf[FOOT_SIZES] = "M6",
        angle: Num(min=-180, max=180, step=5, unit="deg") = 0.0,
    ):
        size = str(size)
        if size not in HINGE_SIZES:
            raise ValueError(f"no {size} mm hinge; sizes: {', '.join(HINGE_SIZES)}")
        thread_diameter(thread)
        L = float(size)
        w, t, k = HINGE_SIZES[size]
        spec = _spec(
            f"HINGE-{size}-{thread}",
            "hinge",
            f"profile hinge {size} mm, {thread} screws",
            {"length": L, "leaf": w, "thickness": t, "knuckle": k},
            thread,
        )
        self.spec = spec
        self.part_number = spec.part_number
        self.description = spec.description
        self.thread = thread
        self.name = StringParameter(value=f"hinge_{size}")
        self.leaf_a = HingeLeaf(spec, "a")
        self.leaf_b = HingeLeaf(spec, "b")
        self.ground(self.leaf_a)
        self.add_joint(
            RevoluteJoint(
                parent_anchor=self.leaf_a.anchor("pivot"),
                child_anchor=self.leaf_b.anchor("pivot"),
                flip=BoolParameter(value=False),
                angle=FloatParameter(value=math.radians(float(angle))),
            )
        )
        hx = -(w / 2 + k / 4)
        self.add_anchor(
            make_anchor("leaf_a", (hx, 0.0, 0.0), z_axis=(0, 0, -1), x_axis=(0, 1, 0))
        )
        self.add_anchor(
            make_anchor("pivot", (0.0, 0.0, k / 2), z_axis=(0, 1, 0), x_axis=(1, 0, 0))
        )
        self.add_interface(PlaneFace(name="hinge_leaf"), "leaf_a")

    def named(self, name: str):
        self.name = StringParameter(value=name)
        return self


@part(
    category="Doors/Handles",
    name="Door handle (envelope)",
    description="Envelope (keep-out) of a U handle for T-slot doors and guards; PlaneFace mount "
    "(planar on a profile's TSlot).",
)
class DoorHandle(Connector):
    """U handle: two posts ``centers`` apart along X, grip bar at +Z.

    Args:
        centers: distance between the mounting screws, mm.
    """

    kind: ClassVar[str] = "handle"

    def __init__(self, centers: OneOf[HANDLE_SIZES] = "120"):
        centers = str(centers)
        if centers not in HANDLE_SIZES:
            raise ValueError(
                f"no {centers} mm handle; sizes: {', '.join(HANDLE_SIZES)}"
            )
        c = float(centers)
        h, d = HANDLE_SIZES[centers]
        spec = _spec(
            f"HANDLE-{centers}",
            "handle",
            f"U door handle, {centers} mm centres",
            {"centers": c, "height": h, "diameter": d},
        )
        super().__init__(spec)
        for x in (-c / 2, c / 2):
            self.cylinder((x, 0, 0), (0, 0, 1), d / 2, 0.0, h)
        self.cylinder((-c / 2 - d / 2, 0, h - d / 2), (1, 0, 0), d / 2, 0.0, c + d)
        self.add_anchor(make_anchor("mount", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="handle_mount"), "mount")
        self.paint(GRIP_COLOR)


FEET = {"leveling": LevelingFoot, "caster": Caster}


def foot(kind: str, thread: str, wheel: str = "75") -> Connector:
    """A foot of ``kind`` (``"leveling"`` / ``"caster"``) for ``thread``."""
    if kind == "leveling":
        return LevelingFoot(thread)
    if kind == "caster":
        return Caster(wheel, thread)
    raise ValueError(f"feet must be one of {tuple(FEET)} or None, got {kind!r}")


__all__ = [
    "CASTER_SIZES",
    "Caster",
    "DoorHandle",
    "FEET",
    "FOOT_SIZES",
    "HANDLE_SIZES",
    "HINGE_SIZES",
    "Hinge",
    "HingeLeaf",
    "LevelingFoot",
    "foot",
]
