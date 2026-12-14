"""Showcase projects built from the library's own frames and hardware.

Each project is one ``@assembly`` with one sub-assembly per functional
group (frame, door, panels…), placed by anchors and joints (no hand-written
transforms), with a rolled-up ``bom_table()`` and ``problems()``:

- ``Workbench``: table frame, shelf, worktop, leveling feet.
- ``Enclosure``: box frame skinned with panels, a hinged front door
  (``door_angle`` drives a revolute joint) with a handle.
- ``PrinterFrame``: a 20 mm / 6 mm slot cube with a gantry-level rail
  rectangle for a 3D printer / small CNC (stdlib motion parts connect to
  the members' ``TSlot`` interfaces).
"""

from __future__ import annotations

import math

from cadbuildr.foundation import (
    Assembly,
    FloatParameter,
    RevoluteJoint,
    RigidJoint,
    make_anchor,
)
from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.frames._library import assembly  # ids frames.tslot:<Class>
from cadbuildr.frames import box_edges, rectangle

from .accessories import HINGE_SIZES, DoorHandle, Hinge
from .bom import BomRow
from .builders import FEET_KINDS, TSlotRectangle, TSlotTable, _check_dims, _insets
from .frame import FrameCheckError, Panel, Problem, TSlotFrame
from .joints import JOINT_TYPES
from .profile import PROFILES, as_profile

# leaf B of the hinges turns the same way as the door
HINGE_SIGN = -1.0


class _Project(Assembly):
    """BOM / check roll-up over the project's frames and loose parts."""

    def _setup(self) -> None:
        self.tslot_frames: list[TSlotFrame] = []
        self.loose: list = []  # (part, category)
        self._frame_problems: list[Problem] = []

    def _add_frame(self, frame: TSlotFrame, name: str, place: bool = True) -> None:
        """Check ``frame`` (a frame can no longer be checked on its own once
        it is a sub-assembly) and add it."""
        frame.name.value = name
        self._frame_problems += [
            Problem(p.kind, f"{name}: {p.message}") for p in frame.problems()
        ]
        self.tslot_frames.append(frame)
        if place:
            self.add_component(frame)

    def bom(self) -> list[BomRow]:
        rows: list[BomRow] = []
        for f in self.tslot_frames:
            rows += f.bom()
        merged: dict[tuple, BomRow] = {}
        for r in rows + [self._loose_row(p, c) for p, c in self.loose]:
            key = (r.category, r.part_number, r.description, r.cut_length)
            if key in merged:
                m = merged[key]
                w = None if m.weight is None else m.weight + (r.weight or 0.0)
                merged[key] = BomRow(
                    0,
                    m.category,
                    m.part_number,
                    m.description,
                    m.qty + r.qty,
                    m.cut_length,
                    w,
                )
            else:
                merged[key] = r
        return [
            BomRow(
                i + 1,
                r.category,
                r.part_number,
                r.description,
                r.qty,
                r.cut_length,
                r.weight,
            )
            for i, r in enumerate(merged.values())
        ]

    @staticmethod
    def _loose_row(part, category: str) -> BomRow:
        return BomRow(
            0, category, getattr(part, "part_number", None), part.description, 1
        )

    def bom_table(self) -> str:
        lines = [
            f"{r.qty:>4}  {r.part_number or '-':<18} {r.description}"
            for r in self.bom()
        ]
        return "\n".join(["Qty   Part #             Description"] + lines)

    def problems(self, strict: bool = False) -> list[Problem]:
        """Every frame's ``problems()`` (run when the frame was built, see
        ``TSlotFrame.problems``), names prefixed by the frame. The frames
        report them to foundation's ``check()`` through their own
        ``__checks__`` hook."""
        if strict and self._frame_problems:
            raise FrameCheckError(self._frame_problems)
        return list(self._frame_problems)


