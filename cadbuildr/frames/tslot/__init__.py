"""T-slot aluminium framing on CADbuildr foundation + frames.

Catalog-driven (``"8020"``: 80/20 Inc. fractional 10 / 15 series and metric
20-45 series, standard and Lite; ``"bosch"``: Bosch Rexroth 30 / 40 / 45 mm
strut profiles; ``"item"``: item Line 5 / 6 / 8; ``"b20"``: the generic
20 mm / 6 mm slot system): sections traced from the vendors' drawings,
connectors with part numbers, butt-jointed frames with anchor fasteners or
corner brackets, end caps, feet / casters, infill panels and doors, linear
bearings, a bill of materials, a kerf-aware stock cut plan, CSV / quote
export and checks (``frame.problems()``, foundation ``check()``).

    from cadbuildr.frames import tslot
    frame = tslot.table(800, 500, 750, series="1010")
    print(frame.bom_table())

Every part / assembly is a library configurable (``@part`` / ``@assembly``):
``python -m cadbuildr.foundation.library manifest cadbuildr.frames.tslot``.
"""

from .accessories import Caster, DoorHandle, Hinge, LevelingFoot
from .bom import BomRow, Quote, QuoteLine, totals
from .cutting import STOCK_LENGTHS, Bar, CutPlan, CutPlanError, nest
from .builders import (
    TSlotBox,
    TSlotRectangle,
    TSlotTable,
    box,
    rectangle_frame,
    table,
)
from .catalog import (
    Catalog,
    ConnectorSpec,
    ProfileSpec,
    SlotSeries,
    all_profiles,
    catalog_names,
    find_catalog,
    get_catalog,
    register_catalog,
)
from .connectors import (
    AnchorFastener,
    Connector,
    CornerBracket,
    EndCap,
    EndFastener,
    JoiningPlate,
    Screw,
    TNut,
    connector_spec,
)
from .frame import FrameCheckError, Panel, Problem, TSlotFrame
from .motion import BearingFitError, LinearBearing, LinearSlide
from .panels import (
    InfillPanel,
    PanelFitError,
    TSlotDoor,
    max_panel_thickness,
    panel_allowance,
)
from .joints import JOINT_TYPES, TSlotJoints, find_slot
from .profile import (
    TSlot2020,
    TSlotExtrusion,
    TSlotProfile,
    extrusion,
    slot_anchor,
    slot_interface,
)
from .projects import Enclosure, PrinterFrame, Workbench
from .section import TSlotSection
from .structure import (
    E_ALUMINIUM,
    MemberDeflection,
    beam_deflection,
    deflection,
    max_load,
    profile_inertia,
    section_inertia,
)

LIBRARY_ID = "frames.tslot"
LIBRARY_NAME = "CADbuildr T-slot framing"
LIBRARY_TAB = "T-slot"
TOOLBAR = {
    "tab": "T-slot",
    "sections": [
        {"id": "profiles", "label": "Profiles", "items": ["TSlotExtrusion"]},
        {
            "id": "frames",
            "label": "Frames",
            "items": ["TSlotBox", "TSlotTable", "TSlotRectangle"],
        },
        {
            "id": "hardware",
            "label": "Hardware",
            "items": [
                "TNut",
                "Screw",
                "AnchorFastener",
                "EndFastener",
                "CornerBracket",
                "JoiningPlate",
            ],
        },
        {
            "id": "finishing",
            "label": "Caps, feet & panels",
            "items": ["EndCap", "LevelingFoot", "Caster", "Panel"],
        },
        {
            "id": "doors",
            "label": "Panels & doors",
            "items": ["InfillPanel", "TSlotDoor", "Hinge", "DoorHandle"],
        },
        {
            "id": "motion",
            "label": "Linear motion",
            "items": ["LinearBearing", "LinearSlide"],
        },
        {
            "id": "projects",
            "label": "Projects",
            "items": ["Workbench", "Enclosure", "PrinterFrame"],
        },
    ],
}


def profiles(catalog: str = "8020") -> list[str]:
    """Part numbers of a catalog's profiles (``tslot.all_profiles()``: every
    catalog's)."""
    return list(get_catalog(catalog).profiles)


def part(part_number: str, catalog: str = "8020"):
    """A standalone connector Part by catalog part number (any catalog):
    ``tslot.part("4119")`` (bracket), ``tslot.part("3382")`` (T-nut),
    ``tslot.part("B20-TNUT-M5")``…"""
    spec, _ = connector_spec(part_number, catalog)
    kind = spec.kind
    if kind.endswith("tnut"):
        return TNut(spec.part_number, catalog)
    if kind in ("screw", "cap_screw"):
        return Screw(spec.part_number, catalog)
    if "bracket" in kind:
        return CornerBracket(spec.part_number, catalog)
    if kind.endswith("_plate"):
        return JoiningPlate(spec.part_number, catalog)
    if kind == "end_cap":
        return EndCap(spec.part_number, catalog)
    if kind == "anchor":
        return AnchorFastener(spec.part_number, catalog)
    if kind == "end_fastener":
        return EndFastener(spec.part_number, catalog)
    raise ValueError(f"no Part builder for {part_number} ({kind})")


__all__ = [
    "E_ALUMINIUM",
    "MemberDeflection",
    "beam_deflection",
    "deflection",
    "max_load",
    "profile_inertia",
    "section_inertia",
    "AnchorFastener",
    "BomRow",
    "Caster",
    "Catalog",
    "ConnectorSpec",
    "Connector",
    "CornerBracket",
    "DoorHandle",
    "Enclosure",
    "EndCap",
    "EndFastener",
    "FrameCheckError",
    "Hinge",
    "JOINT_TYPES",
    "JoiningPlate",
    "LevelingFoot",
    "Panel",
    "PrinterFrame",
    "Problem",
    "ProfileSpec",
    "Quote",
    "QuoteLine",
    "Screw",
    "SlotSeries",
    "TNut",
    "TSlot2020",
    "TSlotBox",
    "TSlotExtrusion",
    "TSlotFrame",
    "TSlotJoints",
    "TSlotProfile",
    "TSlotRectangle",
    "TSlotSection",
    "TSlotTable",
    "Workbench",
    "all_profiles",
    "box",
    "catalog_names",
    "connector_spec",
    "extrusion",
    "find_catalog",
    "find_slot",
    "get_catalog",
    "part",
    "profiles",
    "rectangle_frame",
    "register_catalog",
    "slot_anchor",
    "slot_interface",
    "table",
    "totals",
    "Bar",
    "BearingFitError",
    "CutPlan",
    "CutPlanError",
    "InfillPanel",
    "LinearBearing",
    "LinearSlide",
    "PanelFitError",
    "STOCK_LENGTHS",
    "TSlotDoor",
    "max_panel_thickness",
    "nest",
    "panel_allowance",
]
