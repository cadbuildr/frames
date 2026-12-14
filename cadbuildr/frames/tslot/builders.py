"""Parametric frames: a ready T-slot frame from overall dimensions.

All dimensions are OUTER sizes in mm (what you measure on the finished
frame, feet excluded): ``TSlotBox(600, 400, 300)`` is 600 wide (X), 400 deep
(Y), 300 tall (Z), standing on z = 0, centred on X / Y. Posts / legs run the
full height; the horizontal rails are cut to fit between them.

``TSlotBox``, ``TSlotTable`` and ``TSlotRectangle`` are library assemblies
(``@assembly``: in the manifest, edited through widgets);
``box()`` / ``table()`` / ``rectangle_frame()`` are the one-liner spellings.
"""

from __future__ import annotations

from typing import Optional

from cadbuildr.foundation.library import Num, OneOf
from cadbuildr.frames._library import assembly  # ids frames.tslot:<Class>
from cadbuildr.frames import Line3D, box_edges, rectangle

from .frame import TSlotFrame
from .joints import JOINT_TYPES, JointType
from .profile import PROFILES, TSlotProfile, as_profile

FEET_KINDS = (None, "leveling", "caster")


def _insets(prof: TSlotProfile) -> tuple[float, float, float]:
    """Half-extents of a post along X / Y and of a rail along Z: posts are
    parallel to ``up`` so frames turns their profile v towards +X; rails
    keep v up."""
    w, h = prof.section.width, prof.section.height
    return h / 2, w / 2, h / 2


def _check_dims(prof: TSlotProfile, **dims: float) -> None:
    w, h = prof.section.width, prof.section.height
    for name, value in dims.items():
        if not value > 2 * max(w, h):
            raise ValueError(
                f"{name}={value:g} mm is too small for {prof.part_number} "
                f"({w:g} x {h:g} mm): it must exceed {2 * max(w, h):g} mm"
            )


def _legacy(options: dict) -> tuple[object, object]:
    """``profile=`` / ``catalog=`` keywords of the 0.1 one-liners."""
    unknown = set(options) - {"profile", "catalog"}
    if unknown:
        raise TypeError(f"unexpected keyword argument(s) {sorted(unknown)}")
    return options.get("profile"), options.get("catalog") or "8020"


def _check_feet(feet) -> None:
    if feet not in FEET_KINDS:
        raise ValueError(f"feet must be one of {FEET_KINDS}, got {feet!r}")


@assembly(
    category="Frames/Boxes",
    name="T-slot box frame",
    description="A 12-member box: 4 posts the full height, 4 bottom and 4 top "
    "rails between them, catalog joints, end caps, optional feet / casters.",
    featured=True,
    configurations={
        "1010 anchor box 600 x 400 x 300": {
            "width": 600,
            "depth": 400,
            "height": 300,
            "series": "1010",
            "joints": "anchor",
        },
        "1515 cart on casters": {
            "width": 900,
            "depth": 600,
            "height": 600,
            "series": "1515",
            "joints": "anchor",
            "feet": "caster",
        },
        "2020 printer cube 400": {
            "width": 400,
            "depth": 400,
            "height": 400,
            "series": "B20-2020",
            "joints": "corner_bracket",
        },
    },
)
class TSlotBox(TSlotFrame):
    """A box frame (12 members).

    Args:
        width: outer size along X, mm.
        depth: outer size along Y, mm.
        height: outer size along Z, mm (feet not included).
        series: profile part number ("1010", "1515", "40-4040", "B20-2020"...).
        joints: joint hardware: "anchor" (hidden anchor fasteners),
            "corner_bracket", "gusset" or None (bare cut members).
        end_caps: catalog end caps on the exposed profile ends.
        feet: None, "leveling" (leveling feet) or "caster" (swivel casters)
            under the posts.
    """

    def __init__(
        self,
        width: Num(min=50, max=5000) = 600.0,
        depth: Num(min=50, max=5000) = 400.0,
        height: Num(min=50, max=5000) = 300.0,
        series: OneOf[PROFILES] = "1010",
        joints: OneOf[JOINT_TYPES] = "anchor",
        end_caps: bool = True,
        feet: OneOf[FEET_KINDS] = None,
        **options,
    ):
        profile, catalog = _legacy(options)
        _check_feet(feet)
        prof = as_profile(profile or series, catalog)
        _check_dims(prof, width=width, depth=depth, height=height)
        ix, iy, iz = _insets(prof)
        skeleton = box_edges(
            width - 2 * ix, depth - 2 * iy, height - 2 * iz, center=(0.0, 0.0, iz)
        )
        super().__init__(
            skeleton,
            prof,
            joints=joints,
            end_caps=end_caps,
            _skip_caps_at=("bottom",) if feet else (),
        )
        self.size = (float(width), float(depth), float(height))
        if feet:
            self.add_feet(feet)