@assembly(
    category="Projects/Workshop",
    name="Workbench",
    description="T-slot workbench: table frame with a shelf, a worktop and a "
    "shelf board, on leveling feet or casters.",
    featured=True,
    configurations={
        "1515 bench 1500 x 750": {
            "width": 1500,
            "depth": 750,
            "height": 900,
            "series": "1515",
        },
        "1010 bench 1200 x 600": {
            "width": 1200,
            "depth": 600,
            "height": 850,
            "series": "1010",
        },
    },
)
class Workbench(_Project):
    """Workbench.

    Args:
        width: outer width (X), mm.
        depth: outer depth (Y), mm.
        height: frame height without feet, mm.
        series: profile part number.
        joints: joint hardware.
        shelf_height: top of the shelf rails, mm.
        top_thickness: worktop thickness, mm.
        shelf_thickness: shelf board thickness, mm.
        feet: "leveling", "caster" or None.
    """

    def __init__(
        self,
        width: Num(min=400, max=4000) = 1500.0,
        depth: Num(min=300, max=2000) = 750.0,
        height: Num(min=400, max=1500) = 900.0,
        series: OneOf[PROFILES] = "1515",
        joints: OneOf[JOINT_TYPES] = "anchor",
        shelf_height: Num(min=100, max=1000) = 200.0,
        top_thickness: Num(min=6, max=60) = 25.0,
        shelf_thickness: Num(min=3, max=40) = 12.0,
        feet: OneOf[FEET_KINDS] = "leveling",
    ):
        self._setup()
        frame = TSlotTable(
            width,
            depth,
            height,
            series,
            joints,
            shelf_height=shelf_height,
            top_thickness=top_thickness,
            feet=feet,
        )
        self.main_frame = frame
        self._add_frame(frame, "frame")
        # shelf board on the long shelf rails, between the legs
        p = frame.layout.members[0].profile.section
        leg = min(p.width, p.height)
        board = Panel(width - 2 * leg, depth, shelf_thickness, name="shelf_board")
        self.add_anchor(make_anchor("shelf_top", (0.0, 0.0, shelf_height)))
        self.add_joint(
            RigidJoint(
                parent_anchor=self.anchor("shelf_top"),
                child_anchor=board.anchor("back"),
            )
        )
        self.shelf = board
        self.loose.append((board, "panel"))


@assembly(
    category="Projects/Enclosures",
    name="Enclosure",
    description="T-slot enclosure: box frame skinned with panels, a hinged "
    "front door (revolute joint, door_angle) with two hinges and a handle.",
    featured=True,
    configurations={
        "2020 printer enclosure 500": {
            "width": 500,
            "depth": 500,
            "height": 550,
            "series": "B20-2020",
        },
        "1010 machine guard": {
            "width": 800,
            "depth": 600,
            "height": 700,
            "series": "1010",
        },
    },
)
class Enclosure(_Project):
    """Enclosure with a door on the front (-Y) face, hinged on the left post.

    Args:
        width: outer width (X), mm.
        depth: outer depth (Y), mm.
        height: outer height (Z), mm.
        series: profile part number.
        panel_thickness: wall / door panel thickness, mm.
        door_angle: door opening angle, degrees (0 = closed).
        feet: "leveling", "caster" or None.
    """

    def __init__(
        self,
        width: Num(min=200, max=3000) = 500.0,
        depth: Num(min=200, max=3000) = 500.0,
        height: Num(min=200, max=3000) = 550.0,
        series: OneOf[PROFILES] = "B20-2020",
        panel_thickness: Num(min=2, max=12, step=0.5) = 4.0,
        door_angle: Num(min=0, max=110, step=5, unit="deg") = 0.0,
        feet: OneOf[FEET_KINDS] = None,
    ):
        self._setup()
        prof = as_profile(series)
        _check_dims(prof, width=width, depth=depth, height=height)
        joints = "corner_bracket"
        frame = TSlotFrame(
            box_edges(
                width - prof.section.height,
                depth - prof.section.width,
                height - prof.section.height,
                center=(0.0, 0.0, prof.section.height / 2),
            ),
            prof,
            joints=joints,
            _skip_caps_at=("top", "bottom") if feet else ("top",),  # under the roof
        )
        for face in ("back", "left", "right", "top"):
            frame.add_panel(face, panel_thickness)
        if feet:
            frame.add_feet(feet)
        # hinge seats on the front-left post's front-facing slot (frame
        # anchors are added before the frame becomes a sub-assembly)
        (x0, y0, z0), (x1, _, z1) = frame.bounds()
        post = self._post(frame, x0, y0)
        slot = frame.slot_facing(post, (0.0, -1.0, 0.0))
        seats = []
        for i, z in enumerate((z0 + 0.2 * (z1 - z0), z0 + 0.8 * (z1 - z0))):
            seat = frame.slot_anchor_at(post, slot, (x0, y0, z), name=f"hinge_seat_{i}")
            frame.add_anchor(seat)
            seats.append(seat.name.value)
        self.main_frame = frame
        self._add_frame(frame, "frame")
        thread = (
            prof.series.thread if prof.series.thread in ("M5", "M6", "M8") else "M6"
        )
        hinge_size = "20" if prof.section.width < 30 else "30"
        hinges = []
        for i, seat in enumerate(seats):
            # leaf B swings with the door (same axis, same angle)
            h = Hinge(hinge_size, thread, angle=HINGE_SIGN * float(door_angle))
            h.named(f"hinge_{i + 1}")
            self.add_joint(
                RigidJoint(
                    parent_anchor=frame.anchor(seat), child_anchor=h.anchor("leaf_a")
                )
            )
            hinges.append(h)
            self.loose.append((h, "connector"))
        self.hinges = hinges

        # the door: a rectangle frame of the same profile with a panel,
        # revolving about the hinge line (vertical, at the front-left edge)
        door_w, door_h = x1 - x0, z1 - z0
        door = TSlotRectangle(door_w, door_h, series, joints)
        door.add_panel("top", panel_thickness)
        handle = DoorHandle("120" if door_h > 300 else "100")
        dz = door.size[2] + panel_thickness  # on the door panel
        door.add_anchor(
            make_anchor(
                "handle_seat",
                (door_w / 2 - prof.section.width / 2, 0.0, dz),
                z_axis=(0, 0, 1),
                x_axis=(0, 1, 0),
            )
        )
        # the hinges' pin axis: in front of the post's slot by half a
        # knuckle, offset towards the door by the leaf; the door turns about
        # it (its back face one leaf thickness out from the frame)
        hw, leaf_t, knuckle = HINGE_SIZES[hinge_size]
        pivot_x = frame.layout.members[post].origin[0] + hw / 2 + knuckle / 4
        # hinge line of the door: on the pin axis, z axis along the door's Y
        door.add_anchor(
            make_anchor(
                "hinge_line",
                (-door_w / 2 + (pivot_x - x0), -door_h / 2, knuckle / 2 - leaf_t),
                z_axis=(0, -1, 0),  # face-to-face (default flip) on the enclosure axis
                x_axis=(1, 0, 0),
            )
        )
        door.add_joint(
            RigidJoint(
                parent_anchor=door.anchor("handle_seat"),
                child_anchor=handle.anchor("mount"),
            )
        )
        self._add_frame(door, "door", place=False)
        self.loose.append((handle, "connector"))
        # enclosure hinge line: front-left vertical edge, door lying in XZ
        # the door's back sits on the hinge leaves (one leaf thickness out)
        self.add_anchor(
            make_anchor(
                "door_hinge",
                (pivot_x, y0 - knuckle / 2, z0),
                z_axis=(0, 0, 1),
                x_axis=(1, 0, 0),
            )
        )
        self.door = door
        self.add_joint(
            RevoluteJoint(
                parent_anchor=self.anchor("door_hinge"),
                child_anchor=door.anchor("hinge_line"),
                angle=FloatParameter(value=-math.radians(float(door_angle))),
            )
        )

    @staticmethod
    def _post(frame: TSlotFrame, x: float, y: float) -> int:
        best = None
        for i, m in enumerate(frame.layout.members):
            if abs(abs(m.basis[0][2]) - 1.0) > 1e-6:
                continue
            d = (m.origin[0] - x) ** 2 + (m.origin[1] - y) ** 2
            if best is None or d < best[0]:
                best = (d, i)
        if best is None:
            raise ValueError("the enclosure frame has no posts")
        return best[1]


