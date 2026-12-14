"""cadbuildr.frames.tslot: catalog, sections, connectors, frames, one-liners, BOM,
checks."""

import math

import numpy as np
import pytest
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.frames import Line3D, rectangle

from cadbuildr.frames import tslot
from cadbuildr.frames.tslot.catalog import INCH, get_catalog
from cadbuildr.frames.tslot.connectors import (
    AnchorFastener,
    CornerBracket,
    Screw,
    TNut,
    nut_fits,
)
from cadbuildr.frames.tslot.section import TSlotSection, polygon_area

CAT = get_catalog("8020")
ALL_PROFILES = list(CAT.profiles)
ALUMINIUM_DENSITY = 2700.0  # kg/m3
DAG_PROFILES = {
    next(pn for pn in ALL_PROFILES if CAT.profile(pn).series == s) for s in CAT.series
} | {"1020", "40-8080-Lite"}


def lengths(frame):
    return sorted(round(r.length, 1) for r in frame.cut_list() for _ in range(r.count))


def by_pn(frame):
    out = {}
    for r in frame.bom():
        if r.part_number:
            out[r.part_number] = out.get(r.part_number, 0) + r.qty
    return out


# ------------------------------------------------------------------ catalog


def test_catalog_has_the_promised_profiles():
    assert set(ALL_PROFILES) == {
        "1010",
        "1020",
        "1030",
        "2020",
        "1515",
        "1530",
        "1545",
        "3030",
        "20-2020",
        "20-2040",
        "25-2525",
        "30-3030",
        "40-4040",
        "45-4545",
        # light and multi-cell (Nov-27 wave)
        "1515-Lite",
        "1530-Lite",
        "30-3060",
        "30-6060",
        "40-4040-Lite",
        "40-4080",
        "40-8080",
        "40-8080-Lite",
        "45-4545-Lite",
        "45-4590",
    }
    assert tslot.profiles() == ALL_PROFILES


@pytest.mark.parametrize("pn", ALL_PROFILES)
def test_every_row_has_a_source_and_explained_approximations(pn):
    spec = CAT.profile(pn)
    assert spec.source.startswith("https://")
    series = CAT.slot_series(spec.series)
    assert "https://" in series.source
    for reasons in (spec.approximated, series.approximated):
        assert all(isinstance(v, str) and v for v in reasons.values())


def test_every_connector_has_a_source():
    for spec in CAT.connectors.values():
        assert spec.source and spec.description and spec.part_number
        for k, v in spec.approximated.items():
            assert v, k


@pytest.mark.parametrize("pn", ALL_PROFILES)
def test_catalog_weight_matches_area(pn):
    """Catalog kg/m / (area x aluminium density) ~ 1: the table is consistent."""
    spec = CAT.profile(pn)
    density = spec.weight / (spec.area * 1e-6)
    assert density == pytest.approx(ALUMINIUM_DENSITY, rel=0.04)


# ------------------------------------------------------------------ sections


@pytest.mark.parametrize("pn", ALL_PROFILES)
def test_section_area_matches_catalog(pn):
    spec = CAT.profile(pn)
    sec = TSlotSection(spec, CAT.slot_series(spec.series))
    tol = 0.15 if "section" in spec.approximated else 0.04
    assert abs(sec.area_error) < tol, f"{pn}: {sec.area_error:+.1%}"


def test_10_and_15_series_slot_dims_are_exact():
    for pn, opening, lip, bore in (
        ("1010", 0.256, 0.087, 0.205),
        ("1515", 0.320, 0.160, 0.262),
    ):
        prof = tslot.TSlotProfile(pn)
        s = prof.series
        assert s.opening == pytest.approx(opening * INCH)
        assert s.lip == pytest.approx(lip * INCH)
        assert prof.section.bore_radius * 2 == pytest.approx(bore * INCH)
        # the measured outline's neck (half a lip below the face) is the
        # published opening, to drawing accuracy
        from cadbuildr.frames.tslot.section import _crossings

        H = prof.section.height / 2
        us = [abs(u) for u in _crossings(prof.section.outline, 1, H - lip * INCH / 2)]
        assert 2 * min(us) == pytest.approx(opening * INCH, abs=0.2)


def test_slots_per_profile():
    assert len(tslot.TSlotProfile("1010").slots) == 4
    assert len(tslot.TSlotProfile("1020").slots) == 6
    assert len(tslot.TSlotProfile("1545").slots) == 8
    assert len(tslot.TSlotProfile("3030").slots) == 8
    names = [s.name for s in tslot.TSlotProfile("1020").slots]
    assert names == [
        "slot_top_0",
        "slot_bottom_0",
        "slot_right_0",
        "slot_left_0",
        "slot_right_1",
        "slot_left_1",
    ]


def test_outline_is_a_simple_ccw_polygon():
    for pn in ALL_PROFILES:
        sec = tslot.TSlotProfile(pn).section
        assert polygon_area(sec.outline) > 0
        for cav in sec.cavities():
            assert abs(polygon_area(cav)) > 0