@assembly(
    category="Frames/Tables",
    name="T-slot table frame",
    description="4 legs and a top rectangle of rails (optional shelf rails and "
    "table top panel), corner brackets, capped feet or leveling feet / casters.",
    featured=True,
    configurations={
        "1010 table 800 x 500 x 750": {
            "width": 800,
            "depth": 500,
            "height": 750,
            "series": "1010",
        },
        "1515 workbench with shelf": {
            "width": 1500,
            "depth": 750,
            "height": 900,
            "series": "1515",
            "joints": "anchor",
            "shelf_height": 200,
            "top_thickness": 19,
            "feet": "leveling",
        },
    },
)
class TSlotTable(TSlotFrame):
    """A table frame: 4 legs the full ``height`` and a top rectangle of rails
    between them (top flush with the legs).

    Args:
        width: outer size along X, mm.
        depth: outer size along Y, mm.
        height: outer size along Z, mm (feet not included).
        series: profile part number ("1010", "1515", "B20-2020"...).
        joints: "corner_bracket", "anchor", "gusset" or None.
        shelf_height: a second rail rectangle with its top at this height
            (T-joints onto the legs); None for no shelf.
        top_thickness: a table-top panel of this thickness on top (the leg
            tops are then left uncapped); None for no top.
        end_caps: catalog end caps on the exposed profile ends.
        feet: None (capped leg ends), "leveling" or "caster".
    """

    def __init__(
        self,
        width: Num(min=50, max=5000) = 800.0,
        depth: Num(min=50, max=5000) = 500.0,
        height: Num(min=50, max=5000) = 750.0,
        series: OneOf[PROFILES] = "1010",
        joints: OneOf[JOINT_TYPES] = "corner_bracket",
        shelf_height: Optional[float] = None,
        top_thickness: Optional[float] = None,
        end_caps: bool = True,
        feet: OneOf[FEET_KINDS] = None,
        **options,
    ):
        profile, catalog = _legacy(options)
        _check_feet(feet)
        prof = as_profile(profile or series, catalog)
        _check_dims(prof, width=width, depth=depth, height=height)
        ix, iy, iz = _insets(prof)
        w, d = width - 2 * ix, depth - 2 * iy
        top_z = height - iz
        top = rectangle(w, d, (0.0, 0.0, top_z))
        legs = [Line3D(seg.start, (seg.start[0], seg.start[1], 0.0)) for seg in top]
        skeleton = top + legs
        if shelf_height is not None:
            if not 2 * iz < shelf_height < height - 4 * iz:
                raise ValueError(
                    f"shelf_height={shelf_height:g} mm must be between {2 * iz:g} "
                    f"and {height - 4 * iz:g} mm"
                )
            skeleton += rectangle(w, d, (0.0, 0.0, shelf_height - iz))
        skip = (("top",) if top_thickness else ()) + (("bottom",) if feet else ())
        super().__init__(
            skeleton, prof, joints=joints, end_caps=end_caps, _skip_caps_at=skip
        )
        self.size = (float(width), float(depth), float(height))
        if top_thickness:
            self.add_panel("top", top_thickness)
        if feet:
            self.add_feet(feet)


