"""T-slot profiles: a ``cadbuildr.frames`` Profile drawn from catalog data,
and a standalone cut-length extrusion Part.

Anchors (same convention as ``cadbuildr.stdlib``'s ``AluExtrusion``, so
stdlib's ``TSlotNut`` mates too): ``end_a`` / ``end_b`` on the cut ends
(+Z = outward), ``axis`` on the centre line (+Z along the extrusion), and
one anchor per T-slot at its opening on the outer face, at the start of the
material (``slot_top_0``, ``slot_right_1``…: +Z = outward face normal, +X
= along the extrusion). ``slot_anchor(part, slot, at)`` slides one along.

Interfaces: every slot anchor carries a ``TSlot(series, slot)`` (``slot`` =
nominal opening in mm), the cut ends a ``PlaneFace``. A T-nut, a bracket
face, a panel or another profile then joins with ``assembly.connect``.

Extrusion local coordinates (also frame members'): +X along the
extrusion, the profile's u (width) along +Y, v (height) along +Z.
"""

from __future__ import annotations

from typing import Any

from cadbuildr.foundation import (
    Circle,
    Extrusion,
    Part,
    Point,
    Sketch,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.interfaces import PlaneFace, TSlot
from cadbuildr.foundation.library import Color, Num, OneOf
from cadbuildr.frames._library import part as library_part  # ids frames.tslot:<Class>
from cadbuildr.frames.interfaces import ExtrusionEnd, TSlotChannel
from cadbuildr.frames.profiles import Profile

from .catalog import (
    Catalog,
    ProfileSpec,
    SlotSeries,
    all_profiles,
    catalog_names,
    get_catalog,
)
from .section import Slot, TSlotSection

ALUMINIUM_COLOR = "#c3c8ce"  # clear anodised

#: Every catalog's profile part numbers (the ``profile`` input's options).
PROFILES = all_profiles()
#: Registered catalog names.
CATALOGS = catalog_names()


def _polygon(sketch: Sketch, pts) -> Any:
    pencil = sketch.pencil
    pencil.move_to(*pts[0])
    for p in pts[1:]:
        pencil.line_to(*p)
    return pencil.close()


def _other_catalog(part_number: str, preferred: Catalog) -> Catalog:
    for name in catalog_names():
        cat = get_catalog(name)
        if str(part_number).strip() in cat.profiles:
            return cat
    key = str(part_number).strip()
    for name in catalog_names():
        cat = get_catalog(name)
        if key in cat.series:
            examples = [p.part_number for p in cat.profiles.values() if p.series == key]
            raise ValueError(
                f"{key!r} is a {cat.vendor} slot SERIES, not a profile: pass a profile "
                f"part number such as {', '.join(examples[:4])}"
            )
    return preferred  # re-raises the preferred catalog's "unknown profile"


class TSlotProfile(Profile):
    """A catalog T-slot cross-section, usable as a ``cadbuildr.frames``
    profile. ``TSlotProfile("1010")``, ``TSlotProfile("40-4040")``,
    ``TSlotProfile("B20-2040")`` (part numbers are unique across catalogs:
    the one listing it is used when ``catalog`` does not).

    The outer outline (with the slots) is the frames ``outer``; the centre
    bores and internal hollows are cut by :func:`cut_holes` (``TSlotFrame``
    and ``TSlotExtrusion`` do it for you)."""

    def __init__(self, part_number: str = "1010", catalog: str | Catalog = "8020"):
        cat = get_catalog(catalog) if isinstance(catalog, str) else catalog
        try:
            spec = cat.profile(part_number)
        except ValueError:
            cat = _other_catalog(part_number, cat)
            spec = cat.profile(part_number)
        self.catalog = cat
        self.spec: ProfileSpec = spec
        self.series: SlotSeries = cat.slot_series(self.spec.series)
        self.section = TSlotSection(self.spec, self.series)

    # frames Profile API ------------------------------------------------
    @property
    def designation(self) -> str:  # type: ignore[override]
        return self.spec.part_number

    @property
    def part_number(self) -> str:
        return self.spec.part_number

    def outer(self, sketch: Sketch) -> Any:
        return _polygon(sketch, self.section.outline)

    def inner(self, sketch: Sketch) -> Any | None:
        return None  # bores / hollows: cut_holes()

    def support(self, du: float, dv: float) -> float:
        return self.section.support(du, dv)

    # holes --------------------------------------------------------------
    def holes(self, sketch_factory) -> list[Any]:
        """Bores and internal hollows, each drawn on a fresh sketch from
        ``sketch_factory()`` (in the section's u / v)."""
        out = []
        for u, v, r in self.section.bores():
            out.append(Circle(Point(sketch_factory(), u, v), r))
        for cavity in self.section.cavities():
            out.append(_polygon(sketch_factory(), cavity))
        return out

    # data ---------------------------------------------------------------
    @property
    def slots(self) -> list[Slot]:
        return self.section.slots()

    def slot(self, name: str) -> Slot:
        return self.section.slot(name)

    @property
    def estimated_section(self) -> bool:
        """True when the drawn section is an estimate (multi-cell hollows,
        see ``spec.approximated["section"]``)."""
        return "section" in self.spec.approximated and not self.section.traced

    @property
    def weight_per_m(self) -> float:
        """Catalog weight, kg/m."""
        return self.spec.weight

    def __repr__(self) -> str:
        return f"TSlotProfile({self.part_number!r})"


def slot_interface(profile: TSlotProfile) -> TSlot:
    """The ``TSlot`` interface of a profile's slots: ``series`` = the slot
    series, ``slot`` = the nominal opening in mm, which is what a T-nut's
    ``TSlotNutSeat`` must match (stdlib's 6 mm ``TSlotNut`` fits the
    ``20-2020`` and ``B20-*`` slots)."""
    return TSlot(series=profile.series.series, slot=round(profile.series.opening, 2))


def add_interface_once(part: Part, interface, anchor) -> None:
    """``part.add_interface`` unless the anchor already carries one (a
    frames member may come with its own end interfaces)."""
    name = anchor if isinstance(anchor, str) else anchor.name.value
    if any(i.anchor.name.value == name for i in getattr(part, "interfaces", [])):
        return
    part.add_interface(interface, anchor)


def as_profile(
    profile: str | TSlotProfile, catalog: str | Catalog = "8020"
) -> TSlotProfile:
    if isinstance(profile, TSlotProfile):
        return profile
    return TSlotProfile(str(profile), catalog)


def cut_holes(part: Part, profile: TSlotProfile, x0: float, x1: float) -> None:
    """Cut the profile's bores and hollows through ``part`` from local x0 to
    x1 (+ 1 mm each side), sketched on the part's YZ plane (u -> y, v -> z)."""
    for shape in profile.holes(lambda: Sketch(part.yz())):
        part.add_operation(Extrusion(shape, x1 + 1.0, start=x0 - 1.0, cut=True))


def add_tslot_anchors(part: Part, profile: TSlotProfile, x0: float, x1: float) -> None:
    """End, axis and per-slot anchors on a part built along +X from x0 to
    x1, with their interfaces (``PlaneFace`` on the ends, ``TSlot`` on every
    slot)."""
    part.add_anchor(make_anchor("end_a", (x0, 0.0, 0.0), z_axis=(-1.0, 0.0, 0.0)))
    part.add_anchor(make_anchor("end_b", (x1, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0)))
    part.add_anchor(make_anchor("axis", (x0, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0)))
    add_interface_once(part, PlaneFace(name="profile_end"), "end_a")
    add_interface_once(part, PlaneFace(name="profile_end"), "end_b")
    end_iface = ExtrusionEnd(
        width=round(profile.spec.width, 3),
        height=round(profile.spec.height, 3),
        series=profile.series.series,
    )
    end_a_ch = part.add_anchor(
        make_anchor("extrusion_end_a", (x0, 0.0, 0.0), z_axis=(-1.0, 0.0, 0.0))
    )
    end_b_ch = part.add_anchor(
        make_anchor("extrusion_end_b", (x1, 0.0, 0.0), z_axis=(1.0, 0.0, 0.0))
    )
    add_interface_once(part, end_iface, end_a_ch)
    add_interface_once(part, end_iface, end_b_ch)
    iface = slot_interface(profile)
    chan_iface = TSlotChannel(
        slot=round(profile.series.opening, 2), series=profile.series.series
    )
    for s in profile.slots:
        (u, v), (nu, nv) = s.center, s.normal
        anchor = make_anchor(
            s.name, (x0, u, v), z_axis=(0.0, nu, nv), x_axis=(1.0, 0.0, 0.0)
        )
        part.add_anchor(anchor)
        add_interface_once(part, iface, anchor)
        ch_anchor = make_anchor(
            f"channel_{s.name}",
            (x0, u, v),
            z_axis=(0.0, nu, nv),
            x_axis=(1.0, 0.0, 0.0),
        )
        part.add_anchor(ch_anchor)
        add_interface_once(part, chan_iface, ch_anchor)
    part.tslot_profile = profile  # type: ignore[attr-defined]
    part.slot_names = [s.name for s in profile.slots]  # type: ignore[attr-defined]


def slot_anchor(part: Part, slot: str, at: float, name: str | None = None):
    """Anchor on T-slot ``slot`` of an extrusion / frame member ``at`` mm
    along it from ``end_a`` (same orientation as the slot anchor)."""
    names = getattr(part, "slot_names", None)
    if names is None:
        raise ValueError(f"{part!r} has no T-slot anchors")
    if slot not in names:
        raise ValueError(f"unknown slot {slot!r} (choose from {names})")
    return part.anchor(slot).offset(
        [float(at), 0.0, 0.0], name=name or f"{slot}_at_{at:g}"
    )


@library_part(
    category="Profiles/Extrusions",
    name="T-slot extrusion",
    standard="80/20 · 20 mm / 6 mm slot",
    description="A cut length of a catalog T-slot profile (80/20 inch and metric "
    "series, generic 20 mm / 6 mm slot system) with slot and end anchors and "
    "TSlot interfaces.",
    featured=True,
    configurations={
        "1010 x 300": {"profile": "1010", "length": 300},
        "1515 x 600": {"profile": "1515", "length": 600},
        "20-2020 x 500": {"profile": "20-2020", "length": 500},
        "B20-2040 x 400": {"profile": "B20-2040", "length": 400},
    },
)
class TSlotExtrusion(Part):
    """A cut length of a catalog T-slot profile, along +X from 0 to
    ``length`` (mm). ``TSlotExtrusion("1010", 300)``.

    Args:
        profile: catalog part number (80/20 "1010", "1515", "40-4040"...,
            generic 20 mm system "B20-2020"...).
        length: cut length in mm.
        catalog: catalog searched first (part numbers are unique, so the
            catalog listing the profile is found either way).
        color: paint colour.
    """

    def __init__(
        self,
        profile: OneOf[PROFILES] = "1010",
        length: Num(min=1, max=6000, step=1) = 300.0,
        catalog: OneOf[CATALOGS] = "8020",
        color: Color = ALUMINIUM_COLOR,
    ):
        super().__init__()
        if not length > 0:
            raise ValueError(f"length must be > 0, got {length}")
        prof = as_profile(profile, catalog)
        self.profile = prof
        self.length = float(length)
        self.part_number = prof.part_number
        self.name = StringParameter(value=f"{prof.part_number}_{length:g}")
        self.add_operation(Extrusion(prof.outer(Sketch(self.yz())), self.length))
        cut_holes(self, prof, 0.0, self.length)
        add_tslot_anchors(self, prof, 0.0, self.length)
        if color is not None:
            self.paint(color)

    def slot_anchor(self, slot: str, at: float, name: str | None = None):
        return slot_anchor(self, slot, at, name)


def extrusion(profile: str = "1010", length: float = 300.0, catalog: str = "8020"):
    """A cut length of catalog extrusion: ``tslot.extrusion("1515", 600)``."""
    return TSlotExtrusion(profile, length, catalog)


class TSlot2020(TSlotExtrusion):
    """Metric 20 x 20 mm T-slot (80/20 ``20-2020``) of ``length`` mm. (80/20's
    own ``"2020"`` is the 2 x 2 in profile: ``TSlotExtrusion("2020", L)``.)"""

    def __init__(self, length: float = 300.0):
        super().__init__("20-2020", length)
