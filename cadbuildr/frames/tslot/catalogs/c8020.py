"""80/20 Inc. catalog (fractional 10 / 15 series, metric 20 / 25 / 30 / 40 / 45).

Every number below is a public catalog fact read from the page in its row's
``source`` (8020.net product pages, 80/20 catalog pages 2-16 / 2-34 hosted as
datasheets by RS, or distributor reprints of 80/20's "line drawing
dimensions" tables). No vendor CAD, drawing or image was used. Values that
80/20 does not publish are marked in ``approximated`` with the reason.

Tables are in the vendor's units (inches, in², lb/in, in⁴ for fractional;
mm, cm², cm⁴ for metric — 80/20 lists metric weights in lb/in too) and are
converted to mm / mm² / kg/m / mm⁴ on load.
"""

from __future__ import annotations

from .c8020_sections import SECTIONS
from .c8020_sections import SOURCE as SECTION_SOURCE
from ..catalog import (
    INCH,
    LB_PER_IN_TO_KG_PER_M,
    Catalog,
    ConnectorSpec,
    ProfileSpec,
    SlotSeries,
    mark_estimated_sections,
    register_catalog,
)

RS_CATALOG_2_16 = (
    "https://assets.rs-online.com/v1691207229/Datasheets/"
    "4f46794a2dd82157e98593622819e88e.pdf"
)
RS_CATALOG_2_34 = (
    "https://assets.rs-online.com/v1691204144/Datasheets/"
    "08e3ca9585712804c11fb7dcbd9c158f.pdf"
)
STEINER = "https://www.steinerelectric.com/Product/80-20-"
STEINER_CATALOG = (
    "https://www.steinerelectric.com/Catalog/80-20-T-Slotted-Framing-And-Components/"
)
STEINER_CAPS = (
    "https://steinerelectric.com/Catalog/80-20-T-Slotted-Framing-And-Components/"
    "Finishing-Your-Frame/Covers-And-Caps/End-Cap-with-Push-In-Fastener/"
)

_DRAWING_DIMS = (
    "drawing dimension listed unlabelled ('TYP') on the catalog page; read as "
    "this feature — it reproduces the catalog section area within 1-3 %"
)
_METRIC_SLOT = (
    "Estimated: 80/20 does not print metric slot dimensions; opening / lip / "
    "bottom are typical values for the series' fastener (depth and undercut "
    "are measured on the drawing, see 'measured')"
)

# ----------------------------------------------------------------- series
# series: (unit, pitch, opening, lip, undercut, bottom, depth, bore, thread,
#          corner radius, source, approximated)
_SERIES = {
    "10": (
        "in",
        1.0,
        0.256,
        0.087,
        0.584,
        0.356,
        0.323,
        0.205,
        "1/4-20",
        0.0625,
        f"https://8020.net/1010.html + {RS_CATALOG_2_16}",
        {
            "undercut": _DRAWING_DIMS,
            "bottom": _DRAWING_DIMS,
            "depth": _DRAWING_DIMS,
            "corner_radius": "not published; 1/16 in",
        },
    ),
    "15": (
        "in",
        1.5,
        0.320,
        0.160,
        0.810,
        0.531,
        0.484,
        0.262,
        "5/16-18",
        0.09,
        f"https://8020.net/1515.html + {RS_CATALOG_2_34}",
        {
            "undercut": _DRAWING_DIMS,
            "bottom": _DRAWING_DIMS,
            "depth": _DRAWING_DIMS,
            "corner_radius": "not published; 0.09 in",
        },
    ),
    "20": (
        "mm",
        20.0,
        6.0,
        1.8,
        11.0,
        6.6,
        None,
        4.2,
        "M5",
        1.0,
        "https://8020.net/20-2020.html",
        {k: _METRIC_SLOT for k in ("opening", "lip", "undercut", "bottom", "depth")}
        | {"bore": "not published; M5 tap drill", "corner_radius": "not published"},
    ),
    "25": (
        "mm",
        25.0,
        6.0,
        2.0,
        13.0,
        7.8,
        None,
        5.0,
        "M6",
        1.2,
        "https://8020.net/25-2525.html",
        {k: _METRIC_SLOT for k in ("opening", "lip", "undercut", "bottom", "depth")}
        | {"bore": "not published; M6 tap drill", "corner_radius": "not published"},
    ),
    "30": (
        "mm",
        30.0,
        8.0,
        2.2,
        16.5,
        9.9,
        None,
        5.0,
        "M6",
        1.5,
        "https://8020.net/30-3030.html",
        {k: _METRIC_SLOT for k in ("opening", "lip", "undercut", "bottom", "depth")}
        | {"bore": "not published; M6 tap drill", "corner_radius": "not published"},
    ),
    "40": (
        "mm",
        40.0,
        8.0,
        4.3,
        19.5,
        11.7,
        None,
        6.8,
        "M8",
        2.0,
        "https://8020.net/40-4040.html",
        {k: _METRIC_SLOT for k in ("opening", "lip", "undercut", "bottom", "depth")}
        | {
            "bore": "not on 8020.net; 6.8 mm per a distributor listing (M8 tap)",
            "corner_radius": "not published",
        },
    ),
    "45": (
        "mm",
        45.0,
        10.0,
        5.0,
        26.0,
        15.6,
        None,
        6.8,
        "M8",
        2.0,
        "https://8020.net/45-4545.html",
        {k: _METRIC_SLOT for k in ("opening", "lip", "undercut", "bottom", "depth")}
        | {"bore": "not published; M8 tap drill", "corner_radius": "not published"},
    ),
}

