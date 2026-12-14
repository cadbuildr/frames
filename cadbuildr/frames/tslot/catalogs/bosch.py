"""Bosch Rexroth strut profiles (``catalog="bosch"``): 30 mm / 8 mm slot,
40 mm and 45 mm / 10 mm slot, light (``L``) and standard (heavy) sections.

Every number is read from Bosch Rexroth's "Basic Mechanic Elements" main
catalog MGE 14.0, 3 842 540 392 (2019-07), hosted by RS:
https://docs.rs-online.com/4b0e/A700000009494056.pdf — profile table
p. 2-3 to 2-5 (A, Ix, Iy, m), profile pages 2-16 to 2-45 (part numbers,
drawings, cover caps), T-nuts p. 3-4, brackets p. 3-20 to 3-24. The
profile sections are traced from those drawings
(``catalogs/bosch_sections.py``, ``scripts/measure_sections.py``) and the
slot chamber is measured on them; the tests check the traced A / Ix / Iy
against the table. No Bosch CAD, drawing or image ships here.

Part numbers are Bosch's material numbers written without spaces
(``3842992425`` = "3 842 992 425", the 45x45L profile cut to length);
``description`` carries the Bosch designation (``45x45L``). Profile ``Ix``
here is about the profile's width (u) axis standing as width x height.

Cross-vendor: the 8 mm slot (``TSlot(slot=8)``) is the one of item Line 8
and 80/20's 30 / 40 series, the 10 mm slot the one of 80/20's 45 series;
``TSlotFrame.problems()`` verifies a foreign T-nut against this chamber.
"""

from __future__ import annotations

from ..catalog import Catalog, ConnectorSpec, ProfileSpec, register_catalog
from ._measured import measured_series

MGE = "https://docs.rs-online.com/4b0e/A700000009494056.pdf"
DIN_7984 = "DIN 7984 (low head socket cap screw: dk / k for M6 = 10 / 3.5, M8 = 13 / 5)"

_INTERPRETED = "the catalog drawing prints unlabelled dimensions; read as this feature"
_CAP_T = "Estimated: cover cap thickness not printed (PP cap, typical 3 mm)"
_FS = (
    "fastening material of the bracket set (FS), not sold separately; our "
    "designation (screw standard + size)"
)
_NUT_CHAMFER = (
    "Estimated: chamfer per side of the twist-in nut's lower edges, read off "
    "the catalog drawing's proportions"
)

# series: (pitch, one-cell traced profile, end tap thread, published slot
#          dims, corner radius) — MGE p. 2-2 (slot sizes / modular
#          dimensions) and the profile pages (core tap M8 / M12)
_SERIES = {
    "B30-N8": (30.0, "3842990720", "M8", {"opening": 8.0}),
    "B40-N10": (40.0, "3842993120", "M12", {"opening": 10.0}),
    "B45-N10": (45.0, "3842990520", "M12", {"opening": 10.0}),
}

# part number: (series, designation, width, height, A cm², Ix cm⁴, Iy cm⁴,
#               m kg/m, catalog page) — table p. 2-3 to 2-5
_PROFILES = {
    "3842990720": ("B30-N8", "30x30", 30, 30, 3.1, 2.8, 2.8, 0.9, "2-16"),
    "3842992457": ("B30-N8", "30x60", 30, 60, 5.5, 19.6, 5.1, 1.5, "2-19"),
    "3842993120": ("B40-N10", "40x40L", 40, 40, 5.6, 9.1, 9.1, 1.5, "2-25"),
    "3842993130": ("B40-N10", "40x80L", 40, 80, 9.9, 63.4, 17.3, 2.7, "2-29"),
    "3842992425": ("B45-N10", "45x45L", 45, 45, 6.0, 11.7, 11.7, 1.6, "2-35"),
    "3842990520": ("B45-N10", "45x45", 45, 45, 7.5, 13.8, 13.8, 2.0, "2-39"),
    "3842992432": ("B45-N10", "45x90L", 45, 90, 11.3, 82.0, 23.6, 3.0, "2-41"),
    "3842990300": ("B45-N10", "45x90", 45, 90, 15.4, 124.6, 32.8, 4.2, "2-43"),
    "3842992415": ("B45-N10", "90x90L", 90, 90, 24.1, 211.1, 211.1, 6.5, "2-45"),
}

