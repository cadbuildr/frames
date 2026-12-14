"""Catalog data model: T-slot series, profiles and connectors as plain data.

A vendor catalog (``"8020"`` first) is a module under ``catalogs/`` that
builds a :class:`Catalog` from tables. Every row records the public page it
was read from (``source``) and, for any value that is not published, an
``approximated`` entry ``{field: reason}`` — nothing is silently guessed.

All lengths in a :class:`Catalog` are millimetres (the tables convert from
the vendor's units on load), areas mm², weights kg/m, inertias mm⁴.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

INCH = 25.4
LB_PER_IN_TO_KG_PER_M = 0.45359237 / 0.0254


@dataclass(frozen=True)
class SlotSeries:
    """The T-slot shared by every profile of one series (``"10"``, ``"15"``,
    ``"40"``…). Slot shape, from the face inwards: a neck ``opening`` wide
    through the ``lip``; under the lips a chamber ``undercut`` wide that
    tapers to ``bottom`` at ``depth`` from the face."""

    series: str
    unit_system: str  # "fractional" | "metric"
    pitch: float  # profile module (1 in, 1.5 in, 20 mm…): slot spacing
    opening: float
    lip: float
    undercut: float
    bottom: float
    depth: float
    bore: float  # centre bore diameter (per cell)
    thread: str  # the series' fastener thread ("1/4-20", "M8"…)
    corner_radius: float
    source: str
    approximated: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ProfileSpec:
    """One extrusion of the catalog (``"1010"``, ``"40-4040"``…): ``width``
    (u) x ``height`` (v), in cells of its series' pitch."""

    part_number: str
    series: str
    width: float
    height: float
    area: float  # mm², catalog cross-section area
    weight: float  # kg/m
    ix: float | None  # mm⁴ (about the u axis)
    iy: float | None  # mm⁴ (about the v axis)
    description: str
    source: str
    approximated: Mapping[str, str] = field(default_factory=dict)
    # key of a section measured from the vendor's drawing
    # (``catalogs/c8020_sections.py``); None = parametric section
    drawing: str | None = None

    @property
    def designation(self) -> str:
        return self.part_number


@dataclass(frozen=True)
class ConnectorSpec:
    """One orderable connector (T-nut, screw, bracket, plate, end cap…).

    ``kind`` is the library's role name (``"economy_tnut"``,
    ``"corner_bracket"``…); ``dims`` its geometry in mm (keys per kind, see
    ``connectors.py``); ``fits`` the profiles / series it is sold for."""

    part_number: str
    kind: str
    series: str
    description: str
    dims: Mapping[str, float]
    source: str
    thread: str | None = None
    weight: float | None = None  # kg each
    fits: tuple[str, ...] = ()
    approximated: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Catalog:
    """A vendor catalog: series, profiles, connectors and the default
    connector per (kind, series)."""

    name: str
    vendor: str
    series: Mapping[str, SlotSeries]
    profiles: Mapping[str, ProfileSpec]
    connectors: Mapping[str, ConnectorSpec]
    defaults: Mapping[tuple[str, str], str]  # (kind, series) -> part number
    machining: Mapping[str, Mapping[str, object]] = field(default_factory=dict)

    def profile(self, part_number: str) -> ProfileSpec:
        key = str(part_number).strip()
        if key not in self.profiles:
            raise ValueError(
                f"unknown {self.vendor} profile {part_number!r}; "
                f"known: {', '.join(self.profiles)}"
            )
        return self.profiles[key]

    def slot_series(self, series: str) -> SlotSeries:
        if series not in self.series:
            raise ValueError(
                f"unknown {self.vendor} series {series!r}; known: {', '.join(self.series)}"
            )
        return self.series[series]

    def connector(self, part_number: str) -> ConnectorSpec:
        if part_number not in self.connectors:
            raise ValueError(
                f"unknown {self.vendor} part number {part_number!r}; "
                f"known: {', '.join(self.connectors)}"
            )
        return self.connectors[part_number]

    def default(self, kind: str, series: str) -> ConnectorSpec:
        """The catalog's default part for a connector role in a series."""
        key = (kind, series)
        if key not in self.defaults:
            have = sorted({k for k, s in self.defaults if s == series})
            raise ValueError(
                f"{self.vendor} catalog has no {kind!r} for the {series} series"
                f" (available: {', '.join(have) or 'none'})"
            )
        return self.connectors[self.defaults[key]]


MULTI_CELL_SECTION = (
    "Estimated: the hollows between cells are NOT drawn from the vendor's line "
    "drawing (not available to this build); they are parametric cavities sized "
    "so the modelled area matches the catalog area. Deflection uses the "
    "catalog Ix / Iy when listed, else this estimated section"
)


def mark_estimated_sections(
    profiles: dict[str, ProfileSpec], pitch: Mapping[str, float]
) -> dict[str, ProfileSpec]:
    """Add the ``section`` estimate note to every multi-cell profile."""
    from dataclasses import replace

    out = {}
    for pn, spec in profiles.items():
        cells = round(spec.width / pitch[spec.series]) * round(
            spec.height / pitch[spec.series]
        )
        if cells > 1 and spec.drawing is None and "section" not in spec.approximated:
            spec = replace(
                spec, approximated={**spec.approximated, "section": MULTI_CELL_SECTION}
            )
        out[pn] = spec
    return out


_CATALOGS: dict[str, Catalog] = {}


def register_catalog(catalog: Catalog) -> Catalog:
    """Add a vendor catalog (e.g. a Misumi or Bosch Rexroth data module)."""
    _CATALOGS[catalog.name] = catalog
    return catalog


def _load_builtins() -> None:
    # built-in catalogs register themselves on import
    from . import catalogs  # noqa: F401


def get_catalog(name: str = "8020") -> Catalog:
    if name not in _CATALOGS:
        _load_builtins()
    if name not in _CATALOGS:
        raise ValueError(
            f"unknown T-slot catalog {name!r}; known: {', '.join(_CATALOGS)}"
        )
    return _CATALOGS[name]


def catalog_names() -> list[str]:
    """Names of the registered catalogs (built-ins first)."""
    _load_builtins()
    return list(_CATALOGS)


def all_profiles() -> list[str]:
    """Profile part numbers of every registered catalog (they are unique
    across catalogs: non-80/20 catalogs prefix theirs, e.g. ``B20-2040``)."""
    _load_builtins()
    return [pn for cat in _CATALOGS.values() for pn in cat.profiles]


def all_connectors(kinds: tuple[str, ...] | None = None) -> list[str]:
    """Connector part numbers of every registered catalog, optionally only
    the ``kinds`` given (substring match: ``("tnut",)`` takes every T-nut)."""
    _load_builtins()
    return [
        pn
        for cat in _CATALOGS.values()
        for pn, spec in cat.connectors.items()
        if kinds is None or any(k in spec.kind for k in kinds)
    ]


def find_catalog(part_number: str, preferred: str | Catalog | None = None) -> Catalog:
    """The catalog listing ``part_number`` (a profile or a connector):
    ``preferred`` first, then every registered catalog."""
    _load_builtins()
    pn = str(part_number).strip()
    order: list[Catalog] = []
    if preferred is not None:
        order.append(
            get_catalog(preferred) if isinstance(preferred, str) else preferred
        )
    order += [c for c in _CATALOGS.values() if not any(c is o for o in order)]
    for cat in order:
        if pn in cat.profiles or pn in cat.connectors:
            return cat
    raise ValueError(
        f"unknown T-slot part number {part_number!r} in catalogs "
        f"{', '.join(c.name for c in order)}; profiles: {', '.join(all_profiles())}"
    )