@pytest.mark.parametrize("pn", ALL_PROFILES)
def test_every_profile_builds_an_extrusion_dag(pn):
    bar = tslot.extrusion(pn, 120)
    if pn in DAG_PROFILES:  # one per series: serialising every one is slow
        assert show_dag(bar)
    assert "slot_top_0" in bar.slot_names
    assert bar.part_number == pn


def test_unknown_profile():
    with pytest.raises(ValueError, match="unknown 80/20 profile"):
        tslot.TSlotProfile("9999")


def test_tslot2020_is_metric_20mm():
    bar = tslot.TSlot2020(200)
    assert bar.part_number == "20-2020" and bar.length == 200


# ---------------------------------------------------------------- connectors


@pytest.mark.parametrize("pn", list(CAT.connectors))
def test_every_connector_part_builds(pn):
    part = tslot.part(pn)
    assert part.part_number == pn
    assert show_dag(part)


def test_default_nuts_fit_their_slots():
    for series in ("10", "15", "40"):
        nut = CAT.default("tnut", series)
        assert nut_fits(nut, CAT.slot_series(series)) == []
    # a 15-series nut is too big for a 10-series slot
    assert nut_fits(CAT.connector("3278"), CAT.slot_series("10"))


def test_missing_default_is_a_clear_error():
    with pytest.raises(ValueError, match="no 'anchor' for the 45 series"):
        CAT.default("anchor", "45")


# ---------------------------------------------------------------- one-liners


def test_box_1010_anchor_joints():
    box = tslot.box(600, 400, 300, series="1010")
    assert len(box.members) == 12
    # posts run the full height; rails between the posts' faces
    assert lengths(box) == [300.0] * 4 + [349.2] * 4 + [549.2] * 4
    pn = by_pn(box)
    assert pn == {"1010": 12, "3395": 16, "2015": 8}
    anchors = [c for c in box.connectors if isinstance(c, AnchorFastener)]
    assert len(anchors) == 16
    machining = [r for r in box.bom() if r.category == "machining"]
    assert machining and machining[0].qty == 16
    assert box.problems() == []
    assert show_dag(box)


def test_box_outer_dimensions(box_1010):
    box = box_1010
    (x0, y0, z0), (x1, y1, z1) = box.bounds()
    assert (x1 - x0, y1 - y0, z1 - z0) == pytest.approx((600, 400, 300))
    assert z0 == pytest.approx(0.0)


def test_box_1515_anchor_part_numbers():
    box = tslot.box(900, 600, 600, series="1515")
    assert lengths(box) == [523.8] * 4 + [600.0] * 4 + [823.8] * 4
    assert by_pn(box) == {"1515": 12, "3360": 16, "2030": 8}


def test_table_corner_brackets_and_caps(table_1010):
    table = table_1010
    assert len(table.members) == 8
    assert lengths(table) == [449.2] * 2 + [749.2] * 2 + [750.0] * 4
    # 8 bracket corners (2 rails x 4 legs), 2 holes each: a screw + a T-nut
    assert by_pn(table) == {"1010": 8, "4119": 8, "3382": 16, "3061": 16, "2015": 8}
    assert table.problems() == []
    assert show_dag(table)


def test_table_with_shelf_and_top():
    table = tslot.table(
        800, 500, 750, series="1010", shelf_height=200, top_thickness=12
    )
    assert len(table.members) == 12
    kinds = sorted(j.kind for j in table.junctions)
    assert kinds.count("tee") == 4  # one per leg, two rails butting on it
    pn = by_pn(table)
    # top: 8 brackets; shelf T-joints: brackets above and below = 16
    assert pn["4119"] == 24
    assert pn["2015"] == 4  # feet only: the leg tops are under the panel
    assert len(table.panels) == 1
    assert table.problems() == []


def test_gusset_joints():
    table = tslot.table(800, 500, 750, series="1010", joints="gusset")
    assert by_pn(table)["4132"] == 8


def test_bare_frame_and_no_caps():
    box = tslot.box(600, 400, 300, joints=None, end_caps=False)
    assert box.connectors == []
    assert by_pn(box) == {"1010": 12}


def test_too_small_dims():
    with pytest.raises(ValueError, match="too small for 1010"):
        tslot.box(40, 400, 300)


# ------------------------------------------------------------ mating / poses


def _member_local(frame, idx, tf):
    """A component placement (4x4) expressed in member ``idx``'s local
    coordinates: (origin, z axis, x axis)."""
    m = frame.layout.members[idx]
    R = np.array(m.basis).T  # columns = member x, y, z
    o = np.array(m.origin)
    T = np.array(tf)
    return R.T @ (T[:3, 3] - o), R.T @ T[:3, 2], R.T @ T[:3, 0]