_HOLLOW_2X2 = {
    "section": "internal hollows of 2 x 2 profiles are not published; the "
    "modelled section is ~12 % above the catalog area (BOM weight uses the "
    "catalog value)"
}

# 80/20 full catalog PDF (Aug 2024), profile table on page {n}
_PDF = "https://downloads.8020.net/downloads/misc/download/id/374 p. {}"
# kg/m -> lb/in (this table's weight unit)
_KG_M = 1.0 / LB_PER_IN_TO_KG_PER_M

# ---------------------------------------------------------------- profiles
# part number: (series, width, height, area, weight lb/in, Ix, Iy, source,
#               approximated)   [in / in² / in⁴, or mm / cm² / cm⁴]
_PROFILES = {
    "1010": (
        "10",
        1.0,
        1.0,
        0.437,
        0.0424,
        0.0442,
        0.0442,
        "https://8020.net/1010.html",
        {},
    ),
    "1020": (
        "10",
        1.0,
        2.0,
        0.787,
        0.0768,
        0.3078,
        0.0833,
        "https://8020.net/1020.html",
        {"area": "as published (identical to 1515-UL's; possibly a site data error)"},
    ),
    "1030": (
        "10",
        1.0,
        3.0,
        1.140,
        0.1112,
        0.9711,
        0.1238,
        "https://8020.net/1030.html",
        {},
    ),
    "2020": (
        "10",
        2.0,
        2.0,
        1.228,
        0.1198,
        0.5509,
        0.5509,
        "https://8020.net/2020.html",
        _HOLLOW_2X2,
    ),
    "1515": (
        "15",
        1.5,
        1.5,
        1.152,
        0.1123,
        0.2542,
        0.2542,
        "https://8020.net/1515.html",
        {},
    ),
    "1530": (
        "15",
        1.5,
        3.0,
        2.077,
        0.2025,
        1.8042,
        0.4824,
        "https://8020.net/1530.html",
        {},
    ),
    "1545": (
        "15",
        1.5,
        4.5,
        3.002,
        0.2927,
        5.6929,
        0.7097,
        "https://8020.net/1545.html",
        {},
    ),
    "3030": (
        "15",
        3.0,
        3.0,
        3.212,
        0.3132,
        3.4133,
        3.4133,
        "https://8020.net/3030.html",
        _HOLLOW_2X2,
    ),
    "20-2020": (
        "20",
        20,
        20,
        1.591,
        0.0247,
        0.6826,
        0.6826,
        "https://8020.net/20-2020.html",
        {},
    ),
    "20-2040": (
        "20",
        20,
        40,
        2.750,
        0.0428,
        4.5357,
        1.2133,
        "https://8020.net/20-2040.html",
        {},
    ),
    "25-2525": (
        "25",
        25,
        25,
        2.746,
        0.0415,
        1.7726,
        1.7726,
        "https://8020.net/25-2525.html",
        {},
    ),
    "30-3030": (
        "30",
        30,
        30,
        3.144,
        0.0487,
        2.7221,
        2.7221,
        "https://8020.net/30-3030.html",
        {},
    ),
    "40-4040": (
        "40",
        40,
        40,
        8.742,
        0.1321,
        13.787,
        13.787,
        "https://8020.net/40-4040.html",
        {},
    ),
    "45-4545": (
        "45",
        45,
        45,
        7.587,
        0.1143,
        13.9604,
        13.9604,
        "https://8020.net/45-4545.html",
        {},
    ),
    # Nov-27 wave: light and multi-cell profiles, values from the profile
    # tables of the catalog PDF (pages below); metric weights are printed
    # in kg/m there (converted to lb/in for this table).
    "1515-Lite": ("15", 1.5, 1.5, 0.896, 0.0873, 0.1853, 0.1853, _PDF.format(64), {}),
    "1530-Lite": ("15", 1.5, 3, 1.722, 0.1679, 1.3847, 0.3935, _PDF.format(78), {}),
    "30-3060": (
        "30",
        30,
        60,
        5.928,
        1.6428 * _KG_M,
        19.6933,
        5.4332,
        _PDF.format(104),
        {},
    ),
    "30-6060": (
        "30",
        60,
        60,
        9.299,
        2.5787 * _KG_M,
        36.3307,
        36.3307,
        _PDF.format(105),
        {},
    ),
    "40-4040-Lite": (
        "40",
        40,
        40,
        6.608,
        1.7860 * _KG_M,
        9.3983,
        9.3983,
        _PDF.format(106),
        {},
    ),
    "40-4080": (
        "40",
        40,
        80,
        15.332,
        4.1464 * _KG_M,
        97.6617,
        25.2917,
        _PDF.format(117),
        {},
    ),
    "40-8080": (
        "40",
        80,
        80,
        23.573,
        6.3762 * _KG_M,
        171.6341,
        171.6341,
        _PDF.format(123),
        {},
    ),
    "40-8080-Lite": (
        "40",
        80,
        80,
        20.260,
        5.4675 * _KG_M,
        137.7456,
        137.7456,
        _PDF.format(124),
        {},
    ),
    "45-4545-Lite": (
        "45",
        45,
        45,
        5.167,
        1.3976 * _KG_M,
        9.2029,
        9.2029,
        _PDF.format(129),
        {},
    ),
    "45-4590": (
        "45",
        45,
        90,
        12.615,
        3.4109 * _KG_M,
        104.2072,
        25.2637,
        _PDF.format(130),
        {},
    ),
}

