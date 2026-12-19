"""Equipment skids: a welded steel base frame with lifting lugs and a drip tray.

:class:`SkidBase` is the structural base a process module (pumps, valves,
exchangers, piping) is built on and lifted by:

* a perimeter of main runners (channel / I section) and cross members at
  the stations the equipment needs, all flush on top: the top of steel
  (TOS) is z = 0, the skid spans x = 0..length, y = 0..width;
* four :class:`LiftingLug` plates welded on the runners near the corners;
* a :class:`DripTray` between the runners, below the cross members, with a
  drain outlet, sized by its capacity.

Outputs: ``cut_list()`` / ``weight()`` (members) plus lugs and tray in
``mass_kg()``, ``mounts()`` (where equipment sits on steel) and
:func:`lift_check` (lug and sling loads for a four-point lift).

Lug checks follow ASME BTH-1-2020 (design category B, Nd = 2.00):
tension across the pin hole (3-45), single-plane fracture beyond the hole
(3-49), double-plane shear (3-50) and bearing (3-53 style, Fp = 1.25 Fy);
the four-point lift takes 1.25 x the static share for skew and sling
tolerance (DNV-ST-N001 4-point lift on a rigid frame).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from cadbuildr.foundation import Assembly, Circle, Extrusion, Point, Sketch
from cadbuildr.foundation.checks import issue
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num, OneOf, assembly, part
from cadbuildr.foundation import make_anchor

from .frame import STEEL_COLOR, STEEL_DENSITY, Frame, _LocalPart
from .geometry import Line3D, polyline
from .sections import draw_loop
from .standards import profile_from_designation

__all__ = ["DripTray", "LiftCheck", "LiftingLug", "SkidBase", "lift_check"]

G = 9.81
FY = {"S235": 235.0, "S275": 275.0, "S355": 355.0, "A36": 250.0}
FU = {"S235": 360.0, "S275": 410.0, "S355": 470.0, "A36": 400.0}
ND = 2.0  # ASME BTH-1 design category B


@part(
    category="Plates/Lifting",
    name="Lifting lug (pad eye)",
    standard="ASME BTH-1 design category B",
    description="Flat-plate pad eye with a rounded crown and a shackle pin hole; welded upright on a beam flange.",
    example={"thickness": 20, "width": 120, "height": 140, "hole": 32},
)
class LiftingLug(_LocalPart):
    """Pad eye in the XZ plane: base on z = 0 (anchor ``base``, -Z), hole
    centre at ``height - width/2`` (anchor ``eye``, +Y through the hole).

    Args:
        thickness: plate thickness (mm).
        width: plate width (mm).
        height: base to crown (mm).
        hole: pin hole diameter (mm).
        grade: steel grade.
    """

    def __init__(
        self,
        thickness: Num(min=8, max=60, step=1, unit="mm") = 20.0,
        width: Num(min=60, max=400, step=5, unit="mm") = 120.0,
        height: Num(min=60, max=500, step=5, unit="mm") = 140.0,
        hole: Num(min=12, max=120, step=1, unit="mm") = 32.0,
        grade: OneOf[list(FY)] = "S355",
    ):
        super().__init__()
        t, w, h, d = map(float, (thickness, width, height, hole))
        R = w / 2
        hc = h - R
        if hc <= d / 2 + 5 or d >= w - 20:
            raise ValueError(f"LiftingLug: a {d:g} mm hole does not fit a {w:g} x {h:g} plate")
        pl = self._plane((0.0, -t / 2, 0.0), (1, 0, 0), (0, 1, 0), "lug")
        sk = Sketch(pl)
        n = 24
        loop = [(-R, 0.0), (R, 0.0)] + [
            (R * math.cos(math.pi * k / n), hc + R * math.sin(math.pi * k / n)) for k in range(n + 1)
        ] + [(-R, 0.0)]
        loop = loop[:-1]
        self.add_operation(Extrusion(draw_loop(sk, [(x, -z) for x, z in loop]), t))
        sk2 = Sketch(pl)
        self.add_operation(Extrusion(Circle(Point(sk2, 0.0, -hc), d / 2), t + 2, start=-1, cut=True))
        self.paint(STEEL_COLOR)
        self.t, self.w, self.h, self.d, self.R, self.hc, self.grade = t, w, h, d, R, hc, grade
        self.volume_mm3 = t * (w * hc + math.pi * R**2 / 2 - math.pi * d**2 / 4)
        base = self.add_anchor(make_anchor("base", (0.0, 0.0, 0.0), z_down=True))
        self.add_interface(PlaneFace(name="lug base"), base)
        self.add_anchor(make_anchor("eye", (0.0, 0.0, hc), z_axis=(0.0, 1.0, 0.0)))

    def mass_kg(self) -> float:
        return self.volume_mm3 * 1e-9 * STEEL_DENSITY

    def capacity_kN(self, pin: Optional[float] = None) -> Dict[str, float]:
        """Allowable vertical load (kN) per BTH-1 limit state (pin diameter
        ``pin``, default hole - 2 mm)."""
        fy, fu = FY[self.grade], FU[self.grade]
        dp = pin if pin is not None else self.d - 2.0
        be = min(self.w / 2 - self.d / 2, 4 * self.t, 0.6 * fu / fy * math.sqrt(self.d / (self.w / 2 - self.d / 2)) * (self.w / 2 - self.d / 2))
        a = self.R - self.d / 2  # material beyond the hole
        out = {
            "tension (3-45)": 2 * fu * self.t * be / (1.20 * ND) / 1e3,
            "fracture (3-49)": fu / (1.20 * ND) * (1.13 * (a + self.d / 2 / (1 + a / self.d))) * self.t / 1e3 if a > 0 else 0.0,
            "shear (3-50)": 0.70 * fu / (1.20 * ND) * 2 * (a + 0.5 * dp * (1 - math.cos(math.radians(55 * dp / self.d)))) * self.t / 1e3,
            "bearing": 1.25 * fy / ND * dp * self.t / 1e3,
        }
        return {k: round(v, 1) for k, v in out.items()}

    def __bom__(self) -> Dict[str, Any]:
        return {
            "designation": f"Lifting lug PL{self.t:g} {self.w:g}x{self.h:g}",
            "description": f"Lifting lug PL{self.t:g} {self.w:g}x{self.h:g}, hole {self.d:g}, {self.grade}",
            "quantity": 1,
            "material": self.grade,
            "mass_kg": round(self.mass_kg(), 2),
            "procurement": "make",
        }


@part(
    category="Plates/Trays",
    name="Drip tray",
    standard="",
    description="Welded plate tray with upstands and a drain outlet, sized by its capacity.",
    example={"length": 2400, "width": 1200, "depth": 60},
)
class DripTray(_LocalPart):
    """Tray floor on z = 0 spanning x = 0..length, y = 0..width, upstands
    ``depth`` high; drain outlet anchor ``drain`` at the low corner (-Z).

    Args:
        length, width: inside plan size (mm).
        depth: upstand height (mm).
        thickness: plate thickness (mm).
        drain: drain outlet diameter (mm).
    """

    def __init__(
        self,
        length: Num(min=200, max=12000, step=10, unit="mm") = 2400.0,
        width: Num(min=200, max=4000, step=10, unit="mm") = 1200.0,
        depth: Num(min=20, max=400, step=5, unit="mm") = 60.0,
        thickness: Num(min=2, max=12, step=0.5, unit="mm") = 4.0,
        drain: float = 33.4,
    ):
        super().__init__()
        L, W, D, t = map(float, (length, width, depth, thickness))
        pl = self._plane((0.0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), "floor")
        outer = [(-t, -t), (L + t, -t), (L + t, W + t), (-t, W + t)]
        inner = [(0.0, 0.0), (L, 0.0), (L, W), (0.0, W)]
        self.add_operation(Extrusion(draw_loop(Sketch(pl), outer), t, start=-t))
        pl2 = self._plane((0.0, 0.0, 0.0), (1, 0, 0), (0, 0, 1), "upstand")
        self.add_operation(Extrusion(draw_loop(Sketch(pl2), outer), D))
        self.add_operation(Extrusion(draw_loop(Sketch(pl2), inner), D + 1, cut=True))
        self.add_operation(Extrusion(Circle(Point(Sketch(pl), 60.0, 60.0), drain / 2), t + 2, start=-t - 1, cut=True))
        self.paint("#6e7b85")
        self.L, self.W, self.D, self.t, self.drain = L, W, D, t, drain
        self.volume_mm3 = (L + 2 * t) * (W + 2 * t) * t + 2 * (L + W + 2 * t) * t * D
        drain_a = self.add_anchor(make_anchor("drain", (60.0, 60.0, -t), z_down=True))
        self.add_interface(PlaneFace(name="tray drain"), drain_a)

    @property
    def capacity_l(self) -> float:
        return self.L * self.W * self.D * 1e-6

    def mass_kg(self) -> float:
        return self.volume_mm3 * 1e-9 * STEEL_DENSITY

    def __bom__(self) -> Dict[str, Any]:
        return {
            "designation": "Drip tray",
            "description": f"Drip tray {self.L:.0f}x{self.W:.0f}x{self.D:.0f}, PL{self.t:g}, {self.capacity_l:.0f} l",
            "quantity": 1,
            "material": "S235",
            "mass_kg": round(self.mass_kg(), 1),
            "procurement": "make",
        }


@dataclass
class LiftCheck:
    total_kg: float
    sling_angle_deg: float
    lug_load_kN: float
    sling_load_kN: float
    capacity_kN: Dict[str, float]

    @property
    def utilisation(self) -> float:
        return self.lug_load_kN / min(self.capacity_kN.values())


def lift_check(lug: LiftingLug, total_kg: float, sling_angle_deg: float = 60.0, skew: float = 1.25) -> LiftCheck:
    """Four-point lift: load per lug along the sling (kN), sling angle from
    horizontal, skew factor on the static share."""
    vert = total_kg * G / 4 * skew / 1e3
    sling = vert / math.sin(math.radians(sling_angle_deg))
    cap = lug.capacity_kN()
    return LiftCheck(total_kg, sling_angle_deg, round(sling, 2), round(sling, 2), cap)


@assembly(
    category="Frames/Skids",
    name="Skid base",
    standard="EN 10365 / ASTM A6 sections; ASME BTH-1 lugs",
    description="Welded equipment skid: perimeter runners, cross members at the equipment stations, four lifting lugs, drip tray; cut list, mass and lift check.",
    example={"length": 3600, "width": 1800, "section": "UPN160"},
)
class SkidBase(Assembly):
    """Skid base frame (see module doc for the frame).

    Args:
        length, width: outside plan size (mm).
        section: runner section designation (``UPN160``, ``IPE160``, ``W6x15``).
        cross_section: cross member section (default: the runner's).
        cross_at: x stations (mm) of cross members besides the two ends.
        lug: lug plate ``(thickness, width, height, hole)`` (mm).
        lug_inset: lug distance from the skid ends along x (mm).
        tray_depth: drip tray upstand (mm); 0 for no tray.
        design_mass_kg: mass the lift check uses (the whole module); 0 = the base alone.
        sling_angle_deg: sling angle from horizontal for the lift check.
    """

    def __init__(
        self,
        length: Num(min=600, max=12000, step=10, unit="mm") = 3600.0,
        width: Num(min=400, max=3500, step=10, unit="mm") = 1800.0,
        section: str = "UPN160",
        cross_section: Optional[str] = None,
        cross_at: Sequence[float] = (1200.0, 2400.0),
        lug: Sequence[float] = (20.0, 120.0, 140.0, 32.0),
        lug_inset: float = 300.0,
        tray_depth: float = 60.0,
        design_mass_kg: float = 0.0,
        sling_angle_deg: float = 60.0,
        grade: str = "S355",
    ):
        L, W = float(length), float(width)
        main = profile_from_designation(section)
        cross = profile_from_designation(cross_section or section)
        h = float(getattr(main, "height", None) or main.size[1])
        hc = float(getattr(cross, "height", None) or cross.size[1])
        b = float(getattr(main, "width", None) or main.size[0])
        self.L, self.W, self.h, self.section = L, W, h, section
        zc, zx = -h / 2, -hc / 2
        x0, x1, y0, y1 = b / 2, L - b / 2, b / 2, W - b / 2
        perim = polyline([(x0, y0, zc), (x1, y0, zc), (x1, y1, zc), (x0, y1, zc)], closed=True)
        xs = sorted(float(x) for x in cross_at)
        for x in xs:
            if not x0 + b < x < x1 - b:
                raise ValueError(f"SkidBase: cross member at x={x:g} is outside the runners ({x0 + b:g}..{x1 - b:g})")
        crosses = [Line3D((x, y0, zc), (x, y1, zc)) for x in xs]
        profiles = [main] * len(perim) + [cross] * len(crosses)
        self.structure = Frame(perim + crosses, profiles, corner="butt")
        self.ground(self.structure)
        self.cross_at = xs
        # lugs on the side runners' top flange, plate along x
        t, w, lh, d = (float(v) for v in lug)
        self.lugs: List[LiftingLug] = []
        for x in (lug_inset, L - lug_inset):
            for y in (y0, y1):
                lg = LiftingLug(t, w, lh, d, grade)
                self.ground(lg, at=(x, y, 0.0))
                self.lugs.append(lg)
        self.tray = None
        if tray_depth > 0:
            tl, tw = x1 - x0 - b, y1 - y0 - b
            tray = DripTray(tl, tw, tray_depth)
            self.ground(tray, at=(x0 + b / 2, y0 + b / 2, -h + 4.0))
            self.tray = tray
        self.design_mass_kg = float(design_mass_kg)
        self.sling_angle = float(sling_angle_deg)

    # -- outputs ------------------------------------------------------------ #
    def cut_list(self):
        return self.structure.cut_list()

    def cut_list_table(self) -> str:
        return self.structure.cut_list_table()

    def mass_kg(self) -> float:
        m = self.structure.weight()
        m += sum(lg.mass_kg() for lg in self.lugs)
        if self.tray is not None:
            m += self.tray.mass_kg()
        return m

    def mounts(self) -> Dict[str, Tuple[float, float, float]]:
        """Top-of-steel points over every cross member at mid-width."""
        return {f"cross_{i}": (x, self.W / 2, 0.0) for i, x in enumerate(self.cross_at)}

    def lift(self) -> LiftCheck:
        total = self.design_mass_kg or self.mass_kg()
        return lift_check(self.lugs[0], total, self.sling_angle)

    def bom_parts(self) -> List[Any]:
        return list(self.lugs) + ([self.tray] if self.tray is not None else [])

    def __checks__(self):
        out = []
        lc = self.lift()
        if lc.utilisation > 1.0:
            out.append(issue("error", "skid.lifting_lug", f"lug load {lc.lug_load_kN:.1f} kN > capacity {min(lc.capacity_kN.values()):.1f} kN (ASME BTH-1 cat. B)", fix="thicker or wider lugs"))
        if self.sling_angle < 45:
            out.append(issue("warning", "skid.sling_angle", f"sling angle {self.sling_angle:.0f} deg < 45 deg; use a spreader"))
        return out
