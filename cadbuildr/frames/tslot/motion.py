"""Linear motion on T-slot profiles: slot-riding linear bearings and a
profile slide with a ``SliderJoint``.

``LinearBearing`` is 80/20's "3 slot mount - double flange short standard
linear bearing" (catalog PDF https://downloads.8020.net/downloads/misc/download/id/374
p. 6-10 / 6-11 = PDF p. 563-564): an aluminium carriage plate with two
flanges that wrap a one-cell profile; UHMW pads screwed to the flanges ride
in the profile's two side slots. Letter dimensions (A ... X) as printed:

- ``A`` overall height, ``B`` plate thickness, ``C`` flange height under
  the plate (A = B + C), ``D`` gap between plate and profile top;
- ``E`` outer span across the flanges, ``G`` inner span, ``F`` flange
  thickness (E = G + 2 F);
- ``L`` plate width across, ``M`` length along the profile;
- ``V`` mounting hole diameter, on a ``W`` (across) x ``X`` (along)
  pattern; ``J`` pad height.

Estimated: the pad's tongue into the slot (slot opening - 0.4 mm wide, lip
deep) — the catalog draws it but does not dimension it; ``H`` / ``K`` /
``N`` ... ``Z`` other than V / W / X are not drawn.

Local frame: origin on the profile's top face centre, +X along travel, +Z
out of the top face. Anchor ``ride`` = that point with its z axis along
the travel (+X): a ``SliderJoint`` (which translates along z) from the
rail's ``rail`` anchor moves the bearing along the profile; anchor
``mount`` on the plate's top face (``PlaneFace``) for the load.
"""

from __future__ import annotations

from typing import ClassVar