def test_bracket_nuts_sit_on_slot_anchors(table_1010):
    table = table_1010
    rule = table.joint_rule
    placements = {
        id(p.component): p.tf for _, c in table.connections for p in c.components
    }
    checked = 0
    for rec in rule.records:
        if rec.kind != "corner_bracket":
            continue
        nuts = [c for c in rec.components if isinstance(c, TNut)]
        assert len(nuts) == 2
        for nut, member_idx in zip(nuts, (rec.through, rec.butting)):
            origin, z, x = _member_local(table, member_idx, placements[id(nut)])
            prof = table.layout.members[member_idx].profile
            # matches one slot anchor: on its centre line, z = face normal,
            # x along the extrusion (slot anchors are (x0, u, v), z=(0,nu,nv))
            match = [
                s
                for s in prof.slots
                if np.allclose(origin[1:], s.center, atol=1e-6)
                and np.allclose(z, (0.0, *s.normal), atol=1e-9)
            ]
            assert len(match) == 1, (origin, z)
            assert abs(abs(x[0]) - 1.0) < 1e-9
            checked += 1
    assert checked == 16


def test_anchor_tnut_lands_in_the_through_member_slot(box_1010):
    box = box_1010
    placements = {
        id(p.component): p.tf for _, c in box.connections for p in c.components
    }
    for rec in box.joint_rule.records:
        if rec.kind != "anchor":
            continue
        fast = rec.components[0]
        T = np.array(placements[id(fast)])
        # the "nut" anchor: local (0, 0, screw_offset), z = +X local
        p = T[:3, :3] @ np.array([0.0, 0.0, fast.screw_offset]) + T[:3, 3]
        tf = np.eye(4)
        tf[:3, 3] = p
        tf[:3, 2] = T[:3, 0]
        tf[:3, 0] = T[:3, 2]
        origin, z, x = _member_local(box, rec.through, tf)
        prof = box.layout.members[rec.through].profile
        match = [
            s
            for s in prof.slots
            if abs(origin[1] - s.center[0]) < 1e-6
            and abs(origin[2] - s.center[1]) < 1e-6
            and np.allclose(z, (0.0, *s.normal), atol=1e-9)
        ]
        assert len(match) == 1
        # the screw line runs inside the butting member's slot chamber
        s = prof.series
        assert s.lip < prof.section.width / 2 - fast.screw_offset < s.depth


def test_slot_anchor_helper(box_1010):
    box = box_1010
    a = box.slot_anchor(0, "slot_top_0", 100)
    assert a is not None
    with pytest.raises(ValueError, match="unknown slot"):
        box.slot_anchor(0, "slot_top_9", 100)


# --------------------------------------------------------------- validation


def test_member_too_short_for_anchors():
    # 60 mm long side rails: 60 - 2 x 25.4 = 9.2 mm, anchors need 2 x 18.3
    box = tslot.box(60, 400, 300)
    problems = box.problems()
    assert any(p.kind == "length" and "too short" in p.message for p in problems)
    with pytest.raises(tslot.FrameCheckError):
        box.problems(strict=True)


def test_member_between_slots_is_rejected():
    # 1020 rails in a flat rectangle: the butting rail's axis meets the
    # through rail's 2 in face between its two slots
    with pytest.raises(ValueError, match="between the slots"):
        tslot.TSlotFrame(rectangle(600, 400), "1020", joints="corner_bracket")


def test_panel_on_capped_legs_collides():
    table = tslot.table(800, 500, 750, series="1010")
    table.add_panel("top", 12)
    problems = table.problems()
    assert any(p.kind == "interference" for p in problems)


def test_missing_end_cap_is_reported():
    box = tslot.box(600, 600, 600, series="40-4040", joints=None)
    assert any(p.kind == "catalog" and "40-4040" in p.message for p in box.problems())
    # ... and reaches foundation's check() through the __checks__ hook
    assert "tslot.catalog" in {i["code"] for i in box.check()}


def test_custom_skeleton():
    skel = [Line3D((0, 0, 0), (500, 0, 0)), Line3D((0, 0, 0), (0, 0, 400))]
    frame = tslot.TSlotFrame(skel, "1515", joints="corner_bracket")
    half = 1.5 * INCH / 2
    # the vertical runs through (past the node by half a profile), the rail
    # butts onto its face
    got = sorted(r.length for r in frame.cut_list())
    assert got == pytest.approx([400 + half, 500 - half], abs=0.06)
    assert by_pn(frame)["4302"] == 1


def test_bom_table_totals():
    text = tslot.box(600, 400, 300).bom_table()
    assert "Total 1010: 4793.6 mm" in text
    t = tslot.totals(tslot.box(600, 400, 300))
    assert t["fasteners"] == 16
    expected = 4793.6 / 1000 * CAT.profile("1010").weight
    assert t["weight"] > expected  # + anchors
    assert math.isclose(t["extrusion_length"]["1010"], 4793.6, rel_tol=1e-6)
