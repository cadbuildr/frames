"""item Industrietechnik MB Building Kit System (``catalog="item"``):
Line 5 (20 mm / 5 mm groove), Line 6 (30 mm / 6.2 mm), Line 8 (40 mm /
8 mm), standard and light ("L") profiles.

Every number is read from item's product data sheets,
``https://cdn.item24.com/product-assets/DOK_PROD_<id>_%23SEN_%23AIN_%23V1.pdf``
(``<id>`` = the last five digits of the article number, e.g. 2633 for
0.0.026.33): "Properties" (weight, area, Ix, Iy) and the dimensioned
drawing (groove width, groove depth, lip, core bore). The profile sections
are traced from those drawings (``catalogs/item_sections.py``) and checked
in the tests: the traced groove depth equals the printed one (12.25 / 9.75 /
6.35 mm) and A / Ix / Iy are within a few % of the sheet. No item CAD,
drawing or image ships here.

Part numbers are item's article numbers (``0.0.026.33``). Profile ``Ix``
here is about the profile's width (u) axis standing as width x height (the
sheets give 80x40 lying flat).

Cross-vendor: Line 8's 8 mm groove is ``TSlot(slot=8)`` like Bosch's N8
and 80/20's 30 / 40 series; Line 6 (6.2 mm) and Line 5 (5 mm) match no
other catalog here.
"""

from __future__ import annotations

from ..catalog import Catalog, ConnectorSpec, ProfileSpec, register_catalog
from ._measured import measured_series

SHEET = "https://cdn.item24.com/product-assets/DOK_PROD_{id}_%23SEN_%23AIN_%23V1.pdf"
ISO_7380 = "ISO 7380-1 (button head: dk / k for M5 = 9.5 / 2.75, M6 = 10.5 / 3.3, M8 = 14 / 4.4)"


def _sheet(article: str) -> str:
    a = article.split(".")
    return SHEET.format(id=str(int(a[2] + a[3])))


_BOSS = (
    "Estimated: height of the nut's domed top that rides in the groove neck "
    "(the sheet gives only the overall height)"
)
_CAP_T = "drawing dimension read as the cap's thickness"
_BRACKET = (
    "Estimated: die-cast wall thickness and clearance hole (the sheet gives "
    "the outer size and the hole positions only)"
)
_EF = (
    "Estimated: access bore diameter (head + 1 mm) and screw head per ISO "
    "7380 ('similar to ISO 7380' on the sheet)"
)

# series: (pitch, one-cell traced profile, core thread, published groove dims)
_SERIES = {
    "L5": (
        20.0,
        "0.0.370.03",
        "M5",
        {"opening": 5.0, "lip": 1.8, "depth": 6.35, "bore": 4.3},
    ),
    "L6": (
        30.0,
        "0.0.419.01",
        "M6",
        {"opening": 6.2, "lip": 3.0, "depth": 9.75, "bore": 5.0},
    ),
    "L8": (
        40.0,
        "0.0.026.03",
        "M8",
        {"opening": 8.0, "lip": 4.5, "depth": 12.25, "bore": 6.8},
    ),
}

# article: (series, name, width, height, A cm², Ix cm⁴ (about u), Iy cm⁴, kg/m)
_PROFILES = {
    "0.0.370.03": ("L5", "Profile 5 20x20", 20, 20, 1.80, 0.72, 0.72, 0.48),
    "0.0.370.04": ("L5", "Profile 5 40x20", 20, 40, 3.32, 5.14, 1.41, 0.89),
    "0.0.419.01": ("L6", "Profile 6 30x30", 30, 30, 4.67, 4.15, 4.15, 1.26),
    "0.0.419.06": ("L6", "Profile 6 30x30 light", 30, 30, 3.43, 2.90, 2.90, 0.93),
    "0.0.419.02": ("L6", "Profile 6 60x30", 30, 60, 8.47, 29.30, 7.92, 2.29),
    "0.0.026.03": ("L8", "Profile 8 40x40", 40, 40, 9.16, 13.96, 13.96, 2.47),
    "0.0.026.33": ("L8", "Profile 8 40x40 light", 40, 40, 6.46, 9.00, 9.00, 1.74),
    "0.0.026.04": ("L8", "Profile 8 80x40", 40, 80, 16.76, 101.19, 26.87, 4.53),
    "0.0.026.34": ("L8", "Profile 8 80x40 light", 40, 80, 11.38, 69.54, 16.60, 3.04),
}