from cadbuildr.foundation import (
    Assembly,
    BoolParameter,
    FloatParameter,
    SliderJoint,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.gen.models.joint_limits import JointLimits
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.frames._library import assembly, part  # ids frames.tslot:<Class>

from .catalog import INCH, ConnectorSpec, get_catalog
from .connectors import Connector
from .profile import PROFILES, TSlotExtrusion, as_profile

PDF = "https://downloads.8020.net/downloads/misc/download/id/374 p. 563-564 (catalog 6-10 / 6-11)"
BEARING_COLOR = "#c9ced4"
PAD_COLOR = "#f2f2ec"

# part number: (series, unit, A, B, C, D, E, F, G, J, L, M, V, W, X, weight kg)
_BEARINGS = {
    "6425": (
        "10",
        "in",
        1.218,
        0.312,
        0.906,
        0.094,
        1.624,
        0.156,
        1.312,
        0.656,
        2.936,
        1.875,
        0.257,
        2.250,
        1.000,
        0.207 * 0.45359237,
    ),
    "6525": (
        "15",
        "in",
        1.875,
        0.375,
        1.500,
        0.125,
        2.505,
        0.250,
        2.005,
        0.748,
        4.000,
        2.812,
        0.328,
        3.250,
        1.500,
        0.655 * 0.45359237,
    ),
    "40-6825": (
        "40",
        "mm",
        50.0,
        9.0,
        41.0,
        2.58,
        65.12,
        6.15,
        52.82,
        19.0,
        103.12,
        75.0,
        8.33,
        84.12,
        40.0,
        0.3137,
    ),
}
_KEYS = ("A", "B", "C", "D", "E", "F", "G", "J", "L", "M", "V", "W", "X")
_DESC = {
    "6425": "10 series 3-slot double flange short standard linear bearing",
    "6525": "15 series 3-slot double flange short standard linear bearing",
    "40-6825": "40 series 3-slot double flange short linear bearing, brake holes",
}
_TONGUE = (
    "Estimated: pad tongue into the side slot (opening - 0.4 mm wide, lip "
    "deep); drawn but not dimensioned in the catalog"
)


class BearingFitError(ValueError):
    """The bearing does not fit the profile (series or width)."""


def bearing_spec(part_number: str) -> ConnectorSpec:
    if part_number not in _BEARINGS:
        raise ValueError(
            f"unknown linear bearing {part_number!r}; known: {', '.join(_BEARINGS)}"
        )
    row = _BEARINGS[part_number]
    series, unit, *vals = row
    weight = vals.pop()
    k = INCH if unit == "in" else 1.0
    dims = {key: v * k for key, v in zip(_KEYS, vals)}
    return ConnectorSpec(
        part_number=part_number,
        kind="linear_bearing",
        series=series,
        description=f"80/20 {part_number} {_DESC[part_number]}",
        dims=dims,
        source=PDF,
        weight=weight,
        approximated={"tongue": _TONGUE},
    )


BEARINGS = list(_BEARINGS)


@part(
    category="Motion/Linear bearings",
    name="Linear bearing (3-slot, double flange)",
    standard="80/20 6425 / 6525 / 40-6825",
    description="Slot-riding linear bearing: carriage plate with two flanges "
    "and UHMW pads in the profile's side slots; anchor 'ride' slides along a "
    "profile's top slot.",
)
class LinearBearing(Connector):
    """80/20 3-slot double flange short standard linear bearing.

    Args:
        part_number: "6425" (10 series), "6525" (15 series), "40-6825" (40 series).
    """

    kind: ClassVar[str] = "linear_bearing"

    def __init__(self, part_number: OneOf[BEARINGS] = "6425"):
        spec = bearing_spec(str(part_number))
        super().__init__(spec)
        d = self.d
        s = get_catalog("8020").slot_series(spec.series)
        self.series = s
        A, B, C, D, E, F, G, J = (d[k] for k in "ABCDEFGJ")
        L, M, V, W, X = (d[k] for k in "LMVWX")
        P = s.pitch
        # carriage plate: L across (Y) x M along (X) x B, above the gap D
        self.box(-M / 2, M / 2, -L / 2, L / 2, D, D + B)
        for x in (-X / 2, X / 2):
            for y in (-W / 2, W / 2):
                self.cylinder((x, y, D), (0, 0, 1), V / 2, -1.0, B + 1.0, cut=True)
        # flanges: F thick, from the plate down C, inner faces G apart
        for side in (-1, 1):
            y0, y1 = sorted((side * G / 2, side * E / 2))
            self.box(-M / 2, M / 2, y0, y1, D - C, D)
        # UHMW pads between flange and profile, J high, centred on the
        # side slots (half a pitch below the top face), with a tongue
        pad = (G - P) / 2
        tongue_w, tongue_d = s.opening - 0.4, s.lip
        self.pads = []
        for side in (-1, 1):
            y0, y1 = sorted((side * P / 2, side * G / 2))
            self.box(-M / 2, M / 2, y0, y1, -P / 2 - J / 2, -P / 2 + J / 2)
            t0, t1 = sorted((side * P / 2, side * (P / 2 - tongue_d)))
            self.box(
                -M / 2, M / 2, t0, t1, -P / 2 - tongue_w / 2, -P / 2 + tongue_w / 2
            )
        self.pad_thickness = pad
        self.height = A
        self.length = M
        self.add_anchor(
            make_anchor("ride", (0.0, 0.0, 0.0), z_axis=(1, 0, 0), x_axis=(0, 0, 1))
        )
        self.add_anchor(make_anchor("mount", (0.0, 0.0, D + B)))
        self.add_interface(PlaneFace(name="bearing_plate"), "mount")
        self.paint(BEARING_COLOR)

    def check_fit(self, profile) -> None:
        """Raise ``BearingFitError`` unless ``profile`` (part number or
        ``TSlotProfile``) is one cell wide in the bearing's series."""
        prof = as_profile(profile)
        if prof.series.series != self.spec.series:
            raise BearingFitError(
                f"{self.part_number} is a {self.spec.series}-series bearing; "
                f"{prof.part_number} is {prof.series.series} series"
            )
        if abs(prof.spec.width - self.series.pitch) > 1e-6:
            raise BearingFitError(
                f"{self.part_number} wraps a {self.series.pitch:g} mm wide face; "
                f"{prof.part_number} is {prof.spec.width:g} mm wide"
            )

    def __checks__(self):
        if self.pad_thickness <= 0:
            return [
                {
                    "severity": "error",
                    "code": "tslot.bearing",
                    "message": f"{self.part_number}: flanges closer than the profile",
                }
            ]
        return []


_SERIES_BEARING = {"10": "6425", "15": "6525", "40": "40-6825"}


@assembly(
    category="Motion/Slides",
    name="Profile slide",
    description="A profile rail with a linear bearing on a SliderJoint "
    "(travel limited to the rail); 80/20 10 / 15 / 40 series.",
    configurations={
        "1010 slide 600": {"profile": "1010", "length": 600, "position": 200},
        "1530 slide 1000": {"profile": "1530", "length": 1000, "position": 400},
        "40-4080 slide 800": {"profile": "40-4080", "length": 800, "position": 300},
    },
)
class LinearSlide(Assembly):
    """A cut length of profile (along +X) with a linear bearing on its top
    face, moved by a ``SliderJoint`` (``position`` = bearing centre from
    ``end_a``; limits keep the bearing on the rail).

    Args:
        profile: one-cell-wide profile of the 10, 15 or 40 series ("1010",
            "1020", "1515", "1530", "40-4040", "40-4080"...).
        length: rail length, mm.
        position: bearing centre along the rail, mm from end_a.
    """

    def __init__(
        self,
        profile: OneOf[PROFILES] = "1010",
        length: Num(min=100, max=6000, step=1) = 600.0,
        position: Num(min=0, max=6000, step=1) = 200.0,
    ):
        super().__init__()
        prof = as_profile(profile)
        series = prof.series.series
        if series not in _SERIES_BEARING:
            raise BearingFitError(
                f"no linear bearing for the {series} series (have "
                f"{', '.join(_SERIES_BEARING)})"
            )
        self.name = StringParameter(value=f"slide_{prof.part_number}_{length:g}")
        rail = TSlotExtrusion(prof.part_number, length)
        bearing = LinearBearing(_SERIES_BEARING[series])
        bearing.check_fit(prof)
        half = bearing.length / 2
        if not half <= position <= length - half:
            raise BearingFitError(
                f"position {position:g} mm puts the {bearing.length:.0f} mm bearing "
                f"off the {length:g} mm rail (allowed {half:.1f} .. {length - half:.1f})"
            )
        # the rail's travel axis: on the top face centre line at end_a,
        # z along the rail (a SliderJoint translates along z)
        rail.add_anchor(
            make_anchor(
                "rail",
                (0.0, 0.0, prof.spec.height / 2),
                z_axis=(1, 0, 0),
                x_axis=(0, 0, 1),
            )
        )
        self.ground(rail)
        self.add_joint(
            SliderJoint(
                parent_anchor=rail.anchor("rail"),
                child_anchor=bearing.anchor("ride"),
                offset=FloatParameter(value=float(position)),
                flip=BoolParameter(value=False),
                limits=JointLimits(
                    min=FloatParameter(value=half),
                    max=FloatParameter(value=float(length) - half),
                ),
            )
        )
        self.rail, self.bearing = rail, bearing
        self.travel = float(length) - bearing.length

    def bom(self) -> list[tuple[str, str, int]]:
        return [
            (self.rail.part_number, f"profile cut to {self.rail.length:.1f} mm", 1),
            (self.bearing.part_number, self.bearing.description, 1),
        ]
