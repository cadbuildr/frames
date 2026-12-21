"""Connector Parts drawn from catalog rows: T-nuts, button-head screws,
anchor fasteners, inside-corner and gusseted brackets, joining plates and
end caps. Each carries its ``part_number``, ``kind`` and catalog ``spec``
(for the BOM) and anchors that mate onto the extrusion's slot anchors.

Local frames (mm):

- ``TNut``: origin at the slot opening on the extrusion face, +Z outward
  (the slot anchor's frame), +X along the slot; the body sits under the
  lips. Anchor ``seat`` = that frame — place a nut by putting ``seat`` on a
  slot anchor.
- ``Screw``: origin at the head's underside on the axis, +Z out of the
  clamped plate (head side), shank along -Z. Anchor ``seat``.
- ``CornerBracket``: origin at the bracket's outer corner; leg A on the
  through member's face along +X (plate z in [0, t]); leg B on the butting
  member's face along +Z (plate x in [0, t]); +Y across. Anchors
  ``face_a`` / ``face_b`` and ``hole_a_N`` / ``hole_b_N``.
- ``AnchorFastener``: origin on the butting member's axis at its end face,
  +X into the butting member, +Z towards its counterbored face.
- ``EndCap``: origin at the end-face centre, +X outward, profile u / v along
  +Y / +Z.
- Joining plates: lying in XY on z in [0, t], holes on the slot lines.
"""

from __future__ import annotations

from typing import ClassVar, Sequence

import numpy as np
from cadbuildr.foundation import (
    Axis,
    BoolParameter,
    Lathe,
    Line,
    Sphere,
    Circle,
    Extrusion,
    Frame,
    Part,
    Plane,
    Point,
    Rectangle,
    Sketch,
    StringParameter,
    make_anchor,
)
from cadbuildr.foundation.interfaces import (
    NutSeat,
    PlaneFace,
    ScrewHead,
    ScrewHole,
    TSlotNutSeat,
)
from cadbuildr.foundation.library import OneOf
from cadbuildr.frames._library import part  # ids frames.tslot:<Class>
from cadbuildr.frames.interfaces import (
    EndCap as EndCapInterface,
    GussetSeat,
    TSlotNut,
)
from cadbuildr.foundation.math_utils import rotation_matrix_to_quaternion

from .fastener_data import thread_data
from .catalog import (
    Catalog,
    ConnectorSpec,
    SlotSeries,
    all_connectors,
    catalog_names,
    find_catalog,
)

CATALOGS = catalog_names()

ZINC_BLACK = "#2b2e33"
BRACKET_COLOR = "#aeb4bb"
CAP_COLOR = "#1d1f22"

# T-nut / thread major diameters (mm) for the threads in the catalog.
THREAD_DIAMETER = {
    "1/4-20": 6.35,
    "5/16-18": 7.9375,
    "10-32": 4.826,
    "M4": 4.0,
    "M5": 5.0,
    "M6": 6.0,
    "M8": 8.0,
    "M12": 12.0,
}


def _unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


