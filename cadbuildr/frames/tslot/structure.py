"""Beam checks for T-slot members: second moments of area and deflection.

Engineering estimates, not a structural analysis: members are treated as
single Euler-Bernoulli beams of their cut length (simply supported, or a
cantilever), aluminium 6063-T5 (E = 68.9 GPa), self-weight ignored unless
you add it to the load. Catalog ``ix`` / ``iy`` are used when the catalog
lists them, otherwise the modelled section is integrated.

    tslot.deflection("1010", span=800, load=200)          # mm, centre load in N
    frame.deflection(3, load=200, case="uniform")        # one member, gravity load
    frame.problems(load=200)                                # + "deflection" problems
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from .section import TSlotSection

if TYPE_CHECKING:  # pragma: no cover
    from .profile import TSlotProfile

#: Young's modulus of 6063-T5 / 6005A aluminium, N/mm² (MPa).
E_ALUMINIUM = 68_900.0
#: Default allowed deflection: span / 360 (a common stiffness limit).
DEFAULT_LIMIT = 1.0 / 360.0
STANDARD_GRAVITY = 9.80665

LoadCase = Literal["center", "uniform", "cantilever"]
_FACTORS = {"center": 1 / 48, "uniform": 5 / 384, "cantilever": 1 / 3}


def _polygon_moments(pts) -> tuple[float, float, float, float, float]:
    """(area, Sx, Sy, Ixx about the origin = ∫y², Iyy = ∫x²) of a simple
    polygon (sign follows the winding)."""
    a = sx = sy = ixx = iyy = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        c = x0 * y1 - x1 * y0
        a += c
        sx += (x0 + x1) * c
        sy += (y0 + y1) * c
        ixx += (y0 * y0 + y0 * y1 + y1 * y1) * c
        iyy += (x0 * x0 + x0 * x1 + x1 * x1) * c
    return a / 2, sx / 6, sy / 6, ixx / 12, iyy / 12


def section_inertia(section: TSlotSection) -> tuple[float, float]:
    """(I_u, I_v) in mm⁴ of the modelled section about its centroid: ``I_u``
    about the u axis (bending under a load along v), ``I_v`` about v."""
    area = sy = sx = iu = iv = 0.0
    a, mx, my, ixx, iyy = _polygon_moments(section.outline)
    sign = 1.0 if a > 0 else -1.0
    area, sx, sy, iu, iv = (sign * v for v in (a, mx, my, ixx, iyy))
    for cavity in section.cavities():
        a, mx, my, ixx, iyy = _polygon_moments(cavity)
        s = 1.0 if a > 0 else -1.0
        area -= s * a
        sx -= s * mx
        sy -= s * my
        iu -= s * ixx
        iv -= s * iyy
    for u, v, r in section.bores():
        ab = math.pi * r * r
        ic = math.pi * r**4 / 4
        area -= ab
        sx -= ab * u
        sy -= ab * v
        iu -= ic + ab * v * v
        iv -= ic + ab * u * u
    cu, cv = sx / area, sy / area
    return iu - area * cv * cv, iv - area * cu * cu


def profile_inertia(profile: "TSlotProfile") -> tuple[float, float, bool]:
    """(I_u, I_v, from_catalog) for a profile, mm⁴."""
    spec = profile.spec
    if spec.ix is not None and spec.iy is not None:
        return float(spec.ix), float(spec.iy), True
    iu, iv = section_inertia(profile.section)
    return iu, iv, False


def beam_deflection(
    span: float, load: float, inertia: float, case: LoadCase = "center"
) -> float:
    """Maximum deflection (mm) of a beam of ``span`` mm under ``load`` N:
    ``"center"`` point load on a simply supported span, ``"uniform"``
    (``load`` = the total, spread evenly) or ``"cantilever"`` (point load at
    the free end)."""
    if case not in _FACTORS:
        raise ValueError(f"case must be one of {tuple(_FACTORS)}, got {case!r}")
    if span <= 0 or inertia <= 0:
        raise ValueError(f"span and inertia must be > 0 (got {span}, {inertia})")
    return _FACTORS[case] * load * span**3 / (E_ALUMINIUM * inertia)


def deflection(
    profile: "str | TSlotProfile",
    span: float,
    load: float,
    case: LoadCase = "center",
    axis: Literal["v", "u"] = "v",
) -> float:
    """Deflection (mm) of one profile of ``span`` mm under ``load`` N,
    loaded along its v axis (``axis="v"``: the profile's height direction)
    or u. ``tslot.deflection("1020", 1000, 300)``."""
    from .profile import as_profile

    prof = as_profile(profile)
    iu, iv, _ = profile_inertia(prof)
    return beam_deflection(span, load, iu if axis == "v" else iv, case)


def max_load(
    profile: "str | TSlotProfile",
    span: float,
    limit: float = DEFAULT_LIMIT,
    case: LoadCase = "center",
    axis: Literal["v", "u"] = "v",
) -> float:
    """Largest load (N) that keeps the deflection under ``span * limit``."""
    unit = deflection(profile, span, 1.0, case, axis)
    return span * limit / unit


@dataclass(frozen=True)
class MemberDeflection:
    """Result of ``TSlotFrame.deflection``."""

    member: int
    name: str
    span: float
    load: float
    case: str
    deflection: float
    allowed: float
    inertia: float
    from_catalog: bool

    @property
    def estimated(self) -> bool:
        """The inertia comes from the modelled (estimated) section."""
        return not self.from_catalog

    @property
    def ok(self) -> bool:
        return self.deflection <= self.allowed + 1e-9


def member_deflection(
    frame, member, load: float, case: LoadCase = "uniform", limit=DEFAULT_LIMIT
) -> MemberDeflection:
    """Gravity load (world -Z) on one member: its bending inertia is the one
    for the load's direction in the member's section (v up: I_u)."""
    idx = member if isinstance(member, int) else frame.members.index(member)
    m = frame.layout.members[idx]
    x, y, z = m.basis
    if abs(x[2]) > 1 - 1e-6:
        raise ValueError(
            f"{m.name} is vertical: a gravity load compresses it, it does not bend it"
        )
    iu, iv, cat = profile_inertia(m.profile)
    # share of the load across the section's v (local z) and u (local y)
    cz, cy = abs(z[2]), abs(y[2])
    norm = math.hypot(cz, cy) or 1.0
    inertia = 1.0 / ((cz / norm) ** 2 / iu + (cy / norm) ** 2 / iv)
    span = m.cut_length
    d = beam_deflection(span, load, inertia, case)
    return MemberDeflection(
        idx, m.name, span, load, case, d, span * limit, inertia, cat
    )


__all__ = [
    "DEFAULT_LIMIT",
    "E_ALUMINIUM",
    "MemberDeflection",
    "STANDARD_GRAVITY",
    "beam_deflection",
    "deflection",
    "max_load",
    "member_deflection",
    "profile_inertia",
    "section_inertia",
]