# --------------------------------------------------------------- connectors
# Dims keys per kind (see connectors.py). Fractional dims in inches.
_INTERPRETED = (
    "the distributor table only gives letter dimensions (A, B, C…); read as "
    "this feature"
)
_GENERIC_EF = (
    "generic end fastener (a socket head cap screw into the tapped centre bore, "
    "the series' thread); our designation and typical ISO 4762 / ASME B18.3 "
    "dimensions, not an 80/20 part number"
)
_CONNECTORS = [
    # ---- T-nuts --------------------------------------------------------
    (
        "3382",
        "economy_tnut",
        "10",
        "1/4-20 economy T-nut, centred thread",
        "1/4-20",
        {"length": 1.000, "width": 0.443, "thickness": 0.124},
        "https://8020.net/3382.html",
        0.009,
        {"width": _INTERPRETED, "thickness": _INTERPRETED},
    ),
    (
        "3278",
        "economy_tnut",
        "15",
        "5/16-18 economy T-nut, offset thread",
        "5/16-18",
        {"length": 0.984, "width": 0.638, "thickness": 0.222},
        "https://8020.net/3278.html",
        0.020,
        {"width": _INTERPRETED, "thickness": _INTERPRETED},
    ),
    (
        "40-1981",
        "economy_tnut",
        "40",
        "M8 economy T-nut, offset thread",
        "M8",
        {"length": 24.99 / INCH, "width": 16.19 / INCH, "thickness": 5.64 / INCH},
        "https://8020.net/40-1981.html",
        None,
        {"width": _INTERPRETED, "thickness": _INTERPRETED},
    ),
    (
        "3204",
        "standard_tnut",
        "10",
        "1/4-20 standard slide-in T-nut",
        "1/4-20",
        {"length": 0.490, "width": 0.431, "thickness": 0.171},
        "https://8020.net/3204.html",
        None,
        {"neck": "locating neck not modelled"},
    ),
    (
        "3203",
        "standard_tnut",
        "15",
        "5/16-18 standard slide-in T-nut",
        "5/16-18",
        {"length": 0.700, "width": 0.625, "thickness": 0.243},
        "https://8020.net/3203.html",
        None,
        {"neck": "locating neck not modelled"},
    ),
    (
        "40-1984",
        "standard_tnut",
        "40",
        "M8 standard slide-in T-nut",
        "M8",
        {"length": 17.45 / INCH, "width": 15.88 / INCH, "thickness": 6.35 / INCH},
        "https://8020.net/40-1984.html",
        None,
        {"neck": "locating neck not modelled"},
    ),
    (
        "3923",
        "roll_in_tnut",
        "10",
        "1/4-20 roll-in T-nut with ball spring",
        "1/4-20",
        {"length": 0.630, "width": 0.386, "thickness": 0.203},
        STEINER_CATALOG
        + "Fastening-Methods/Hardware/T-Nuts/Roll-In/80-20-3923-Roll-In-T-Nut-with-Ball-"
        "Springwith-fastening-optionvertical-position-677586",
        None,
        {"shape": "drawn as its base block (rounded roll-in edges not modelled)"},
    ),
    (
        "3376",
        "drop_in_tnut",
        "10",
        "1/4-20 drop-in T-nut with flex handle",
        "1/4-20",
        {"length": 0.620, "width": 0.395, "thickness": 0.200},
        STEINER_CATALOG
        + "Fastening-Methods/Hardware/T-Nuts/Roll-In/80-20-3376-10-S-DROP-IN-T-NUT-506858",
        None,
        {"width": _INTERPRETED, "thickness": _INTERPRETED, "shape": "base block only"},
    ),
    (
        "3282",
        "drop_in_tnut",
        "15",
        "5/16-18 drop-in T-nut with flex handle",
        "5/16-18",
        {"length": 0.875, "width": 0.510, "thickness": 0.285},
        STEINER_CATALOG
        + "Fastening-Methods/Hardware/T-Nuts/Roll-In/80-20-3282-15-S-DROP-IN-T-NUT-508860",
        None,
        {"width": _INTERPRETED, "thickness": _INTERPRETED, "shape": "base block only"},
    ),
    # ---- screws --------------------------------------------------------
    (
        "3061",
        "screw",
        "10",
        "1/4-20 x 1/2 in button head socket cap screw",
        "1/4-20",
        {
            "head_diameter": 0.428,
            "head_height": 0.127,
            "length": 0.500,
            "diameter": 0.250,
        },
        STEINER + "3061-1-4-20-X5-BHSCS-506857",
        None,
        {"head_diameter": _INTERPRETED, "head_height": _INTERPRETED},
    ),
    (
        "3111",
        "screw",
        "15",
        "5/16-18 x 5/8 in button head socket cap screw",
        "5/16-18",
        {
            "head_diameter": 0.537,
            "head_height": 0.159,
            "length": 0.625,
            "diameter": 0.3125,
        },
        STEINER + "3111-5-16-18-X625-BHSCSspecial-id4-513641",
        None,
        {"head_diameter": _INTERPRETED, "head_height": _INTERPRETED},
    ),
    (
        "ISO7380-M8x16",
        "screw",
        "40",
        "M8 x 16 button head screw (ISO 7380)",
        "M8",
        {
            "head_diameter": 14.0 / INCH,
            "head_height": 4.4 / INCH,
            "length": 16.0 / INCH,
            "diameter": 8.0 / INCH,
        },
        "ISO 7380-1 standard part (no 80/20 product page found)",
        None,
        {
            "part_number": "no 80/20 part number found for the M8 bracket screw; "
            "ISO 7380 standard part"
        },
    ),
    # ---- anchor fasteners (in the butting member's end) -----------------
    (
        "3395",
        "anchor",
        "10",
        "10 series standard anchor fastener assembly",
        "10-32",
        {
            "cam_diameter": 0.562,
            "cam_height": 0.406,
            "screw_diameter": 0.190,
            "screw_length": 0.750,
            "nut_length": 0.490,
            "nut_width": 0.431,
            "nut_thickness": 0.171,
            "counterbore": 0.5625,
            "from_end": 0.4375,
        },
        STEINER_CATALOG
        + "Fastening-Methods/Internal-Fasteners/Anchor-Fasteners/Standard-Anchor-Fastener-"
        "Assemblies/80-20-3395-10-S-ANCHOR-FASTENER-511957",
        0.031 / 2.2046,
        {
            "cam_diameter": _INTERPRETED,
            "cam_height": _INTERPRETED,
            "counterbore": "80/20's 6160 counterbore cutter diameter (9/16 in)",
            "from_end": "counterbore position not published; 7/16 in from the end",
        },
    ),
    (
        "3360",
        "anchor",
        "15",
        "15 series standard anchor fastener assembly",
        "5/16-18",
        {
            "cam_diameter": 0.810,
            "cam_height": 0.625,
            "screw_diameter": 0.3125,
            "screw_length": 1.300,
            "nut_length": 0.700,
            "nut_width": 0.625,
            "nut_thickness": 0.250,
            "counterbore": 0.8125,
            "from_end": 0.6875,
        },
        STEINER_CATALOG
        + "Fastening-Methods/Internal-Fasteners/Anchor-Fasteners/Standard-Anchor-Fastener-"
        "Assemblies/80-20-3360-15-S-ANCHOR-FASTENER-508483",
        None,
        {
            "cam_diameter": _INTERPRETED,
            "cam_height": _INTERPRETED,
            "counterbore": "80/20's 6060 counterbore cutter diameter (13/16 in)",
            "from_end": "counterbore position not published; 11/16 in from the end",
        },
    ),
    # ---- inside corner brackets ----------------------------------------
    (
        "4119",
        "corner_bracket",
        "10",
        "10 series 2-hole inside corner bracket",
        None,
        {
            "leg": 1.000,
            "width": 0.875,
            "thickness": 0.188,
            "hole": 0.281,
            "holes": (0.500,),
        },
        "https://8020.net/4119.html",
        None,
        {"thickness": _INTERPRETED},
    ),
    (
        "4115",
        "corner_bracket_4",
        "10",
        "10 series 4-hole tall inside corner bracket",
        None,
        {
            "leg": 2.000,
            "width": 0.875,
            "thickness": 0.188,
            "hole": 0.281,
            "holes": (0.500, 1.500),
        },
        STEINER + "4115-10-S-4-HOLE-2-INSIDE-513228",
        None,
        {"holes": _INTERPRETED},
    ),
    (
        "4302",
        "corner_bracket",
        "15",
        "15 series 2-hole inside corner bracket",
        None,
        {
            "leg": 1.500,
            "width": 1.310,
            "thickness": 0.250,
            "hole": 0.328,
            "holes": (0.750,),
        },
        STEINER + "4302-15-S-2-HOLE-INSIDE-506939",
        None,
        {"thickness": _INTERPRETED},
    ),
    (
        "4301",
        "corner_bracket_4",
        "15",
        "15 series 4-hole tall inside corner bracket",
        None,
        {
            "leg": 3.000,
            "width": 1.310,
            "thickness": 0.250,
            "hole": 0.328,
            "holes": (0.750, 2.250),
        },
        STEINER_CATALOG
        + "Fastening-Methods/External-Fasteners/BracketsGussets-And-Corners/Tall-Corner-"
        "Brackets/80-20-4301-15-S-4-HOLE-INSIDE-508949",
        None,
        {"holes": _INTERPRETED},
    ),
    # ---- gusseted corner brackets --------------------------------------
    (
        "4132",
        "gusset_bracket",
        "10",
        "10 series 2-hole gusseted inside corner bracket",
        None,
        {
            "leg": 1.000,
            "width": 0.875,
            "thickness": 0.188,
            "hole": 0.281,
            "holes": (0.500,),
        },
        "https://8020.net/4132.html",
        None,
        {"gusset": "gusset web shape not published; two side webs drawn"},
    ),
    (
        "4136",
        "gusset_bracket_4",
        "10",
        "10 series 4-hole gusseted inside corner bracket",
        None,
        {
            "leg": 2.000,
            "width": 0.875,
            "thickness": 0.188,
            "hole": 0.281,
            "holes": (0.500, 1.500),
        },
        STEINER + "4136-10-S-4-HOLE-INSIDE-506004",
        None,
        {"gusset": "gusset web shape not published; two side webs drawn"},
    ),
    (
        "4332",
        "gusset_bracket",
        "15",
        "15 series 2-hole gusseted inside corner bracket",
        None,
        {
            "leg": 1.500,
            "width": 1.312,
            "thickness": 0.250,
            "hole": 0.328,
            "holes": (0.750,),
        },
        STEINER + "4332-15-S-2-HOLE-INSIDE-513429",
        None,
        {"gusset": "gusset web shape not published; two side webs drawn"},
    ),
    (
        "4336",
        "gusset_bracket_4",
        "15",
        "15 series 4-hole gusseted inside corner bracket",
        None,
        {
            "leg": 3.000,
            "width": 1.312,
            "thickness": 0.250,
            "hole": 0.328,
            "holes": (0.750, 2.250),
        },
        STEINER + "4336-15-S-4-HOLE-INSIDE-510799",
        None,
        {"gusset": "gusset web shape not published; two side webs drawn"},
    ),
    (
        "40-4336",
        "gusset_bracket",
        "40",
        "40 series 4-hole gusseted inside corner bracket",
        None,
        {
            "leg": 80 / INCH,
            "width": 36 / INCH,
            "thickness": 6 / INCH,
            "hole": 8.3 / INCH,
            "holes": (20 / INCH, 60 / INCH),
        },
        STEINER + "40-4336-40-S-4-HOLE-INSIDE-513109",
        None,
        {"gusset": "gusset web shape not published; two side webs drawn"},
    ),
    # ---- joining plates -------------------------------------------------
    (
        "4117",
        "straight_plate",
        "10",
        "10 series 4-hole straight joining strip",
        None,
        {
            "length": 4.000,
            "width": 0.875,
            "thickness": 0.188,
            "hole": 0.257,
            "pitch": 1.0,
        },
        STEINER + "4117-10-S-4-HOLE-JOINING-511521",
        None,
        {},
    ),
    (
        "4305",
        "straight_plate",
        "15",
        "15 series 4-hole straight joining strip",
        None,
        {
            "length": 6.000,
            "width": 1.490,
            "thickness": 0.250,
            "hole": 0.328,
            "pitch": 1.5,
        },
        STEINER + "4305-15-S-4-HOLE-JOINING-513392",
        None,
        {},
    ),
    (
        "4151",
        "l_plate",
        "10",
        "10 series 5-hole 90 degree joining plate",
        None,
        {
            "length": 3.000,
            "width": 1.000,
            "thickness": 0.188,
            "hole": 0.257,
            "pitch": 1.0,
        },
        STEINER + "4151-10-S-5-HOLE-90-DEGREE-505902",
        None,
        {},
    ),
    (
        "4351",
        "l_plate",
        "15",
        "15 series 5-hole 90 degree joining plate",
        None,
        {
            "length": 4.500,
            "width": 1.500,
            "thickness": 0.250,
            "hole": 0.328,
            "pitch": 1.5,
        },
        STEINER + "4351-15-S-5-HOLE-90-DEGREE-512635",
        None,
        {},
    ),
    (
        "4140",
        "t_plate",
        "10",
        "10 series 5-hole tee joining plate",
        None,
        {
            "length": 3.000,
            "width": 1.000,
            "thickness": 0.188,
            "hole": 0.257,
            "pitch": 1.0,
        },
        STEINER + "4140-10-S-5-HOLE-TEE-JOINING-507006",
        None,
        {},
    ),
    (
        "4340",
        "t_plate",
        "15",
        "15 series 5-hole tee joining plate",
        None,
        {
            "length": 4.500,
            "width": 1.500,
            "thickness": 0.250,
            "hole": 0.328,
            "pitch": 1.5,
        },
        STEINER + "4340-15-S-5-HOLE-TEE-JOINING-513456",
        None,
        {},
    ),
    # ---- end fasteners (generic: end tap + access hole) -----------------
    (
        "EF-10",
        "end_fastener",
        "10",
        "1/4-20 x 1-1/2 in socket head end fastener (tap the end, access hole across)",
        "1/4-20",
        {
            "head_diameter": 0.375,
            "head_height": 0.250,
            "length": 1.500,
            "diameter": 0.250,
            "access_hole": 0.406,
            "clearance": 0.281,
        },
        "https://8020.net/1010.html",
        0.012,
        {"part_number": _GENERIC_EF, "dims": _GENERIC_EF},
    ),
    (
        "EF-15",
        "end_fastener",
        "15",
        "5/16-18 x 2-1/4 in socket head end fastener (tap the end, access hole across)",
        "5/16-18",
        {
            "head_diameter": 0.469,
            "head_height": 0.3125,
            "length": 2.250,
            "diameter": 0.3125,
            "access_hole": 0.500,
            "clearance": 0.344,
        },
        "https://8020.net/1515.html",
        0.025,
        {"part_number": _GENERIC_EF, "dims": _GENERIC_EF},
    ),
    (
        "EF-40",
        "end_fastener",
        "40",
        "M8 x 60 socket head end fastener (tap the end, access hole across)",
        "M8",
        {
            "head_diameter": 13.0 / INCH,
            "head_height": 8.0 / INCH,
            "length": 60.0 / INCH,
            "diameter": 8.0 / INCH,
            "access_hole": 14.0 / INCH,
            "clearance": 9.0 / INCH,
        },
        "https://8020.net/40-4040.html",
        0.030,
        {"part_number": _GENERIC_EF, "dims": _GENERIC_EF},
    ),
    # ---- end caps (per profile) ----------------------------------------
    (
        "2015",
        "end_cap",
        "1010",
        "1010 end cap with push-in fasteners, black",
        None,
        {"width": 1.000, "height": 1.000, "thickness": 0.125},
        STEINER + "2015-1010-END-CAP-BLACK-507030",
        None,
        {"thickness": _INTERPRETED},
    ),
    (
        "2025",
        "end_cap",
        "1020",
        "1020 end cap with push-in fasteners, black",
        None,
        {"width": 1.000, "height": 2.000, "thickness": 0.125},
        STEINER_CAPS + "80-20-2025-1020-END-CAP-BLACK-513463",
        None,
        {"thickness": _INTERPRETED},
    ),
    (
        "2030",
        "end_cap",
        "1515",
        "1515 end cap with push-in fasteners, black",
        None,
        {"width": 1.500, "height": 1.500, "thickness": 0.188},
        STEINER_CAPS + "80-20-2030-1515-1515-LITE-END-CAP-BLACK-W-PUSH-INS-509540",
        None,
        {"thickness": _INTERPRETED},
    ),
]