class _Solid(Part):
    """Part with small helpers to draw boxes / cylinders / prisms in its
    own coordinates."""

    def _plane(self, origin, x, z) -> Plane:
        x, z = _unit(x), _unit(z)
        y = np.cross(z, x)
        rot = np.array([x, y, z]).T
        self.n_planes = getattr(self, "n_planes", 0) + 1
        frame = Frame(
            top_frame=self.frame,
            name=StringParameter(value=f"p{self.n_planes}"),
            display=BoolParameter(value=False),
            position=[float(c) for c in origin],
            quaternion=[float(c) for c in rotation_matrix_to_quaternion(rot)],
        )
        return Plane(
            frame=frame,
            name=StringParameter(value=f"p{self.n_planes}"),
            display=BoolParameter(value=False),
        )

    def box(self, x0, x1, y0, y1, z0, z1, cut=False) -> None:
        sk = Sketch(self.xy())
        rect = Rectangle.from_center_and_sides(
            Point(sk, (x0 + x1) / 2, (y0 + y1) / 2), x1 - x0, y1 - y0
        )
        self.add_operation(Extrusion(rect, z1, start=z0, cut=cut))

    def cylinder(self, center, axis, radius, h0, h1, cut=False) -> None:
        """Cylinder of ``radius`` along ``axis`` from ``h0`` to ``h1``
        measured from ``center``."""
        axis = _unit(axis)
        trial = (
            np.array([1.0, 0.0, 0.0])
            if abs(axis[0]) < 0.9
            else np.array([0.0, 1.0, 0.0])
        )
        x = trial - axis * float(np.dot(trial, axis))
        sk = Sketch(self._plane(center, x, axis))
        self.add_operation(
            Extrusion(Circle(Point(sk, 0.0, 0.0), radius), h1, start=h0, cut=cut)
        )

    def lathe(self, points: Sequence[tuple[float, float]]) -> None:
        """Revolve a closed (r, z) profile about the local Z axis (the
        profile starts and ends on the axis)."""
        sk = Sketch(self.xz())
        sk.pencil.move_to(*points[0])
        for p in points[1:]:
            sk.pencil.line_to(*p)
        shape = sk.pencil.close()
        lo, hi = min(z for _, z in points), max(z for _, z in points)
        axis = Axis(Line(Point(sk, 0.0, lo), Point(sk, 0.0, hi)))
        self.add_operation(Lathe(shape, axis))

    def hex_socket(self, z_open: float, across_flats: float, depth: float, down=True):
        """Hex (Allen) socket centred on the Z axis, opening at ``z_open`` and
        going ``depth`` deep (towards -Z when ``down``)."""
        r = across_flats / np.sqrt(3)
        pts = [
            (r * np.cos(np.radians(60 * i)), r * np.sin(np.radians(60 * i)))
            for i in range(6)
        ]
        sk = Sketch(self.xy())
        sk.pencil.move_to(*pts[0])
        for p in pts[1:]:
            sk.pencil.line_to(*p)
        shape = sk.pencil.close()
        z0, z1 = (
            (z_open - depth, z_open + 1.0) if down else (z_open - 1.0, z_open + depth)
        )
        self.add_operation(Extrusion(shape, z1, start=z0, cut=True))

    def prism(
        self, origin, x, z, pts: Sequence[tuple[float, float]], h0, h1, cut=False
    ) -> None:
        sk = Sketch(self._plane(origin, x, z))
        pencil = sk.pencil
        pencil.move_to(*pts[0])
        for p in pts[1:]:
            pencil.line_to(*p)
        self.add_operation(Extrusion(pencil.close(), h1, start=h0, cut=cut))


class Connector(_Solid):
    """Base: a catalog connector Part (``spec`` = its catalog row)."""

    kind: ClassVar[str] = "connector"

    def __init__(self, spec: ConnectorSpec, name: str | None = None):
        super().__init__()
        self.spec = spec
        self.part_number = spec.part_number
        self.description = spec.description
        self.name = StringParameter(value=name or f"{spec.kind}_{spec.part_number}")

    @property
    def d(self):
        return self.spec.dims

    def named(self, name: str):
        """Rename the component (returns ``self``)."""
        self.name = StringParameter(value=name)
        return self


def thread_diameter(thread: str | None) -> float:
    if thread not in THREAD_DIAMETER:
        raise ValueError(f"unknown thread {thread!r}")
    return THREAD_DIAMETER[thread]


def connector_spec(
    part_number: str | ConnectorSpec,
    catalog: str | Catalog = "8020",
    kinds: tuple[str, ...] = (),
) -> tuple[ConnectorSpec, Catalog]:
    """The catalog row of ``part_number`` (any catalog; ``catalog`` first),
    checked to be one of ``kinds`` (substring match)."""
    if isinstance(part_number, ConnectorSpec):
        spec = part_number
        cat = find_catalog(spec.part_number, catalog)
    else:
        cat = find_catalog(str(part_number), catalog)
        spec = cat.connector(str(part_number))
    if kinds and not any(k in spec.kind for k in kinds):
        raise ValueError(
            f"{spec.part_number} is a {spec.kind}, not a {' / '.join(kinds)}"
        )
    return spec, cat


TNUTS = all_connectors(("tnut",))
SCREWS = all_connectors(("screw",))
BRACKETS = all_connectors(("corner_bracket", "gusset_bracket"))
ANCHORS = all_connectors(("anchor",))
END_FASTENERS = all_connectors(("end_fastener",))
END_CAPS = all_connectors(("end_cap",))
PLATES = all_connectors(("_plate",))


def _legacy_name(options: dict) -> str | None:
    unknown = set(options) - {"name", "gusset"}
    if unknown:
        raise TypeError(f"unexpected keyword argument(s) {sorted(unknown)}")
    return options.get("name")