# article, kind, series, description, thread, dims (mm), weight kg, approximated
_CONNECTORS = [
    (
        "0.0.370.01",
        "tnut",
        "L5",
        "T-Slot Nut 5 St M5, bright zinc-plated",
        "M5",
        {"length": 11.5, "width": 8.0, "thickness": 4.5, "boss": 0.5},
        0.002,
        {"boss": _BOSS},
    ),
    (
        "0.0.419.40",
        "tnut",
        "L6",
        "T-Slot Nut 6 St M6, bright zinc-plated",
        "M6",
        {"length": 17.0, "width": 10.6, "thickness": 7.0, "boss": 1.0},
        0.004,
        {"boss": _BOSS},
    ),
    (
        "0.0.026.18",
        "tnut",
        "L8",
        "T-Slot Nut 8 St M8, bright zinc-plated",
        "M8",
        {"length": 23.0, "width": 13.8, "thickness": 7.3, "boss": 1.0},
        0.010,
        {"boss": _BOSS},
    ),
    (
        "ISO7380-M6x14",
        "screw",
        "L6",
        "Button-head screw ISO 7380 M6 x 14 (Angle Bracket Set 6 30x30)",
        "M6",
        {"head_diameter": 10.5, "head_height": 3.3, "length": 14.0, "diameter": 6.0},
        0.005,
        {"part_number": "part of set 0.0.419.67; our designation"},
    ),
    (
        "ISO7380-M8x18",
        "screw",
        "L8",
        "Button-head screw ISO 7380 M8 x 18 (Angle Bracket Set 8 40x40)",
        "M8",
        {"head_diameter": 14.0, "head_height": 4.4, "length": 18.0, "diameter": 8.0},
        0.010,
        {"part_number": "part of set 0.0.411.15; our designation"},
    ),
    (
        "0.0.419.67",
        "gusset_bracket",
        "L6",
        "Angle Bracket Set 6 30x30 (die-cast zinc, 2 screws, washers, T-nuts)",
        "M6",
        {"leg": 30.0, "width": 30.0, "thickness": 4.0, "hole": 6.6, "holes": (15.0,)},
        0.066,
        {"thickness": _BRACKET, "hole": _BRACKET},
    ),
    (
        "0.0.411.15",
        "gusset_bracket",
        "L8",
        "Angle Bracket Set 8 40x40 (die-cast zinc, 2 screws, washers, T-nuts)",
        "M8",
        {"leg": 40.0, "width": 40.0, "thickness": 5.0, "hole": 9.0, "holes": (20.0,)},
        0.162,
        {"thickness": _BRACKET, "hole": _BRACKET},
    ),
    (
        "0.0.370.08",
        "end_fastener",
        "L5",
        "Standard-Fastening Set 5 (connecting plate + M5 x 12 button-head screw)",
        "M5",
        {
            "head_diameter": 9.5,
            "head_height": 2.75,
            "length": 12.0,
            "diameter": 5.0,
            "access_hole": 10.5,
            "clearance": 5.5,
        },
        0.004,
        {"access_hole": _EF, "head_diameter": _EF},
    ),
    (
        "0.0.419.14",
        "end_fastener",
        "L6",
        "Standard-Fastening Set 6 (connecting plate + M6 x 14 button-head screw)",
        "M6",
        {
            "head_diameter": 10.5,
            "head_height": 3.3,
            "length": 14.0,
            "diameter": 6.0,
            "access_hole": 11.5,
            "clearance": 6.6,
        },
        0.009,
        {"access_hole": _EF, "head_diameter": _EF},
    ),
    (
        "0.0.026.07",
        "end_fastener",
        "L8",
        "Standard-Fastening Set 8 (connecting plate + M8 x 20 button-head screw)",
        "M8",
        {
            "head_diameter": 14.0,
            "head_height": 4.4,
            "length": 20.0,
            "diameter": 8.0,
            "access_hole": 15.0,
            "clearance": 9.0,
        },
        0.021,
        {"access_hole": _EF, "head_diameter": _EF},
    ),
]

# caps (black, PA-GF): profile -> (article, thickness)
_CAPS = {
    "0.0.419.01": ("0.0.419.22", 3.0),
    "0.0.419.06": ("0.0.419.22", 3.0),
    "0.0.026.03": ("0.0.026.01", 4.0),
    "0.0.026.33": ("0.0.026.01", 4.0),
    "0.0.026.04": ("0.0.026.02", 4.0),
    "0.0.026.34": ("0.0.026.02", 4.0),
}
_CAP_WEIGHT = {"0.0.419.22": 0.0026, "0.0.026.01": 0.0048, "0.0.026.02": None}


def _build() -> Catalog:
    series = {
        name: measured_series(
            name,
            pitch,
            key,
            thread,
            _sheet(key) + " (groove width, depth, lip, core bore)",
            published,
            corner_radius=1.0,
            approximated={"corner_radius": "not printed (parametric fallback only)"},
        )
        for name, (pitch, key, thread, published) in _SERIES.items()
    }
    profiles = {}
    for pn, (sname, name, w, h, a, ix, iy, m) in _PROFILES.items():
        profiles[pn] = ProfileSpec(
            part_number=pn,
            series=sname,
            width=float(w),
            height=float(h),
            area=a * 100.0,
            weight=m,
            ix=ix * 1e4,
            iy=iy * 1e4,
            description=f"item {name}, natural",
            source=_sheet(pn),
            approximated={},
            drawing=pn,
        )
    connectors = {}
    defaults: dict[tuple[str, str], str] = {}
    for pn, kind, sname, desc, thread, dims, weight, approx in _CONNECTORS:
        src = _sheet(pn) if pn.startswith("0.0.") else ISO_7380
        connectors[pn] = ConnectorSpec(
            part_number=pn,
            kind=kind,
            series=sname,
            description=desc,
            dims=dict(dims),
            source=src,
            thread=thread,
            weight=weight,
            approximated=dict(approx),
        )
        defaults[(kind, sname)] = pn
        if kind == "gusset_bracket":
            defaults[("corner_bracket", sname)] = pn
    for prof, (cap, t) in _CAPS.items():
        p = profiles[prof]
        size = (
            f"{p.height:g}x{p.width:g}"
            if p.height > p.width
            else f"{p.width:g}x{p.height:g}"
        )
        connectors.setdefault(
            cap,
            ConnectorSpec(
                part_number=cap,
                kind="end_cap",
                series=prof,
                description=f"item Cap {sname_of(p)} {size}, black",
                dims={"width": p.width, "height": p.height, "thickness": t},
                source=_sheet(cap),
                weight=_CAP_WEIGHT[cap],
                approximated={"thickness": _CAP_T},
            ),
        )
        defaults[("end_cap", prof)] = cap
    return Catalog(
        name="item",
        vendor="item Industrietechnik",
        series=series,
        profiles=profiles,
        connectors=connectors,
        defaults=defaults,
    )


def sname_of(p: ProfileSpec) -> str:
    return p.series[1:]


CATALOG = register_catalog(_build())