# Which part a role uses by default in each series (end caps: per profile).
_DEFAULTS = {
    ("tnut", "10"): "3382",
    ("tnut", "15"): "3278",
    ("tnut", "40"): "40-1981",
    ("screw", "10"): "3061",
    ("screw", "15"): "3111",
    ("screw", "40"): "ISO7380-M8x16",
    ("end_fastener", "10"): "EF-10",
    ("end_fastener", "15"): "EF-15",
    ("end_fastener", "40"): "EF-40",
    ("anchor", "10"): "3395",
    ("anchor", "15"): "3360",
    ("corner_bracket", "10"): "4119",
    ("corner_bracket", "15"): "4302",
    ("gusset_bracket", "10"): "4132",
    ("gusset_bracket", "15"): "4332",
    ("gusset_bracket", "40"): "40-4336",
    ("straight_plate", "10"): "4117",
    ("straight_plate", "15"): "4305",
    ("l_plate", "10"): "4151",
    ("l_plate", "15"): "4351",
    ("t_plate", "10"): "4140",
    ("t_plate", "15"): "4340",
    ("end_cap", "1010"): "2015",
    ("end_cap", "1020"): "2025",
    ("end_cap", "1515"): "2030",
    ("end_cap", "1515-Lite"): "2030",  # sold as "1515 / 1515-LITE end cap"
}