@assembly(
    category="Projects/Machines",
    name="3D printer frame",
    description="A 20 mm / 6 mm slot cube with a gantry-level rail rectangle, "
    "corner brackets and feet: the frame of a Cartesian 3D printer or small CNC.",
    configurations={
        "Printer 400 cube": {
            "width": 400,
            "depth": 400,
            "height": 450,
            "gantry_height": 380,
        },
        "Large 600": {
            "width": 600,
            "depth": 600,
            "height": 650,
            "gantry_height": 580,
            "series": "B20-2040",
        },
    },
)
class PrinterFrame(_Project):
    """Printer frame: box + a rail rectangle at ``gantry_height``.

    Args:
        width: outer width (X), mm.
        depth: outer depth (Y), mm.
        height: outer height (Z), mm.
        gantry_height: top of the gantry rails, mm.
        series: profile part number (20 mm system by default).
        feet: "leveling", "caster" or None.
    """

    def __init__(
        self,
        width: Num(min=200, max=1500) = 400.0,
        depth: Num(min=200, max=1500) = 400.0,
        height: Num(min=200, max=1500) = 450.0,
        gantry_height: Num(min=100, max=1500) = 380.0,
        series: OneOf[PROFILES] = "B20-2020",
        feet: OneOf[FEET_KINDS] = "leveling",
    ):
        self._setup()
        prof = as_profile(series)
        _check_dims(prof, width=width, depth=depth, height=height)
        ix, iy, iz = _insets(prof)
        if not 4 * iz < gantry_height < height - 4 * iz:
            raise ValueError(
                f"gantry_height={gantry_height:g} mm must be between {4 * iz:g} "
                f"and {height - 4 * iz:g} mm"
            )
        skeleton = box_edges(
            width - 2 * ix, depth - 2 * iy, height - 2 * iz, center=(0.0, 0.0, iz)
        )
        skeleton += rectangle(
            width - 2 * ix, depth - 2 * iy, (0.0, 0.0, gantry_height - iz)
        )
        frame = TSlotFrame(
            skeleton,
            prof,
            joints="corner_bracket",
            _skip_caps_at=("bottom",) if feet else (),
        )
        if feet:
            frame.add_feet(feet)
        self.main_frame = frame
        self._add_frame(frame, "frame")
