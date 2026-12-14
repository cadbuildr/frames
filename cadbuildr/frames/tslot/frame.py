"""``TSlotFrame``: a ``cadbuildr.frames`` frame of T-slot extrusions with
butt joints, catalog connectors, end caps, a bill of materials and checks."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import Optional, Sequence

from cadbuildr.foundation import (
    Extrusion,
    Point,
    Rectangle,
    RigidJoint,
    Sketch,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.interfaces import PlaneFace
from cadbuildr.foundation.library import Num
from cadbuildr.frames._library import part as library_part  # ids frames.tslot:<Class>
from cadbuildr.frames import Frame
from cadbuildr.frames.geometry import Segment

from .bom import BomRow, bom_csv, bom_rows, cut_list_csv, format_bom, quote
from .catalog import Catalog, get_catalog
from .connectors import Connector, _Solid, nut_fits, screw_fits, thread_diameter
from .joints import JointType, TSlotJoints
from .structure import DEFAULT_LIMIT, MemberDeflection, member_deflection
from .profile import ALUMINIUM_COLOR, TSlotProfile, as_profile, slot_anchor

PANEL_COLOR = "#e9ecef"
# Default panel: 1/4 in (6.35 mm) sheet.
DEFAULT_PANEL_THICKNESS = 6.35
PANEL_FACES = ("top", "bottom", "front", "back", "left", "right")


@dataclass(frozen=True)
class Problem:
    """One finding of ``TSlotFrame.problems()``."""

    kind: str  # length | fit | interference | catalog | deflection
    message: str

    def __str__(self) -> str:
        return f"[{self.kind}] {self.message}"


class FrameCheckError(ValueError):
    def __init__(self, problems: Sequence[Problem]):
        self.problems = list(problems)
        super().__init__("\n".join(str(p) for p in self.problems))


ERROR_KINDS = ("length", "fit", "interference")


def problem_issue(p: "Problem") -> dict:
    """A :class:`Problem` as a foundation check issue."""
    return {
        "severity": "error" if p.kind in ERROR_KINDS else "warning",
        "code": f"tslot.{p.kind}",
        "message": p.message,
    }


@library_part(
    category="Panels/Sheets",
    name="Panel",
    description="A rectangular sheet cut to size (acrylic, polycarbonate, "
    "HDPE, aluminium composite); its PlaneFace back sits on profile slots.",
    configurations={
        "1/4 in sheet 600 x 400": {"width": 600, "depth": 400, "thickness": 6.35},
        "6 mm sheet 500 x 500": {"width": 500, "depth": 500, "thickness": 6.0},
    },
)
class Panel(_Solid):
    """A rectangular sheet (``width`` x ``depth`` x ``thickness``), cut to
    size; local XY plane, z in [0, thickness]. Anchors / interfaces:
    ``back`` (z = 0, +Z out of the back: ``PlaneFace``), ``front``
    (z = thickness).

    Args:
        width: size along X, mm.
        depth: size along Y, mm.
        thickness: sheet thickness, mm.
    """

    def __init__(
        self,
        width: Num(min=10, max=3000) = 600.0,
        depth: Num(min=10, max=3000) = 400.0,
        thickness: Num(min=0.5, max=50, step=0.5) = DEFAULT_PANEL_THICKNESS,
        *legacy,
        **options,
    ):
        super().__init__()
        name = legacy[0] if legacy else options.pop("name", None)
        if options:
            raise TypeError(f"unexpected keyword argument(s) {sorted(options)}")
        if min(width, depth, thickness) <= 0:
            raise ValueError(
                f"panel sizes must be > 0, got {width} x {depth} x {thickness}"
            )
        self.name = StringParameter(value=name or "panel")
        self.size = (width, depth, thickness)
        self.part_number = None
        self.description = (
            f"panel {width:.1f} x {depth:.1f} x {thickness:.2f} mm, cut to size"
        )
        sk = Sketch(self.xy())
        rect = Rectangle.from_center_and_sides(Point(sk, 0.0, 0.0), width, depth)
        self.add_operation(Extrusion(rect, thickness))
        self.add_anchor(make_anchor("back", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_anchor(make_anchor("front", (0.0, 0.0, thickness)))
        self.add_interface(PlaneFace(name="panel"), "back")
        self.paint(PANEL_COLOR)


class TSlotFrame(Frame):
    """A T-slot frame on any skeleton.

    ``TSlotFrame(skeleton, profile="1010", joints="anchor")``

    - ``skeleton``: ``cadbuildr.frames`` segments (``box_edges``,
      ``rectangle``, ``polyline``, ``Line3D``…), on the profiles' centre
      lines. Straight members only.
    - ``profile``: catalog part number (``"1010"``, ``"1515"``,
      ``"40-4040"``…), a ``TSlotProfile``, or one per segment.
    - ``joints``: ``"anchor"`` (default), ``"corner_bracket"``, ``"gusset"``
      or ``None``. Members are cut square (butt joints): vertical members run
      through, the others are trimmed to their faces.
    - ``end_caps``: catalog end caps on every exposed profile end.

    ``frame.bom()`` / ``bom_table()`` list what to order; ``frame.problems()``
    reports members too short for their connectors, nuts that do not fit
    their slots and colliding hardware.
    """

    def __init__(
        self,
        skeleton: Sequence[Segment],
        profile: str | TSlotProfile | Sequence[str | TSlotProfile] = "1010",
        joints: Optional[JointType] = "anchor",
        end_caps: bool = True,
        catalog: str | Catalog | None = None,
        up: Sequence[float] | None = None,
        _skip_caps_at: Sequence[str] = (),
    ):
        # catalog=None: the catalog listing the profile(s) ("8020" first)
        given = catalog if catalog is not None else "8020"
        cat = get_catalog(given) if isinstance(given, str) else given
        segments = list(skeleton)
        if isinstance(profile, (list, tuple)):
            profiles = [as_profile(p, cat) for p in profile]
            found = {id(p.catalog): p.catalog for p in profiles}
        else:
            profiles = as_profile(profile, cat)
            found = {id(profiles.catalog): profiles.catalog}
        if len(found) == 1:  # the hardware comes from the profiles' catalog
            cat = next(iter(found.values()))
        else:
            raise ValueError(
                "a TSlotFrame takes profiles of one catalog; got "
                + ", ".join(c.name for c in found.values())
            )
        rule = TSlotJoints(joints, end_caps, cat, skip_caps_at=_skip_caps_at)
        super().__init__(
            segments,
            profiles,
            corner="butt",
            up=up,
            connector=rule,
            color=ALUMINIUM_COLOR,
        )
        self.catalog = cat
        self.joint_rule = rule
        self.joint_type = joints
        self.panels: list[Panel] = []
        # (accessory, member index, thread it must match)
        self.accessories: list[tuple[Connector, int, str]] = []

    # ---------------------------------------------------------------- API
    def slot_anchor(self, member, slot: str, at: float, name: str | None = None):
        """Anchor on ``slot`` of ``member`` (a FrameMember or its index) ``at``
        mm from its ``end_a``."""
        part = self.members[member] if isinstance(member, int) else member
        return slot_anchor(part, slot, at, name)

    def slot_facing(self, member, direction, near=None) -> str:
        """Name of ``member``'s slot whose face points along world
        ``direction`` (e.g. ``(0, -1, 0)`` = the front). With several slots
        on that face, the one closest to world point ``near`` (default: the
        first)."""
        idx = member if isinstance(member, int) else self.members.index(member)
        m = self.layout.members[idx]
        _, y, z = m.basis
        d = [float(c) for c in direction]
        best = []
        for s in m.profile.slots:
            nu, nv = s.normal
            n = [y[i] * nu + z[i] * nv for i in range(3)]
            if sum(n[i] * d[i] for i in range(3)) > 1 - 1e-6:
                u, v = s.center
                p = [m.origin[i] + y[i] * u + z[i] * v for i in range(3)]
                dist = 0.0
                if near is not None:
                    dist = sum((p[i] - near[i]) ** 2 for i in range(3))
                best.append((dist, s.name))
        if not best:
            raise ValueError(
                f"{m.name} has no slot facing {tuple(d)} "
                f"(slots: {', '.join(s.name for s in m.profile.slots)})"
            )
        return min(best)[1]

    def slot_anchor_at(self, member, slot: str, point, name: str | None = None):
        """Anchor on ``slot`` of ``member`` level with world ``point`` (its
        projection on the member axis)."""
        idx = member if isinstance(member, int) else self.members.index(member)
        m = self.layout.members[idx]
        x = m.basis[0]
        along = sum((point[i] - m.origin[i]) * x[i] for i in range(3))
        at = along + m.start.extension  # slot anchors start at the material
        if not -1e-6 <= at <= m.cut_length + 1e-6:
            raise ValueError(
                f"{point} is off {m.name} ({m.cut_length:.1f} mm long, at={at:.1f})"
            )
        return self.slot_anchor(idx, slot, at, name)

    def bounds(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """World bounding box of the extrusions (mm)."""
        lo = [float("inf")] * 3
        hi = [float("-inf")] * 3
        for m in self.layout.members:
            x, y, z = m.basis
            w, h = m.profile.size
            x0, x1 = -m.start.extension, m.centerline_length + m.end.extension
            for a in (x0, x1):
                for su in (-1, 1):
                    for sv in (-1, 1):
                        p = [
                            m.origin[i]
                            + x[i] * a
                            + y[i] * su * w / 2
                            + z[i] * sv * h / 2
                            for i in range(3)
                        ]
                        lo = [min(lo[i], p[i]) for i in range(3)]
                        hi = [max(hi[i], p[i]) for i in range(3)]
        return tuple(lo), tuple(hi)  # type: ignore[return-value]

    def add_panel(
        self, face: str = "top", thickness: float = DEFAULT_PANEL_THICKNESS
    ) -> Panel:
        """A sheet panel covering one outer face of the frame's bounding box
        (``top``, ``bottom``, ``front`` (-Y), ``back`` (+Y), ``left`` (-X),
        ``right`` (+X)), sitting on the outside of the extrusions."""
        if face not in PANEL_FACES:
            raise ValueError(f"face must be one of {PANEL_FACES}, got {face!r}")
        (x0, y0, z0), (x1, y1, z1) = self.bounds()
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        specs = {
            "top": (x1 - x0, y1 - y0, (cx, cy, z1), X, Y, Z),
            "bottom": (x1 - x0, y1 - y0, (cx, cy, z0), X, (0, -1, 0), (0, 0, -1)),
            "front": (x1 - x0, z1 - z0, (cx, y0, cz), X, Z, (0, -1, 0)),
            "back": (x1 - x0, z1 - z0, (cx, y1, cz), (-1, 0, 0), Z, Y),
            "left": (y1 - y0, z1 - z0, (x0, cy, cz), (0, -1, 0), Z, (-1, 0, 0)),
            "right": (y1 - y0, z1 - z0, (x1, cy, cz), Y, Z, X),
        }
        w, d, origin, ax, ay, az = specs[face]
        n = sum(1 for p in self.panels if p.face == face)
        name = f"panel_{face}" + (f"_{n}" if n else "")
        panel = Panel(w, d, thickness, name=name)
        panel.face = face
        # placed by anchors: a frame anchor on the face (+Z outward), the
        # panel's back face-to-face on it
        self.add_anchor(make_anchor(f"face_{name}", origin, z_axis=az, x_axis=ax))
        self.panels.append(panel)
        self.add_joint(
            RigidJoint(
                parent_anchor=self.anchor(f"face_{name}"),
                child_anchor=panel.anchor("back"),
            )
        )
        return panel

    # ---------------------------------------------------------------- BOM
    def hardware(self) -> list[Connector]:
        placed = [c for c in self.connectors if isinstance(c, Connector)]
        return placed + [a for a, _, _ in self.accessories]

    # -------------------------------------------------------- accessories
    def downward_ends(self) -> list[tuple[int, str]]:
        """``(member index, "end_a" | "end_b")`` of every vertical member end
        facing world -Z at the frame's lowest level (the feet positions)."""
        out = []
        lo = self.bounds()[0][2]
        for i, m in enumerate(self.layout.members):
            x = m.basis[0]
            if abs(abs(x[2]) - 1.0) > 1e-6:
                continue
            for which, a in (
                ("end_a", -m.start.extension),
                ("end_b", m.centerline_length + m.end.extension),
            ):
                z = m.origin[2] + x[2] * a
                outward = -x[2] if which == "end_a" else x[2]
                if outward < 0 and abs(z - lo) < 1e-6:
                    out.append((i, which))
        return out

    def add_feet(self, kind: str = "leveling", wheel: str = "75") -> list[Connector]:
        """A leveling foot (``kind="leveling"``) or a swivel caster
        (``"caster"``, ``wheel`` mm) in the tapped end of every downward
        member end, threaded to the profile's series. Each is placed by a
        rigid joint on the member's end anchor (face to face)."""
        from .accessories import foot

        added = []
        for idx, which in self.downward_ends():
            member = self.members[idx]
            thread = member.tslot_profile.series.thread
            f = foot(kind, thread, wheel)
            f.named(f"{kind}_{len(self.accessories) + 1}")
            self.add_joint(
                RigidJoint(
                    parent_anchor=member.anchor(which), child_anchor=f.anchor("mount")
                )
            )
            self.accessories.append((f, idx, thread))
            added.append(f)
        if not added:
            raise ValueError("no downward vertical member ends to put feet on")
        return added

    @property
    def foot_height(self) -> float:
        """Height the feet add under the frame (0 without feet)."""
        return max(
            (getattr(a, "height", 0.0) for a, _, _ in self.accessories), default=0.0
        )

    def bom(self) -> list[BomRow]:
        """Bill of materials: extrusions (cut lengths), connectors by part
        number, machining operations, panels."""
        return bom_rows(self)

    def bom_table(self) -> str:
        """The BOM as a plain-text table with totals."""
        return format_bom(self)

    def bom_csv(self) -> str:
        """The BOM as CSV (item, category, part number, description, qty,
        cut length mm, weight kg): paste into a spreadsheet / order form."""
        return bom_csv(self)

    def stock_plan(
        self, stock: float | None = None, kerf: float = 3.0, trim: float = 0.0
    ):
        """Nest the cut members into stock bars per profile (first-fit
        decreasing, ``kerf`` mm per cut, ``trim`` squared off each bar;
        ``stock`` defaults to the catalog's bar: 242 in / 6.050 m for 80/20,
        6070 mm Bosch, 6000 mm item). Returns a ``CutPlan`` (``bars``,
        ``n_bars``, ``offcut``, ``utilization``, ``table()``, ``csv()``)."""
        from .cutting import frame_stock_plan

        return frame_stock_plan(self, stock, kerf, trim)

    def cut_list_csv(self) -> str:
        """Saw list as CSV: profile, cut length (mm and in), qty, machining
        per piece."""
        return cut_list_csv(self)

    def quote(
        self,
        prices: dict | None = None,
        cut_fee: float = 0.0,
        currency: str = "USD",
    ):
        """A cost estimate from YOUR price list (the library ships no
        prices): ``prices`` maps a part number to a unit price (connectors,
        panels by description) or, for extrusions, a price per metre;
        ``cut_fee`` per cut piece. Returns a ``Quote`` (``lines``,
        ``total``, ``missing`` part numbers, ``table()``)."""
        return quote(self, prices or {}, cut_fee, currency)

    # -------------------------------------------------------------- checks
    def __checks__(self):
        """foundation's check hook: this frame's :meth:`problems` as check
        issues (``tslot.length`` / ``fit`` / ``interference`` are errors,
        ``tslot.catalog`` / ``deflection`` warnings). ``frame.check()`` (and
        the viewer's Check panel) adds foundation's interface checks."""
        try:
            found = self.problems()
        except Exception:  # noqa: BLE001 - re-parented frame: use the build-time result
            found = list(getattr(self, "_problems_cache", None) or [])
        return [problem_issue(p) for p in found]

    def problems(
        self,
        exact: bool = False,
        strict: bool = False,
        load: float | dict | None = None,
        case: str = "uniform",
        limit: float = DEFAULT_LIMIT,
    ) -> list[Problem]:
        """Validate the frame:

        - members too short for their connectors (counterbores / bracket legs
          from both ends overlapping, a bracket leg longer than the member);
        - T-nuts / screws that do not fit the slot series they sit in;
        - colliding hardware: ``foundation.check_interference`` on the
          frame (bounding boxes, ``exact=True``: real solids via the kernel)
          with each joint's own parts allowed to touch;
        - catalog gaps (e.g. no end cap listed for a profile);
        - with ``load`` (N on every horizontal member, or ``{member index:
          N}``): members deflecting more than ``span * limit`` (default
          span / 360) under that gravity load (``case``: ``"uniform"``,
          ``"center"`` or ``"cantilever"``), see :meth:`deflection`.

        Returns the problems (empty = OK); ``strict=True`` raises
        ``FrameCheckError`` instead. (``frame.check()`` is foundation's
        check: interface issues plus these, through ``__checks__``.)
        """
        problems: list[Problem] = []
        rule = self.joint_rule
        needs: dict[int, list[tuple[float, str]]] = {}
        for rec in rule.records:
            for idx, length, why in rec.needs:
                needs.setdefault(idx, []).append((length, why))
        for idx, items in needs.items():
            m = self.layout.members[idx]
            for length, why in items:
                if length < 0:
                    problems.append(Problem("length", why))
            total = sum(length for length, _ in items if length > 0)
            if total > m.cut_length + 1e-6:
                problems.append(
                    Problem(
                        "length",
                        f"{m.name} ({m.profile.designation}, {m.cut_length:.1f} mm) is too "
                        f"short for its connectors: they need {total:.1f} mm "
                        f"({'; '.join(w for _, w in items)})",
                    )
                )
        seen = set()
        for c in self.hardware():
            if c.part_number in seen or c.kind not in ("tnut", "screw"):
                continue
            seen.add(c.part_number)
            series = self.catalog.slot_series(c.spec.series)
            if c.kind == "tnut":
                msgs = nut_fits(c.spec, series)
            else:
                msgs = screw_fits(thread_diameter(c.spec.thread), series)
            problems += [Problem("fit", msg) for msg in msgs]
        for acc, idx, _ in self.accessories:
            want = self.layout.members[idx].profile.series.thread
            got = getattr(acc, "thread", None)
            if got is not None and got != want:
                problems.append(
                    Problem(
                        "fit",
                        f"{acc.name.value} ({acc.part_number}) has a {got} stem; "
                        f"{self.layout.members[idx].name} is tapped {want}",
                    )
                )
        problems += self._interference(exact)
        problems += [Problem("catalog", n) for n in rule.notes]
        if load is not None:
            problems += self._deflection_problems(load, case, limit)
        # de-duplicate, keep order
        unique = list(OrderedDict((str(p), p) for p in problems).values())
        if not exact and load is None and limit == DEFAULT_LIMIT:
            self._problems_cache = list(unique)
        if strict and unique:
            raise FrameCheckError(unique)
        return unique

    def deflection(
        self, member, load: float, case: str = "uniform", limit: float = DEFAULT_LIMIT
    ) -> MemberDeflection:
        """Deflection of one horizontal member under a gravity ``load`` (N;
        ``case``: ``"uniform"`` = spread along it, ``"center"`` point load,
        ``"cantilever"`` end load), as a simply supported beam of its cut
        length. ``result.ok`` compares it with ``span * limit``."""
        return member_deflection(self, member, load, case, limit)

    def horizontal_members(self) -> list[int]:
        return [
            i
            for i, m in enumerate(self.layout.members)
            if abs(m.basis[0][2]) < 1 - 1e-6
        ]

    def _deflection_problems(self, load, case, limit) -> list[Problem]:
        loads = (
            {int(k): float(v) for k, v in load.items()}
            if isinstance(load, dict)
            else {i: float(load) for i in self.horizontal_members()}
        )
        out = []
        for idx, n in loads.items():
            r = self.deflection(idx, n, case, limit)
            if not r.ok:
                prof = self.layout.members[idx].profile.part_number
                out.append(
                    Problem(
                        "deflection",
                        f"{r.name} ({prof}, {r.span:.0f} mm) deflects {r.deflection:.2f} mm "
                        f"under {n:g} N ({case}); allowed {r.allowed:.2f} mm "
                        f"(span x {limit:.4g}): use a taller profile or add a support"
                        + (" [estimated section inertia]" if r.estimated else ""),
                    )
                )
        return out

    def _interference(self, exact: bool) -> list[Problem]:
        from cadbuildr.foundation.interference import check_interference

        rule = self.joint_rule
        allow: list = []
        # every connector may touch the members it joins (it sits in their
        # slots / counterbores) and the other parts of its own joint
        for rec in rule.records:
            members = [
                self.members[i] for i in (rec.through, rec.butting) if i is not None
            ]
            for c in rec.components:
                allow += [(c, m) for m in members]
            for i, a in enumerate(rec.components):
                for b in rec.components[i + 1 :]:
                    allow.append((a, b))
        # feet / casters sit in their member's tapped end
        for acc, idx, _ in self.accessories:
            allow.append((acc, self.members[idx]))
        # members meet at butt joints (touching faces) and T-slot hardware
        # always sits inside a member's bounding box, so in box mode only
        # hardware-vs-hardware and panel overlaps are meaningful
        if not exact:
            # T-nuts / screws of different bracket joints in one member sit
            # in different slots (a corner's brackets land on different
            # faces); their boxes may overlap in the core, the solids do not
            # (``exact=True`` checks the solids)
            by_member: dict[int, list] = {}
            for rec in rule.records:
                if "bracket" not in rec.kind and rec.kind != "gusset":
                    continue
                nuts = [
                    c
                    for c in rec.components
                    if getattr(c, "kind", "") in ("tnut", "screw")
                ]
                by_member.setdefault(rec.through, []).append(nuts)
            for groups in by_member.values():
                for i, ga in enumerate(groups):
                    for gb in groups[i + 1 :]:
                        allow += [(a, b) for a in ga for b in gb]
            for i, a in enumerate(self.members):
                for b in self.members[i + 1 :]:
                    allow.append((a, b))
                for c in self.hardware():
                    allow.append((a, c))
        found = check_interference(
            self, allow=allow, exact=exact, include_unknown=False
        )
        out = []
        for r in found:
            out.append(Problem("interference", str(r)))
        return out