# Aluminium density used to check catalog weight against area (6063 / 6005A).
ALUMINIUM_DENSITY_KG_M3 = 2700.0


_MEASURED_SLOT = (
    "measured on 80/20's line drawing of the series' one-cell profile "
    "(catalogs/c8020_sections.py): face to chamber floor on the slot axis / "
    "widest chamber width"
)


def _measured_slot(series: SlotSeries, profiles) -> SlotSeries:
    """Metric series: slot depth and undercut measured on the drawing of the
    series' square one-cell profile (80/20 does not print them)."""
    from dataclasses import replace

    from ..section import measure_slot, traced_section

    base = next(
        p
        for p in profiles.values()
        if p.series == series.series
        and abs(p.width - series.pitch) < 1e-6
        and abs(p.height - series.pitch) < 1e-6
    )
    drawing = traced_section(base.drawing)
    depth, undercut = measure_slot(drawing["outer"], base.height)
    approx = {
        k: v for k, v in series.approximated.items() if k not in ("depth", "undercut")
    }
    return replace(
        series,
        depth=round(depth, 3),
        undercut=round(undercut, 3),
        source=series.source + f" + measured: {SECTION_SOURCE} p. {drawing['page']}",
        approximated=approx | {"measured": _MEASURED_SLOT},
    )