@part(
    category="Fasteners/T-nuts",
    name="T-nut",
    standard="80/20 · 20 mm / 6 mm slot",
    description="Economy, standard, roll-in or drop-in T-nut by catalog part "
    "number; its TSlotNutSeat connects to a profile's TSlot of the same opening.",
)
class TNut(Connector):
    """Economy / standard / roll-in / drop-in T-nut sitting under the lips
    of its series' slot.

    Args:
        part_number: catalog part number ("3382", "40-1981", "B20-TNUT-M5"...).
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "tnut"

    def _body(self, spec, series, L, W, T) -> None:
        """Cross-section across the slot, extruded along it (X):

        - the body under the lips, ``W`` wide and ``T`` thick, its lower
          edges chamfered to the slot chamber's taper (so it seats on the
          tapered chamber walls);
        - a neck rising into the slot opening (0.2 mm clearance each side,
          0.2 mm below the face), the locating feature of standard / roll-in
          / drop-in nuts (economy nuts are flat bars: no neck);
        - roll-in nuts: the spring ball on top of the body beside the neck.

        Estimated: neck height, chamfer size (from the series' taper), the
        drop-in nut's twist-in rounding (drawn as the standard section) and
        the ball diameter (0.4 x T); the catalog lists only L, W, T.
        """
        lip = series.lip
        chamber = max(series.depth - series.lip, 1e-6)
        taper = (series.undercut - series.bottom) / 2 * min(T / chamber, 1.0)
        c = min(taper, W / 4, T / 2)
        top, bot = -lip, -lip - T
        pts = [
            (-W / 2, top),
            (-W / 2, bot + c),
            (-W / 2 + c, bot),
            (W / 2 - c, bot),
            (W / 2, bot + c),
            (W / 2, top),
        ]
        has_neck = not spec.kind.startswith("economy")
        if has_neck:
            n = series.opening / 2 - 0.2
            pts[-1:] = [(W / 2, top), (n, top), (n, -0.2), (-n, -0.2), (-n, top)]
        self.prism((-L / 2, 0, 0), (0, 1, 0), (1, 0, 0), pts, 0.0, L)
        if spec.kind.startswith("roll_in"):
            r = 0.2 * T
            y = (series.opening / 2 + W / 2) / 2
            sk = Sketch(self._plane((0, y, top), (1, 0, 0), (0, 0, 1)))
            self.add_operation(Sphere(Point(sk, 0.0, 0.0), r))
        self.has_neck = has_neck

    def __init__(
        self,
        part_number: OneOf[TNUTS] = "3382",
        catalog: OneOf[CATALOGS] = "8020",
        *legacy,
        **options,
    ):
        # legacy: TNut(spec, series, name=...) -- series is a SlotSeries
        series = catalog if isinstance(catalog, SlotSeries) else None
        cat_key = "8020" if series is not None else catalog
        spec, cat = connector_spec(part_number, cat_key, ("tnut",))
        super().__init__(spec, _legacy_name(options))
        series = series or cat.slot_series(spec.series)
        self.series = series
        L, W = self.d["length"], self.d["width"]
        T = self.d["thickness"] - self.d.get("boss", 0.0)
        lip = series.lip
        self._body(spec, series, L, W, T)
        # tapped hole: drawn at the tap-drill (minor) diameter, cosmetic thread
        td = thread_data(spec.thread)
        self.cylinder(
            (0, 0, 0), (0, 0, 1), td.tap_drill / 2, -lip - T - 1, 1.0, cut=True
        )
        self.thread_major = td.major
        # ``seat``: the slot opening frame (+Z out of the slot, +X along it);
        # its TSlotNutSeat connects to a profile's TSlot (planar: slide dx).
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
        self.add_interface(TSlotNutSeat(slot=round(series.opening, 2)), "seat")
        self.add_anchor(make_anchor("tslot_nut", (0.0, 0.0, 0.0)))
        self.add_interface(
            TSlotNut(
                slot=round(series.opening, 2),
                series=series.series,
                thread=spec.thread,
            ),
            "tslot_nut",
        )
        # ``thread``: the nut's top face under the lips, where a screw ends.
        self.add_anchor(make_anchor("thread", (0.0, 0.0, -lip)))
        self.add_interface(NutSeat(size=spec.thread), "thread")
        self.paint(ZINC_BLACK)


@part(
    category="Fasteners/Screws",
    name="Button head screw",
    standard="ISO 7380 / 80/20",
    description="Button head socket cap screw from the catalog (bracket and "
    "plate screws); ScrewHead interface.",
)
class Screw(Connector):
    """Button head socket cap screw (ISO 7380-1 / ASME B18.3 form): a
    spherical-cap head on a short cylindrical rim, hex socket, shank with a
    tip chamfer. The shank is drawn at the major diameter (cosmetic thread:
    no helix). Head diameter / height / length come from the catalog row,
    the socket from ``fastener_data``.

    Args:
        part_number: catalog part number ("3061", "3111", "B20-SCREW-M5x8"...).
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "screw"

    def __init__(
        self,
        part_number: OneOf[SCREWS] = "3061",
        catalog: OneOf[CATALOGS] = "8020",
        **options,
    ):
        spec, _ = connector_spec(part_number, catalog, ("screw",))
        super().__init__(spec, _legacy_name(options))
        hd, hh, L, dia = (
            self.d[k] for k in ("head_diameter", "head_height", "length", "diameter")
        )
        td = thread_data(spec.thread)
        if spec.kind == "cap_screw":
            # low head socket cap screw (DIN 7984): plain cylinder head with a
            # 0.1 d top chamfer, head up to hh, shank down to -L
            R, c = hd / 2, 0.1 * dia
            ch = min(0.1 * dia + 0.1, L / 4)
            self.lathe([(0.0, 0.0), (R, 0.0), (R, hh - c), (R - c, hh), (0.0, hh)])
            self.lathe(
                [
                    (0.0, -L),
                    (dia / 2 - ch, -L),
                    (dia / 2, -L + ch),
                    (dia / 2, 0.0),
                    (0.0, 0.0),
                ]
            )
            self.hex_socket(hh, td.cap_key, min(td.cap_key_depth, hh * 0.7))
        else:
            for pts in button_head_profile(hd, hh, dia, L):
                self.lathe(pts)
            self.hex_socket(hh, td.button_key, td.button_key_depth)
        # ``seat``: under the head (+Z = head side, shank along -Z).
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0)))
        under = make_anchor("under_head", (0.0, 0.0, 0.0), z_axis=(0, 0, -1))
        self.add_interface(ScrewHead(size=spec.thread, length=round(L, 3)), under)
        self.paint(ZINC_BLACK)


