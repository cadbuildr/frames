"""Infill panels held in the T-slots, and doors per profile series.

A panel "inserted into the T-slot" is larger than the visible opening by
the series' allowance (80/20 catalog p. 4-5, "Tip: When sizing a panel
that will be inserted into the T-slot, be sure to add extra material":
10 series .500", 15 series .750", 20 mm 10 mm, 25 mm 14 mm, 30 mm 15 mm,
40 mm 22 mm, 45 mm 24 mm — https://downloads.8020.net/downloads/misc/download/id/374
PDF p. 362). Its thickness must pass the slot opening.

Bosch Rexroth / item / b20 do not print an allowance here: ``Estimated:``
2 x (slot depth - 1.5 mm), which reproduces 80/20's 40 / 45 series values
within 1 mm (tested).

Material densities (g/cm³, ``MATERIALS``), Estimated (typical datasheet
values): polycarbonate 1.20, acrylic (PMMA) 1.19, HDPE 0.95, aluminium
composite (ACM, 3-4 mm) 1.40 average, aluminium sheet 2.70.
"""

from __future__ import annotations

from typing import Optional

from cadbuildr.foundation import (
    Assembly,
    Point,
    Rectangle,
    RigidJoint,
    Sketch,
    StringParameter,
    Extrusion,
    make_anchor,
)
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.frames._library import assembly, part  # ids frames.tslot:<Class>

from .accessories import HANDLE_SIZES, DoorHandle
from .builders import TSlotRectangle
from .catalog import INCH
from .connectors import _Solid
from .profile import PROFILES, as_profile

# series -> total allowance (mm), 80/20 catalog p. 4-5
ALLOWANCE_8020 = {
    "10": 0.500 * INCH,
    "15": 0.750 * INCH,
    "20": 10.0,
    "25": 14.0,
    "30": 15.0,
    "40": 22.0,
    "45": 24.0,
}
MATERIALS = {
    "polycarbonate": 1.20,
    "acrylic": 1.19,
    "hdpe": 0.95,
    "acm": 1.40,
    "aluminium": 2.70,
}
PANEL_COLORS = {
    "polycarbonate": "#d7e6ee",
    "acrylic": "#e3eef3",
    "hdpe": "#f0f0ea",
    "acm": "#8f969d",
    "aluminium": "#b9bec4",
}
# Clearance kept between the panel and the slot opening, mm (Estimated).
SLOT_CLEARANCE = 0.2


class PanelFitError(ValueError):
    """The panel is too thick for the slot (or too small for the opening)."""


def panel_allowance(profile) -> float:
    """Total extra size (mm) a slot-held panel needs over the visible
    opening, for ``profile`` (part number or ``TSlotProfile``)."""
    prof = as_profile(profile)
    s = prof.series
    if prof.catalog.name in ("8020",) and s.series in ALLOWANCE_8020:
        return ALLOWANCE_8020[s.series]
    return 2 * (s.depth - 1.5)


def max_panel_thickness(profile) -> float:
    """Thickest panel that passes the slot opening (mm)."""
    return as_profile(profile).series.opening - SLOT_CLEARANCE


MATERIAL_NAMES = list(MATERIALS)