def _solve_depth(spec: ProfileSpec, series: SlotSeries) -> SlotSeries:
    """Metric series: slot depth so the 1-cell profile's section area equals
    its catalog area."""
    from dataclasses import replace

    from ..section import TSlotSection

    lo, hi = series.lip + 0.1, series.pitch / 2 - series.bore / 2 - 0.5
    for _ in range(60):
        mid = (lo + hi) / 2
        area = TSlotSection(spec, replace(series, depth=mid)).area
        lo, hi = (mid, hi) if area > spec.area else (lo, mid)
    return replace(series, depth=round((lo + hi) / 2, 3))


def _build() -> Catalog:
    series: dict[str, SlotSeries] = {}
    for name, row in _SERIES.items():
        (
            unit,
            pitch,
            opening,
            lip,
            undercut,
            bottom,
            depth,
            bore,
            thread,
            r,
            src,
            approx,
        ) = row
        k = INCH if unit == "in" else 1.0
        series[name] = SlotSeries(
            series=name,
            unit_system="fractional" if unit == "in" else "metric",
            pitch=pitch * k,
            opening=opening * k,
            lip=lip * k,
            undercut=undercut * k,
            bottom=bottom * k,
            depth=(depth or 0.0) * k,
            bore=bore * k,
            thread=thread,
            corner_radius=r * k,
            source=src,
            approximated=dict(approx),
        )
    profiles: dict[str, ProfileSpec] = {}
    for pn, (sname, w, h, area, wt, ix, iy, src, approx) in _PROFILES.items():
        metric = series[sname].unit_system == "metric"
        k = 1.0 if metric else INCH
        area_mm2 = area * 100.0 if metric else area * INCH**2
        inertia = 1e4 if metric else INCH**4
        profiles[pn] = ProfileSpec(
            part_number=pn,
            series=sname,
            width=w * k,
            height=h * k,
            area=area_mm2,
            weight=wt * LB_PER_IN_TO_KG_PER_M,
            ix=ix * inertia,
            iy=iy * inertia,
            description=(
                f"80/20 {pn} T-slot profile, "
                + (f"{w:g} x {h:g} mm" if metric else f"{w:g} x {h:g} in")
                + f", {sname} series"
            ),
            source=src
            + (
                f" + measured section: 80/20 catalog {SECTION_SOURCE} p. {SECTIONS[pn]['page']}"
                if pn in SECTIONS
                else ""
            ),
            approximated={
                k: v
                for k, v in dict(approx).items()
                if not (pn in SECTIONS and k == "section")
            },
            drawing=pn if pn in SECTIONS else None,
        )
    profiles = mark_estimated_sections(
        profiles, {k: v.pitch for k, v in series.items()}
    )
    for name, s in list(series.items()):
        if s.depth == 0.0:
            series[name] = _measured_slot(s, profiles)
    connectors: dict[str, ConnectorSpec] = {}
    for pn, kind, sname, desc, thread, dims, src, weight_kg, approx in _CONNECTORS:
        conv = {
            key: (
                tuple(v * INCH for v in val) if isinstance(val, tuple) else val * INCH
            )
            for key, val in dims.items()
        }
        connectors[pn] = ConnectorSpec(
            part_number=pn,
            kind=kind,
            series=sname,
            description=desc,
            dims=conv,
            source=src,
            thread=thread,
            weight=weight_kg,
            approximated=dict(approx),
        )
    return Catalog(
        name="8020",
        vendor="80/20",
        series=series,
        profiles=profiles,
        connectors=connectors,
        defaults=dict(_DEFAULTS),
    )


CATALOG = register_catalog(_build())
