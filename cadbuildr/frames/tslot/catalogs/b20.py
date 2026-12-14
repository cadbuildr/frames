"""Generic 20 mm system with a 6 mm slot (``catalog="b20"``): the "2020 /
2040 / V-slot style" extrusions of 3D-printer and CNC frames, sold by many
vendors under different part numbers.

This catalog is GENERIC, not a vendor's: part numbers are ours (``B20-``
prefix, unique across catalogs), and every value that was not read from a
vendor page is listed in the row's ``approximated`` dict with the reason.
B20-2020 / 2040 / 4040 are drawn as 80/20's 20-series profiles (the same
B-type 20 mm / 6 mm slot system): their published area and Ix / Iy, and
their section measured from 80/20's line drawings. B20-2060 / 2080 / 4080
are estimates (parametric section, extrapolated area; BOM weights from
area x aluminium density). Verify against your vendor's datasheet before
ordering by weight.

The 6 mm slot opening is the same interface as ``cadbuildr.stdlib``'s
``AluExtrusion`` / ``TSlotNut`` (``TSlot(slot=6)``), so stdlib T-nuts
``connect`` to these members' slots.
"""

from __future__ import annotations

from dataclasses import replace

from ..catalog import (
    Catalog,
    ConnectorSpec,
    ProfileSpec,
    SlotSeries,
    mark_estimated_sections,
    register_catalog,
)

FRAMINGTECH_2020 = (
    "https://www.framingtech.com/products/metric-profiles/20mm-with-6mm-t-slot/20-x-20"
)
ISO_7380 = "https://www.iso.org/standard/37669.html"

ALUMINIUM_DENSITY_G_CM3 = 2.7

_SLOT = (
    "Estimated: nominal 6 mm opening (the stdlib TSlotNut interface), typical "
    "lip / bottom; depth and undercut are measured on 80/20's 20-2020 drawing"
)
_SCALED = (
    "Estimated: extrapolated per added 20 mm cell row from 80/20's published "
    "20-2020 / 20-2040 / 20-4040 areas (+1.159 cm2 per cell); no vendor drawing "
    "yet, parametric section; weight = area x 2.7 g/cm3"
)
_DERIVED_WEIGHT = "area x 2.7 g/cm3 (aluminium 6063)"
_GENERIC = (
    "generic hardware of the 20 mm / 6 mm slot system; dimensions are "
    "typical values, not a vendor's drawing"
)

SERIES = SlotSeries(
    series="B20",
    unit_system="metric",
    pitch=20.0,
    opening=6.0,
    lip=1.8,
    undercut=11.0,
    bottom=7.0,
    depth=0.0,  # solved on load
    bore=4.2,
    thread="M5",
    corner_radius=1.5,
    source=FRAMINGTECH_2020,
    approximated={k: _SLOT for k in ("opening", "lip", "bottom")}
    | {"bore": "M5 tap drill", "corner_radius": "typical"},
)

# part number: (width, height, area cm², Ix cm⁴ | None, Iy cm⁴ | None, approximated)
# B20-2020 / 2040 / 4040 are drawn as 80/20's 20-series profiles (a B-type
# 20 mm / 6 mm slot system): their published area and Ix / Iy, their line
# drawing measured (catalogs/c8020_sections.py). 2060 / 2080 / 4080 have no
# such source yet: parametric section, scaled estimates.
_FROM_8020 = "80/20 {pn}: published area / Ix / Iy, catalog page {page}"
_PROFILES = {
    # pn: (w, h, area cm², Ix cm⁴, Iy cm⁴, drawing, approximated)
    "B20-2020": (20, 20, 1.591, 0.6826, 0.6826, "20-2020", {"weight": _DERIVED_WEIGHT}),
    "B20-2040": (20, 40, 2.750, 4.5357, 1.2133, "20-2040", {"weight": _DERIVED_WEIGHT}),
    "B20-2060": (20, 60, 3.909, None, None, None, {"area": _SCALED, "weight": _SCALED}),
    "B20-2080": (20, 80, 5.068, None, None, None, {"area": _SCALED, "weight": _SCALED}),
    "B20-4040": (40, 40, 4.227, 7.8219, 7.8219, "20-4040", {"weight": _DERIVED_WEIGHT}),
    "B20-4080": (40, 80, 8.863, None, None, None, {"area": _SCALED, "weight": _SCALED}),
}