@part(
    category="Brackets/Corner",
    name="Inside corner bracket",
    standard="80/20 · 20 mm / 6 mm slot",
    description="Inside corner or gusseted bracket by catalog part number: "
    "PlaneFace legs that sit on profile slots, ScrewHole per hole.",
    featured=True,
)
class CornerBracket(Connector):
    """Inside corner bracket (a ``gusset_bracket`` part number draws the two
    side webs).

    Estimated: the heel fillet radius (= thickness), the end chamfers and
    the gusset web shape (0.8 x leg triangles); the catalog lists leg,
    width, thickness and the hole positions.

    Args:
        part_number: catalog part number ("4119", "4132", "B20-BRACKET-2020"...).
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "bracket"

    def __init__(
        self,
        part_number: OneOf[BRACKETS] = "4119",
        catalog: OneOf[CATALOGS] = "8020",
        **options,
    ):
        spec, _ = connector_spec(part_number, catalog, ("bracket",))
        super().__init__(spec, _legacy_name(options))
        gusset = options.get("gusset")
        if gusset is None:
            gusset = spec.kind.startswith("gusset")
        self.gusset = bool(gusset)
        leg, W, t, hole = (self.d[k] for k in ("leg", "width", "thickness", "hole"))
        # side profile (x along leg A, z along leg B) extruded across the
        # width: heel fillet of radius t inside the corner, 45-degree
        # chamfers (t / 2) on the outer leg ends
        self.prism(
            (0, 0, 0), (1, 0, 0), (0, -1, 0), bracket_profile(leg, t), -W / 2, W / 2
        )
        self.holes = tuple(self.d["holes"])
        size = spec.thread
        for i, h in enumerate(self.holes):
            self.cylinder((h, 0, 0), (0, 0, 1), hole / 2, -1.0, t + 1.0, cut=True)
            self.cylinder((0, 0, h), (1, 0, 0), hole / 2, -1.0, t + 1.0, cut=True)
            self.add_anchor(make_anchor(f"hole_a_{i}", (h, 0.0, t)))
            self.add_anchor(
                make_anchor(
                    f"hole_b_{i}", (t, 0.0, h), z_axis=(1, 0, 0), x_axis=(0, 0, 1)
                )
            )
            for name in (f"hole_a_{i}", f"hole_b_{i}"):
                self.add_interface(
                    ScrewHole(size=size, depth=round(t, 3)), name, group="holes"
                )
        if self.gusset:
            web = 0.8 * leg
            for side in (-1, 1):
                y0 = side * (W / 2 - t / 2)
                self.prism(
                    (0, y0, 0),
                    (1, 0, 0),
                    (0, -1, 0),
                    [(t, t), (web, t), (t, web)],
                    -t / 2,
                    t / 2,
                )
        self.add_anchor(make_anchor("face_a", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_anchor(make_anchor("face_b", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        # the legs' outer faces sit on profile faces (TSlot <-> PlaneFace)
        self.add_interface(PlaneFace(name="bracket_leg"), "face_a")
        self.add_interface(PlaneFace(name="bracket_leg"), "face_b")
        gusset_iface = GussetSeat(series=spec.series or None)
        self.add_anchor(make_anchor("gusset_a", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_anchor(make_anchor("gusset_b", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.add_interface(gusset_iface, "gusset_a")
        self.add_interface(gusset_iface, "gusset_b")
        self.paint(BRACKET_COLOR)


@part(
    category="Fasteners/Anchor fasteners",
    name="Anchor fastener",
    standard="80/20",
    description="Hidden anchor fastener (cam, screw, slide-in T-nut) for a "
    "butt joint; TSlotFrame(joints='anchor') places it and machines the counterbore.",
)
class AnchorFastener(Connector):
    """Anchor fastener assembly: the cam in the butting member's counterbore,
    the screw along that member's slot and out of its end, the slide-in
    T-nut in the through member's slot. Built for a butting member of the
    fastener's own series (``TSlotFrame`` fits it to the actual joint).

    Args:
        part_number: catalog part number ("3395", "3360").
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "anchor"

    def __init__(
        self,
        part_number: OneOf[ANCHORS] = "3395",
        catalog: OneOf[CATALOGS] = "8020",
        *legacy,
        **options,
    ):
        # legacy: AnchorFastener(spec, face, screw_offset, lip, name=...)
        if isinstance(catalog, (int, float)):
            if len(legacy) != 2:
                raise TypeError("AnchorFastener(spec, face, screw_offset, lip)")
            face, (screw_offset, lip) = float(catalog), legacy
            spec, _ = connector_spec(part_number, "8020", ("anchor",))
        else:
            spec, cat = connector_spec(part_number, catalog, ("anchor",))
            s = cat.slot_series(spec.series)
            face = s.pitch / 2
            screw_offset, lip = face - (s.lip + s.depth) / 2, s.lip
        super().__init__(spec, _legacy_name(options))
        self._build(face, screw_offset, lip)

    @classmethod
    def fitted(cls, spec, face, screw_offset, lip, name=None) -> "AnchorFastener":
        """An anchor fastener fitted to a joint (``face``: the butting
        member's half-size towards the counterbore, ``screw_offset`` from its
        axis, ``lip`` of the through member's slot)."""
        return cls(spec, face, screw_offset, lip, name=name)

    def _build(self, face: float, screw_offset: float, lip: float) -> None:
        d = self.d
        a = d["from_end"]
        cam_r = d["cam_diameter"] / 2 * 0.96
        self.cylinder((a, 0, face), (0, 0, -1), cam_r, 0.0, d["cam_height"])
        nut_t, nut_l, nut_w = d["nut_thickness"], d["nut_length"], d["nut_width"]
        tip = -(lip + nut_t)
        self.cylinder(
            (tip, 0, screw_offset), (1, 0, 0), d["screw_diameter"] / 2, 0.0, a - tip
        )
        self.box(
            tip,
            -lip,
            -nut_w / 2,
            nut_w / 2,
            screw_offset - nut_l / 2,
            screw_offset + nut_l / 2,
        )
        self.screw_offset = screw_offset
        self.add_anchor(make_anchor("end", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.add_anchor(
            make_anchor(
                "nut", (0.0, 0.0, screw_offset), z_axis=(1, 0, 0), x_axis=(0, 0, 1)
            )
        )
        self.paint(ZINC_BLACK)


@part(
    category="Fasteners/End fasteners",
    name="End fastener",
    standard="end tap + access hole",
    description="Socket head screw through an access hole across one member "
    "into the tapped end of another; TSlotFrame(joints='end_fastener') places "
    "it and lists the machining.",
)
class EndFastener(Connector):
    """End fastener: origin on the far face of the through member (the
    access hole), +Z towards the butting member; the head sits in the access
    hole (z in [0, head_height]), the shank runs on into the tapped end.
    Drawn as an ISO 4762 / ASME B18.3 socket head cap screw: chamfered head
    edge, hex socket, shank at the major diameter (cosmetic thread) with a
    tip chamfer.
    ``under_head``: ``ScrewHead``.

    Args:
        part_number: catalog part number ("EF-10", "EF-15", "EF-40", "B20-EF-M5").
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "end_fastener"

    def __init__(
        self,
        part_number: OneOf[END_FASTENERS] = "EF-10",
        catalog: OneOf[CATALOGS] = "8020",
        **options,
    ):
        spec, _ = connector_spec(part_number, catalog, ("end_fastener",))
        super().__init__(spec, _legacy_name(options))
        hd, hh, L, dia = (
            self.d[k] for k in ("head_diameter", "head_height", "length", "diameter")
        )
        td = thread_data(spec.thread)
        for pts in cap_screw_profile(hd, hh, dia, L):
            self.lathe(pts)
        self.hex_socket(0.0, td.cap_key, td.cap_key_depth, down=False)
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        under = make_anchor("under_head", (0.0, 0.0, hh))
        self.add_interface(ScrewHead(size=spec.thread, length=round(L, 3)), under)
        self.paint(ZINC_BLACK)


@part(
    category="Caps & feet/End caps",
    name="End cap",
    standard="80/20 · 20 mm / 6 mm slot",
    description="Push-in end cap for one profile; its PlaneFace seat connects "
    "to a profile end.",
)
class EndCap(Connector):
    """Push-in end cap covering the profile's end face: a plate with the
    profile's outer corner radius and one push-in plug per cell bore.

    Estimated: plug length (2.5 x cap thickness) and diameter (0.95 x
    bore); real caps use barbed plugs (drawn as plain cylinders).

    Args:
        part_number: catalog part number ("2015", "2030", "B20-ENDCAP-2020"...).
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "end_cap"

    def __init__(
        self,
        part_number: OneOf[END_CAPS] = "2015",
        catalog: OneOf[CATALOGS] = "8020",
        **options,
    ):
        spec, _ = connector_spec(part_number, catalog, ("end_cap",))
        super().__init__(spec, _legacy_name(options))
        W, H, t = self.d["width"], self.d["height"], self.d["thickness"]
        prof = _cap_profile(spec)
        r = prof.series.corner_radius if prof is not None else 0.0
        # cap plate: the profile's outer rectangle with its corner radius
        # (covering the slots), in the YZ plane, x in [0, t]
        self.prism((0, 0, 0), (0, 1, 0), (1, 0, 0), rounded_rect(W, H, r), 0.0, t)
        # push-in plugs into each cell's centre bore (x < 0, into the profile)
        if prof is not None:
            plug_r = prof.section.bore_radius * 0.95
            for u, v in prof.section.cell_centers():
                self.cylinder((0, u, v), (1, 0, 0), plug_r, -2.5 * t, 0.0)
        self.add_anchor(make_anchor("seat", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.add_interface(PlaneFace(name="end_cap"), "seat")
        self.add_anchor(make_anchor("end_cap", (0.0, 0.0, 0.0), z_axis=(-1, 0, 0)))
        self.add_interface(
            EndCapInterface(
                width=round(W, 3),
                height=round(H, 3),
                series=spec.series or None,
            ),
            "end_cap",
        )
        self.paint(CAP_COLOR)


@part(
    category="Brackets/Joining plates",
    name="Joining plate",
    standard="80/20",
    description="Straight, L or T joining plate with holes on the slot lines; "
    "PlaneFace back, ScrewHole per hole.",
)
class JoiningPlate(Connector):
    def _plate(self, outline, c: float, t: float) -> None:
        """The plate outline with its convex corners chamfered by ``c``."""
        self.prism((0, 0, 0), (1, 0, 0), (0, 0, 1), chamfer_polygon(outline, c), 0.0, t)

    """Straight strip, 90 degree "L" or "T" joining plate, in XY with the
    plate on z in [0, t]; holes on a ``pitch`` grid along each arm's
    centre line (the slot lines). Origin: the strip's first end / the L's
    outer corner / the T's crossing.

    Estimated: the corner chamfer (1/16 in, capped at W / 8); 80/20 lists
    the outline size, thickness, hole size and pitch.

    Args:
        part_number: catalog part number ("4117", "4151", "4140"...).
        catalog: catalog searched first.
    """

    kind: ClassVar[str] = "plate"

    def __init__(
        self,
        part_number: OneOf[PLATES] = "4151",
        catalog: OneOf[CATALOGS] = "8020",
        **options,
    ):
        spec, _ = connector_spec(part_number, catalog)
        super().__init__(spec, _legacy_name(options))
        L, W, t, hole, p = (
            self.d[k] for k in ("length", "width", "thickness", "hole", "pitch")
        )
        shape = spec.kind
        holes: list[tuple[float, float]] = []
        c = min(W / 8, 0.0625 * 25.4)  # corner chamfer
        if shape == "straight_plate":
            self._plate([(0, -W / 2), (L, -W / 2), (L, W / 2), (0, W / 2)], c, t)
            n = int(round(L / p))
            holes = [(p * (i + 0.5), 0.0) for i in range(n)]
        elif shape == "l_plate":
            self._plate([(0, 0), (L, 0), (L, W), (W, W), (W, L), (0, L)], c, t)
            n = int(round(L / p))
            holes = [(p * (i + 0.5), W / 2) for i in range(n)]
            holes += [(W / 2, p * (i + 0.5)) for i in range(1, n)]
        elif shape == "t_plate":
            self._plate(
                [
                    (-L / 2, -W / 2),
                    (L / 2, -W / 2),
                    (L / 2, W / 2),
                    (W / 2, W / 2),
                    (W / 2, L - W / 2),
                    (-W / 2, L - W / 2),
                    (-W / 2, W / 2),
                    (-L / 2, W / 2),
                ],
                c,
                t,
            )
            n = int(round(L / p))
            holes = [(p * (i + 0.5) - L / 2, 0.0) for i in range(n)]
            n_stem = int((L - W / 2) / p + 1e-9)
            holes += [(0.0, p * i) for i in range(1, n_stem + 1)]
        else:
            raise ValueError(f"{spec.part_number} is not a joining plate ({shape})")
        self.hole_positions = holes
        for i, (x, y) in enumerate(holes):
            self.cylinder((x, y, 0), (0, 0, 1), hole / 2, -1.0, t + 1.0, cut=True)
            self.add_anchor(make_anchor(f"hole_{i}", (x, y, t)))
            self.add_interface(
                ScrewHole(size=spec.thread, depth=round(t, 3)),
                f"hole_{i}",
                group="holes",
            )
        self.add_anchor(make_anchor("face", (0.0, 0.0, 0.0), z_axis=(0, 0, -1)))
        self.add_interface(PlaneFace(name="plate_back"), "face")
        self.paint(BRACKET_COLOR)


def bracket_profile(leg: float, t: float) -> list[tuple[float, float]]:
    """(x, z) side profile of an inside corner bracket: leg A along x, leg B
    along z, heel fillet radius t, end chamfers t / 2."""
    c, rf = t / 2, t
    arc = [
        (t + rf - rf * np.sin(a), t + rf - rf * np.cos(a))
        for a in np.linspace(0.0, np.pi / 2, 7)
    ]
    return [
        (0.0, 0.0),
        (leg, 0.0),
        (leg, t - c),
        (leg - c, t),
        *arc,
        (t, leg - c),
        (t - c, leg),
        (0.0, leg),
    ]


def rounded_rect(
    w: float, h: float, r: float, seg: int = 6
) -> list[tuple[float, float]]:
    """Centred w x h rectangle with corner radius r (polyline arcs)."""
    if r <= 0:
        return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    pts = []
    for cx, cy, a0 in (
        (w / 2 - r, -h / 2 + r, -90),
        (w / 2 - r, h / 2 - r, 0),
        (-w / 2 + r, h / 2 - r, 90),
        (-w / 2 + r, -h / 2 + r, 180),
    ):
        for i in range(seg + 1):
            a = np.radians(a0 + 90 * i / seg)
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return pts


def chamfer_polygon(pts, c: float) -> list[tuple[float, float]]:
    """Chamfer every convex corner of a CCW polygon by ``c``."""
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = (np.array(pts[(i + k) % n], dtype=float) for k in (-1, 0, 1))
        a, b = p0 - p1, p2 - p1
        if (b[0] * a[1] - b[1] * a[0]) > 1e-9 and c > 0:  # convex (left turn)
            out.append(tuple(p1 + a / np.linalg.norm(a) * c))
            out.append(tuple(p1 + b / np.linalg.norm(b) * c))
        else:
            out.append(tuple(p1))
    return [(float(x), float(y)) for x, y in out]


def _cap_profile(spec):
    """The profile an end cap row is for (its ``series`` field holds the
    profile part number), or None."""
    from .profile import as_profile

    try:
        return as_profile(spec.series)
    except ValueError:
        return None


def button_head_profile(hd, hh, d, L) -> list[tuple[float, float]]:
    """(head, shank) (r, z) lathe profiles of an ISO 7380 button head screw: under-head at
    z = 0, head up to ``hh``, shank down to -L. The dome is a spherical cap
    through the rim (15 % of the head height, ISO 7380 shows a short
    cylindrical rim) and the apex."""
    R, rim = hd / 2, 0.15 * hh
    h = hh - rim
    rs = (R * R + h * h) / (2 * h)  # sphere radius of the cap
    zc = hh - rs
    dome = []
    for i in range(1, 8):
        a = np.arcsin(R / rs) * (1 - i / 8)
        dome.append((rs * np.sin(a), zc + rs * np.cos(a)))
    ch = min(0.1 * d + 0.1, L / 4)  # tip chamfer ≈ one thread
    head = [(0.0, 0.0), (R, 0.0), (R, rim), *dome, (0.0, hh)]
    shank = [(0.0, -L), (d / 2 - ch, -L), (d / 2, -L + ch), (d / 2, 0.0), (0.0, 0.0)]
    # two lathes (head, shank) so each solid's bounds stay tight
    return head, shank


def cap_screw_profile(hd, hh, d, L) -> list[tuple[float, float]]:
    """(head, shank) (r, z) lathe profiles of an ISO 4762 socket head cap screw, head top at
    z = 0, head down to ``hh``, shank on to ``hh + L`` (+Z). Head top edge
    chamfered (ISO 4762 shows a 0.1 d chamfer), tip chamfer."""
    R, c = hd / 2, 0.1 * d
    ch = min(0.1 * d + 0.1, L / 4)
    head = [(0.0, 0.0), (R - c, 0.0), (R, c), (R, hh), (0.0, hh)]
    shank = [
        (0.0, hh),
        (d / 2, hh),
        (d / 2, hh + L - ch),
        (d / 2 - ch, hh + L),
        (0.0, hh + L),
    ]
    return head, shank


# Slack allowed when comparing a nut with a slot chamber measured on a traced
# vendor drawing (the trace is simplified to 0.1 mm and rescaled).
FIT_TOLERANCE = 0.2


def nut_fits(nut: ConnectorSpec, series: SlotSeries) -> list[str]:
    """Problems with a T-nut in a slot (empty when it fits). Works across
    catalogs: an item Line 8 nut checked against an 80/20 40-series chamber.
    ``dims["boss"]`` (the part of the nut's height that rides in the slot
    neck) is left out of the chamber depth check; ``dims["chamfer"]`` (per
    side, twist-in nuts) out of the width at mid-height."""
    problems = []
    W, T = nut.dims["width"], nut.dims["thickness"] - nut.dims.get("boss", 0.0)
    chamber = series.depth - series.lip
    tol = FIT_TOLERANCE
    if W > series.undercut + tol:
        problems.append(
            f"T-nut {nut.part_number} is {W:.2f} mm wide; the {series.series}-series "
            f"slot undercut is {series.undercut:.2f} mm"
        )
    if T > chamber + tol:
        problems.append(
            f"T-nut {nut.part_number} is {T:.2f} mm thick; the {series.series}-series "
            f"slot chamber is {chamber:.2f} mm deep"
        )
    else:
        # nut edges are chamfered: check the tapered chamber at mid-thickness
        frac = T / 2 / chamber
        width_at = series.undercut - (series.undercut - series.bottom) * frac
        if W - 2 * nut.dims.get("chamfer", 0.0) > width_at + tol:
            problems.append(
                f"T-nut {nut.part_number} ({W:.2f} mm) does not clear the tapered "
                f"chamber ({width_at:.2f} mm at its mid-thickness)"
            )
    return problems


def screw_fits(screw_diameter: float, series: SlotSeries) -> list[str]:
    if screw_diameter > series.opening + 1e-6:
        return [
            f"a {screw_diameter:.2f} mm screw does not pass the {series.series}-series "
            f"slot opening ({series.opening:.2f} mm)"
        ]
    return []


__all__ = [
    "AnchorFastener",
    "EndFastener",
    "connector_spec",
    "Connector",
    "CornerBracket",
    "EndCap",
    "JoiningPlate",
    "Screw",
    "TNut",
    "nut_fits",
    "screw_fits",
    "thread_diameter",
]