# part number, kind, series, description, thread, dims (mm), page, approximated
_CONNECTORS = [
    (
        "3842501753",
        "tnut",
        "B30-N8",
        "T-nut 8 mm slot M6, steel galvanized (twist-in)",
        "M6",
        {"length": 8.0, "width": 16.5, "thickness": 6.0, "chamfer": 2.0},
        "3-4",
        {"chamfer": _NUT_CHAMFER},
    ),
    (
        "3842530287",
        "tnut",
        "B40-N10",
        "T-nut 10 mm slot M8, steel galvanized (twist-in)",
        "M8",
        {"length": 9.8, "width": 19.4, "thickness": 5.7, "chamfer": 2.0},
        "3-4",
        {"chamfer": _NUT_CHAMFER},
    ),
    (
        "DIN7984-M6x14",
        "cap_screw",
        "B30-N8",
        "Low head socket cap screw DIN 7984 M6 x 14 (bracket set FS2)",
        "M6",
        {"head_diameter": 10.0, "head_height": 3.5, "length": 14.0, "diameter": 6.0},
        "3-20",
        {"part_number": _FS},
    ),
    (
        "DIN7984-M8x20",
        "cap_screw",
        "B40-N10",
        "Low head socket cap screw DIN 7984 M8 x 20 (bracket set FS5)",
        "M8",
        {"head_diameter": 13.0, "head_height": 5.0, "length": 20.0, "diameter": 8.0},
        "3-22",
        {"part_number": _FS},
    ),
    (
        "DIN7984-M8x25",
        "cap_screw",
        "B45-N10",
        "Low head socket cap screw DIN 7984 M8 x 25 (bracket set FS7)",
        "M8",
        {"head_diameter": 13.0, "head_height": 5.0, "length": 25.0, "diameter": 8.0},
        "3-24",
        {"part_number": _FS},
    ),
    (
        "3842523528",
        "gusset_bracket",
        "B30-N8",
        "Bracket set 30x30, 8/8 slot, die-cast aluminium (2 x FS2)",
        "M6",
        {"leg": 27.0, "width": 28.0, "thickness": 6.0, "hole": 6.4, "holes": (15.0,)},
        "3-20",
        {"holes": _INTERPRETED + " (10 mm slot ending 20 mm from the corner)"},
    ),
    (
        "3842529383",
        "gusset_bracket",
        "B40-N10",
        "Bracket set 40x40, 10/10 slot, die-cast aluminium (2 x FS5)",
        "M8",
        {"leg": 36.0, "width": 38.0, "thickness": 5.5, "hole": 8.7, "holes": (20.0,)},
        "3-22",
        {"thickness": _INTERPRETED, "holes": _INTERPRETED},
    ),
    (
        "3842523561",
        "gusset_bracket",
        "B45-N10",
        "Bracket set 45x45, 10/10 slot, die-cast aluminium (2 x FS7)",
        "M8",
        {"leg": 41.0, "width": 43.0, "thickness": 5.0, "hole": 8.7, "holes": (23.0,)},
        "3-24",
        {"thickness": _INTERPRETED, "holes": _INTERPRETED + " (18.7 + 8.7 / 2)"},
    ),
]

# cover caps (signal gray, PP): profile -> (part number, page)
_CAPS = {
    "3842990720": ("3842548744", "2-16"),
    "3842992457": ("3842548780", "2-19"),
    "3842993120": ("3842548746", "2-25"),
    "3842993130": ("3842548748", "2-29"),
    "3842992425": ("3842548752", "2-35"),
    "3842990520": ("3842548752", "2-39"),
    "3842992432": ("3842548756", "2-41"),
    "3842990300": ("3842548756", "2-43"),
}


def _build() -> Catalog:
    series = {
        name: measured_series(
            name,
            pitch,
            key,
            thread,
            MGE + f" (p. 2-2; one-cell drawing {key})",
            published,
            corner_radius=1.0,
            approximated={"corner_radius": "not printed (parametric fallback only)"},
        )
        for name, (pitch, key, thread, published) in _SERIES.items()
    }
    profiles = {}
    for pn, (sname, des, w, h, a, ix, iy, m, page) in _PROFILES.items():
        profiles[pn] = ProfileSpec(
            part_number=pn,
            series=sname,
            width=float(w),
            height=float(h),
            area=a * 100.0,
            weight=m,
            ix=ix * 1e4,
            iy=iy * 1e4,
            description=f"Bosch Rexroth strut profile {des} ({w} x {h} mm, "
            f"{sname.split('-')[1][1:]} mm slot)",
            source=f"{MGE} p. {page} + p. 2-3..2-5 (A, Ix, Iy, m)",
            approximated={},
            drawing=pn,
        )
    connectors = {}
    for pn, kind, sname, desc, thread, dims, page, approx in _CONNECTORS:
        connectors[pn] = ConnectorSpec(
            part_number=pn,
            kind=kind,
            series=sname,
            description=desc,
            dims=dict(dims),
            source=(DIN_7984 + " + " if kind == "cap_screw" else "")
            + f"{MGE} p. {page}",
            thread=thread,
            weight=None,
            approximated=dict(approx),
        )
    defaults: dict[tuple[str, str], str] = {}
    for pn, kind, sname, *_ in _CONNECTORS:
        role = "screw" if kind == "cap_screw" else kind
        defaults[(role, sname)] = pn
        if kind == "gusset_bracket":
            defaults[("corner_bracket", sname)] = pn
    # one 10 mm slot T-nut for the 40 and 45 series (MGE p. 3-4)
    defaults[("tnut", "B45-N10")] = "3842530287"
    for prof, (cap, page) in _CAPS.items():
        p = profiles[prof]
        connectors.setdefault(
            cap,
            ConnectorSpec(
                part_number=cap,
                kind="end_cap",
                series=prof,
                description=f"Bosch Rexroth cover cap {p.description.split()[3]}, "
                "signal gray" + (" (with hole)" if cap == "3842548780" else ""),
                dims={"width": p.width, "height": p.height, "thickness": 3.0},
                source=f"{MGE} p. {page}",
                weight=None,
                approximated={"thickness": _CAP_T},
            ),
        )
        defaults[("end_cap", prof)] = cap
    return Catalog(
        name="bosch",
        vendor="Bosch Rexroth",
        series=series,
        profiles=profiles,
        connectors=connectors,
        defaults=defaults,
    )


CATALOG = register_catalog(_build())