@part(
    category="Panels/Infill",
    name="Infill panel (in the slots)",
    description="Sheet panel held in the T-slots of a frame opening: visible "
    "size + the series' insertion allowance; thickness checked against the "
    "slot opening.",
    configurations={
        "1010 polycarbonate 400 x 300": {
            "profile": "1010",
            "width": 400,
            "height": 300,
        },
        "40-4040 acrylic 600 x 400": {
            "profile": "40-4040",
            "width": 600,
            "height": 400,
            "thickness": 6,
            "material": "acrylic",
        },
    },
)
class InfillPanel(_Solid):
    """Panel for a frame opening of ``width`` x ``height`` (visible, between
    the profiles' faces), cut ``panel_allowance`` larger so its edges sit
    in the slots. Local frame: centred, XY = panel plane, z in
    [-t/2, t/2]. Anchor ``center`` (mid-plane), ``PlaneFace`` ``back``.

    Args:
        profile: frame profile part number (sets the slot and allowance).
        width: visible opening along X, mm.
        height: visible opening along Y, mm.
        thickness: sheet thickness, mm (default: 1/4 in / 6 mm or the
            thickest standard sheet that fits the slot).
        material: polycarbonate, acrylic, hdpe, acm or aluminium.
    """

    def __init__(
        self,
        profile: OneOf[PROFILES] = "1010",
        width: Num(min=20, max=3000) = 400.0,
        height: Num(min=20, max=3000) = 300.0,
        thickness: Optional[float] = None,
        material: OneOf[MATERIAL_NAMES] = "polycarbonate",
    ):
        super().__init__()
        prof = as_profile(profile)
        if material not in MATERIALS:
            raise PanelFitError(
                f"unknown panel material {material!r}; known: {', '.join(MATERIALS)}"
            )
        if min(width, height) <= 0:
            raise PanelFitError(f"opening must be > 0, got {width} x {height}")
        t_max = max_panel_thickness(prof)
        if thickness is None:
            sheets = (6.35, 6.0, 5.0, 4.0, 3.0, 2.0)
            thickness = next(t for t in sheets if t <= t_max)
        if thickness > t_max + 1e-9:
            raise PanelFitError(
                f"a {thickness:g} mm panel does not pass the {prof.part_number} "
                f"slot opening ({prof.series.opening:g} mm; max {t_max:.2f} mm)"
            )
        add = panel_allowance(prof)
        self.profile = prof
        self.visible = (float(width), float(height))
        self.size = (width + add, height + add, float(thickness))
        self.thickness = float(thickness)
        self.material = material
        W, H, t = self.size
        self.weight = W * H * t * MATERIALS[material] * 1e-6  # kg
        self.part_number = None
        self.description = (
            f"{material} infill panel {W:.1f} x {H:.1f} x {t:g} mm "
            f"(opening {width:g} x {height:g} + {add:.1f} in the {prof.part_number} slots)"
        )
        self.name = StringParameter(value="infill_panel")
        sk = Sketch(self.xy())
        rect = Rectangle.from_center_and_sides(Point(sk, 0.0, 0.0), W, H)
        self.add_operation(Extrusion(rect, t / 2, start=-t / 2))
        self.add_anchor(make_anchor("center", (0.0, 0.0, 0.0)))
        self.add_anchor(make_anchor("back", (0.0, 0.0, -t / 2), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="panel"), "back")
        self.paint(PANEL_COLORS[material])


@assembly(
    category="Panels/Doors",
    name="T-slot door",
    description="Door leaf: a rectangle frame of the profile with an infill "
    "panel in its slots and a U handle; any catalog's profile.",
    configurations={
        "1010 door 500 x 700": {"profile": "1010", "width": 500, "height": 700},
        "item 8 door 600 x 800": {"profile": "0.0.026.03", "width": 600, "height": 800},
        "Bosch 45 door 600 x 900": {
            "profile": "3842992425",
            "width": 600,
            "height": 900,
        },
    },
)
class TSlotDoor(Assembly):
    """Door leaf lying in XY (outer ``width`` x ``height``), profile flat,
    infill panel on the profiles' slot plane, handle on the +X stile.

    Args:
        profile: profile part number (any catalog).
        width: outer width (X), mm.
        height: outer height (Y), mm.
        thickness: panel thickness, mm (default: thickest standard sheet).
        material: panel material.
        handle: handle centre distance, mm.
    """

    def __init__(
        self,
        profile: OneOf[PROFILES] = "1010",
        width: Num(min=100, max=3000) = 500.0,
        height: Num(min=100, max=3000) = 700.0,
        thickness: Optional[float] = None,
        material: OneOf[MATERIAL_NAMES] = "polycarbonate",
        handle: OneOf[list(HANDLE_SIZES)] = "120",
    ):
        super().__init__()
        prof = as_profile(profile)
        u, v = prof.spec.width, prof.spec.height
        self.name = StringParameter(value=f"door_{prof.part_number}")
        frame = TSlotRectangle(width, height, prof.part_number, "corner_bracket")
        panel = InfillPanel(
            prof.part_number, width - 2 * u, height - 2 * u, thickness, material
        )
        frame.add_anchor(make_anchor("infill", (0.0, 0.0, v / 2)))
        frame.add_anchor(make_anchor("handle_seat", (width / 2 - u / 2, 0.0, v)))
        h = DoorHandle(handle)
        self.ground(frame)
        self.add_joint(
            RigidJoint(
                parent_anchor=frame.anchor("infill"),
                child_anchor=panel.anchor("center"),
            )
        )
        self.add_joint(
            RigidJoint(
                parent_anchor=frame.anchor("handle_seat"),
                child_anchor=h.anchor("mount"),
            )
        )
        # not ``self.frame``: that is the assembly's own placement Frame
        self.rectangle, self.panel, self.handle = frame, panel, h
        self.problems = frame.problems()

    def bom(self):
        rows = list(self.rectangle.bom())
        return rows, self.panel.description, self.handle.part_number

    def __checks__(self):
        return [
            {
                "severity": (
                    "error"
                    if p.kind in ("length", "fit", "interference")
                    else "warning"
                ),
                "code": f"tslot.{p.kind}",
                "message": p.message,
            }
            for p in self.problems
        ]