# part number, kind, series, description, thread, dims (mm), weight kg
_CONNECTORS = [
    (
        "B20-TNUT-M5",
        "tnut",
        "B20",
        "M5 slide-in T-nut for the 6 mm slot",
        "M5",
        {"length": 10.0, "width": 9.0, "thickness": 3.0},
        0.002,
    ),
    (
        "B20-SCREW-M5x8",
        "screw",
        "B20",
        "M5 x 8 button head socket screw (ISO 7380)",
        "M5",
        {"head_diameter": 9.5, "head_height": 2.75, "length": 8.0, "diameter": 5.0},
        0.002,
    ),
    (
        "B20-BRACKET-2020",
        "corner_bracket",
        "B20",
        "20 x 20 mm inside corner bracket, 1 hole per leg",
        "M5",
        {"leg": 20.0, "width": 20.0, "thickness": 3.0, "hole": 5.5, "holes": (11.5,)},
        0.010,
    ),
    (
        "B20-GUSSET-2020",
        "gusset_bracket",
        "B20",
        "20 x 20 mm cast gusseted corner bracket",
        "M5",
        {"leg": 20.0, "width": 20.0, "thickness": 3.0, "hole": 5.5, "holes": (11.5,)},
        0.015,
    ),
    (
        "B20-EF-M5",
        "end_fastener",
        "B20",
        "M5 x 30 socket head end fastener (tap the end, access hole across)",
        "M5",
        {
            "head_diameter": 8.5,
            "head_height": 5.0,
            "length": 30.0,
            "diameter": 5.0,
            "access_hole": 9.0,
            "clearance": 5.5,
        },
        0.006,
    ),
    (
        "B20-ENDCAP-2020",
        "end_cap",
        "B20-2020",
        "20 x 20 end cap, black",
        None,
        {"width": 20.0, "height": 20.0, "thickness": 2.0},
        0.001,
    ),
    (
        "B20-ENDCAP-2040",
        "end_cap",
        "B20-2040",
        "20 x 40 end cap, black",
        None,
        {"width": 20.0, "height": 40.0, "thickness": 2.0},
        0.002,
    ),
    (
        "B20-ENDCAP-4040",
        "end_cap",
        "B20-4040",
        "40 x 40 end cap, black",
        None,
        {"width": 40.0, "height": 40.0, "thickness": 2.0},
        0.003,
    ),
]

_DEFAULTS = {
    ("tnut", "B20"): "B20-TNUT-M5",
    ("screw", "B20"): "B20-SCREW-M5x8",
    ("corner_bracket", "B20"): "B20-BRACKET-2020",
    ("gusset_bracket", "B20"): "B20-GUSSET-2020",
    ("end_fastener", "B20"): "B20-EF-M5",
    ("end_cap", "B20-2020"): "B20-ENDCAP-2020",
    ("end_cap", "B20-2040"): "B20-ENDCAP-2040",
    ("end_cap", "B20-4040"): "B20-ENDCAP-4040",
}


def _build() -> Catalog:
    from .c8020 import _measured_slot
    from .c8020_sections import SECTIONS
    from .c8020_sections import SOURCE as SECTION_SOURCE

    profiles = {}
    for pn, (w, h, area, ix, iy, drawing, approx) in _PROFILES.items():
        src = (
            f"{SECTION_SOURCE} ("
            + _FROM_8020.format(pn=drawing, page=SECTIONS[drawing]["page"])
            + ")"
            if drawing
            else FRAMINGTECH_2020
        )
        profiles[pn] = ProfileSpec(
            part_number=pn,
            series="B20",
            width=float(w),
            height=float(h),
            area=area * 100.0,
            weight=area * ALUMINIUM_DENSITY_G_CM3 / 10.0,
            ix=ix * 1e4 if ix is not None else None,
            iy=iy * 1e4 if iy is not None else None,
            description=f"{w} x {h} mm extrusion, 20 mm system, 6 mm slot (generic)",
            source=src,
            approximated=dict(approx),
            drawing=drawing,
        )
    profiles = mark_estimated_sections(profiles, {"B20": SERIES.pitch})
    series = _measured_slot(replace(SERIES, depth=0.0), profiles)
    connectors = {}
    for pn, kind, sname, desc, thread, dims, weight in _CONNECTORS:
        src = ISO_7380 if kind == "screw" else FRAMINGTECH_2020
        connectors[pn] = ConnectorSpec(
            part_number=pn,
            kind=kind,
            series=sname,
            description=desc,
            dims=dict(dims),
            source=src,
            thread=thread,
            weight=weight,
            approximated={"dims": _GENERIC, "part_number": "generic, not a vendor's"},
        )
    return Catalog(
        name="b20",
        vendor="Generic 20 mm / 6 mm slot",
        series={"B20": series},
        profiles=profiles,
        connectors=connectors,
        defaults=dict(_DEFAULTS),
    )


CATALOG = register_catalog(_build())