@assembly(
    category="Frames/Rectangles",
    name="T-slot rectangle frame",
    description="A flat rectangle of rails (a base, a panel frame, a door) with "
    "optional evenly spaced cross members; lies in XY on z = 0.",
    configurations={
        "1010 door 500 x 700": {
            "width": 500,
            "depth": 700,
            "series": "1010",
            "joints": "corner_bracket",
        },
        "2020 base 600 x 400, 1 cross member": {
            "width": 600,
            "depth": 400,
            "series": "B20-2020",
            "cross_members": 1,
        },
    },
)
class TSlotRectangle(TSlotFrame):
    """Flat rectangular frame: two side rails along Y run through, the end
    rails and ``cross_members`` butt between them (evenly spaced along Y).

    Args:
        width: outer size along X, mm.
        depth: outer size along Y, mm.
        series: profile part number.
        joints: "corner_bracket", "anchor", "gusset" or None.
        cross_members: extra rails between the end rails, evenly spaced.
        end_caps: catalog end caps on the exposed profile ends.
    """

    def __init__(
        self,
        width: Num(min=50, max=5000) = 600.0,
        depth: Num(min=50, max=5000) = 400.0,
        series: OneOf[PROFILES] = "1010",
        joints: OneOf[JOINT_TYPES] = "corner_bracket",
        cross_members: Num(min=0, max=20, step=1, unit=None, integer=True) = 0,
        end_caps: bool = True,
    ):
        prof = as_profile(series)
        _check_dims(prof, width=width, depth=depth)
        # the profile lies flat: its width u along the frame plane, v up
        hu, hv = prof.section.width / 2, prof.section.height / 2
        x0, x1 = -width / 2 + hu, width / 2 - hu
        y0, y1 = -depth / 2 + hu, depth / 2 - hu
        z = hv
        n = int(cross_members)
        skeleton = [
            Line3D((x0, y0, z), (x0, y1, z)),
            Line3D((x1, y0, z), (x1, y1, z)),
        ]
        for i in range(n + 2):
            y = y0 + (y1 - y0) * i / (n + 1)
            skeleton.append(Line3D((x0, y, z), (x1, y, z)))
        super().__init__(skeleton, prof, joints=joints, end_caps=end_caps)
        self.size = (float(width), float(depth), float(prof.section.height))


def box(
    width: float,
    depth: float,
    height: float,
    series: str = "1010",
    joints: Optional[JointType] = "anchor",
    end_caps: bool = True,
    feet: Optional[str] = None,
    **options,
) -> TSlotBox:
    """A box frame (12 members): 4 posts the full ``height``, 4 bottom and 4
    top rails between them. ``series``: the profile part number
    (``"1010"``, ``"1515"``, ``"40-4040"``, ``"B20-2020"``…; ``profile=``
    is the same). See :class:`TSlotBox`."""
    return TSlotBox(width, depth, height, series, joints, end_caps, feet, **options)


def table(
    width: float,
    depth: float,
    height: float,
    series: str = "1010",
    joints: Optional[JointType] = "corner_bracket",
    shelf_height: Optional[float] = None,
    top_thickness: Optional[float] = None,
    end_caps: bool = True,
    feet: Optional[str] = None,
    **options,
) -> TSlotTable:
    """A table frame: 4 legs the full ``height`` and a top rectangle of rails
    between them (top flush with the legs). ``shelf_height``: a second rail
    rectangle with its top at that height (T-joints onto the legs).
    ``top_thickness``: a table-top panel of that thickness on top (the leg
    tops are then left uncapped). Leg feet get end caps, or ``feet=``
    leveling feet / casters. See :class:`TSlotTable`."""
    return TSlotTable(
        width,
        depth,
        height,
        series,
        joints,
        shelf_height,
        top_thickness,
        end_caps,
        feet,
        **options,
    )


def rectangle_frame(
    width: float,
    depth: float,
    series: str = "1010",
    joints: Optional[JointType] = "corner_bracket",
    cross_members: int = 0,
    end_caps: bool = True,
) -> TSlotRectangle:
    """A flat rectangular frame in XY (see :class:`TSlotRectangle`)."""
    return TSlotRectangle(width, depth, series, joints, cross_members, end_caps)
