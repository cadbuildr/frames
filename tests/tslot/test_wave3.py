"""Wave 3: joining-plate and end-fastener joints, beam deflection, linear
slides, more catalogs, CNC gantry and camera slider projects."""

import numpy as np
import pytest
from cadbuildr.foundation.dag_utils import show_dag

from cadbuildr.frames import tslot
from cadbuildr.frames.tslot.catalog import INCH, get_catalog
from cadbuildr.frames.tslot.connectors import TNut
from cadbuildr.frames.tslot.structure import E_ALUMINIUM, section_inertia

CAT = get_catalog("8020")


def by_pn(frame):
    out = {}
    for r in frame.bom():
        key = r.part_number or r.description
        out[key] = out.get(key, 0) + r.qty
    return out


def _on_some_slot(frame, tf, tol=1e-6):
    """The nut frame ``tf`` sits on a slot line of some member, +Z = that
    slot's outward normal, within the member's length."""
    T = np.array(tf)
    p, z = T[:3, 3], T[:3, 2]
    for m in frame.layout.members:
        R = np.array(m.basis).T
        local = R.T @ (p - np.array(m.origin))
        lz = R.T @ z
        x0, x1 = -m.start.extension, m.centerline_length + m.end.extension
        if not x0 - tol <= local[0] <= x1 + tol:
            continue
        for s in m.profile.slots:
            if np.allclose(local[1:], s.center, atol=1e-5) and np.allclose(
                lz, (0.0, *s.normal), atol=1e-9
            ):
                return True
    return False


# ------------------------------------------------------------ plate joints


def test_plate_joints_on_a_box():
    box = tslot.box(600, 400, 300, series="1010", joints="plate")
    pn = by_pn(box)
    # 8 corners x 3 members: 16 butt joints, one free face each
    assert pn["4151"] == 16
    assert pn["3382"] == pn["3061"] == 16 * 5
    assert box.problems() == []


def test_plate_nuts_sit_on_slot_lines():
    frame = tslot.rectangle_frame(
        500, 700, series="1010", joints="plate", cross_members=1
    )
    tfs = {id(p.component): p.tf for _, c in frame.connections for p in c.components}
    nuts = [c for c in frame.hardware() if isinstance(c, TNut)]
    assert nuts and all(_on_some_slot(frame, tfs[id(n)]) for n in nuts)
    pn = by_pn(frame)
    assert (
        pn["4151"] == 8 and pn["4140"] == 4
    )  # L at the corners, T at the cross member


def test_t_plate_has_its_five_holes():
    assert len(tslot.part("4140").hole_positions) == 5
    assert len(tslot.part("4340").hole_positions) == 5


def test_plates_need_a_catalog_plate():
    with pytest.raises(ValueError, match="no 'l_plate' for the B20 series"):
        tslot.box(400, 400, 400, series="B20-2020", joints="plate")


# ------------------------------------------------------------ end fasteners


def test_end_fasteners_in_a_flat_frame():
    frame = tslot.rectangle_frame(500, 700, series="1010", joints="end_fastener")
    pn = by_pn(frame)
    assert pn["EF-10"] == 4
    machining = [r for r in frame.bom() if r.category == "machining"]
    assert any("access hole" in r.description for r in machining)
    assert any("tap 1/4-20" in r.description for r in machining)
    assert frame.problems() == []


def test_two_end_fasteners_into_one_post_collide():
    """A box corner has two rails ending on one post at the same height:
    their screws cross inside the post, and check() says so."""
    box = tslot.box(600, 400, 300, series="1010", joints="end_fastener")
    problems = box.problems()
    assert problems and all(p.kind == "interference" for p in problems)
    assert all("end_fastener" in p.message for p in problems)


def test_end_fastener_needs_a_centre_bore():
    from cadbuildr.frames import Line3D

    skeleton = [Line3D((0, 0, 0), (0, 0, 400)), Line3D((0, 0, 200), (400, 0, 200))]
    # a 1020 rail ending on a 1010 post: no bore on the 1020's axis
    with pytest.raises(ValueError, match="no centre bore"):
        tslot.TSlotFrame(skeleton, ["1010", "1020"], joints="end_fastener")


@pytest.mark.parametrize("pn", ["EF-10", "EF-15", "EF-40", "B20-EF-M5"])
def test_end_fastener_parts(pn):
    part = tslot.part(pn)
    assert isinstance(part, tslot.EndFastener)
    assert any(i.type.value == "ScrewHead" for i in part.interfaces)
    assert show_dag(part)


# ------------------------------------------------------------- deflection


@pytest.mark.parametrize(
    "pn", ["1010", "1020", "1515", "1530", "3030", "20-2020", "40-4040"]
)
def test_modelled_inertia_matches_the_catalog(pn):
    spec = CAT.profile(pn)
    iu, iv = section_inertia(tslot.TSlotProfile(pn).section)
    assert iu == pytest.approx(spec.ix, rel=0.12)
    assert iv == pytest.approx(spec.iy, rel=0.12)


def test_deflection_formula():
    # 1010, 1 m span, 100 N at mid-span: F L^3 / (48 E I) with the catalog I
    expected = 100 * 1000.0**3 / (48 * E_ALUMINIUM * CAT.profile("1010").ix)
    assert tslot.deflection("1010", 1000, 100) == pytest.approx(expected)
    assert tslot.deflection("1010", 1000, 100, case="uniform") == pytest.approx(
        expected * 48 * 5 / 384
    )
    # a 1020 on edge is stiffer than on its side
    assert tslot.deflection("1020", 1000, 100) < tslot.deflection(
        "1020", 1000, 100, axis="u"
    )
    span = 1000
    assert tslot.deflection(
        "1515", span, tslot.max_load("1515", span)
    ) == pytest.approx(span / 360)


def test_frame_deflection_check():
    table = tslot.table(1500, 500, 750, series="1010")
    assert table.problems(load=50) == []
    problems = table.problems(load=1500)
    assert problems and all(p.kind == "deflection" for p in problems)
    long_rail = next(
        i for i, m in enumerate(table.layout.members) if m.cut_length > 1400
    )
    r = table.deflection(long_rail, 1500)
    assert not r.ok and r.from_catalog
    # one member only, by index
    assert [p.kind for p in table.problems(load={long_rail: 1500})] == ["deflection"]
    with pytest.raises(ValueError, match="is vertical"):
        leg = next(
            i for i, m in enumerate(table.layout.members) if abs(m.basis[0][2]) > 0.99
        )
        table.deflection(leg, 100)


def test_deflection_bad_case():
    with pytest.raises(ValueError, match="case must be one of"):
        tslot.deflection("1010", 500, 10, case="twisted")


# --------------------------------------------------------- fidelity fixes


def _bounds(part):
    from cadbuildr.foundation.interference import estimate_part_extents

    ext = estimate_part_extents(part)
    assert not ext.unknown, ext.unknown
    pts = []
    for b in ext.boxes:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    pts.append(
                        np.asarray(b.center)
                        + np.asarray(b.axes) @ (np.asarray(b.half) * [sx, sy, sz])
                    )
    pts = np.array(pts)
    return pts.min(0), pts.max(0)


def test_button_head_screw_is_a_lathed_domed_head_with_a_socket():
    sc = tslot.Screw("B20-SCREW-M5x8")
    ops = [type(o).__name__ for o in sc.operations]
    assert "Lathe" in ops and "Extrusion" in ops  # + hex socket cut
    lo, hi = _bounds(sc)
    assert hi[2] == pytest.approx(2.75, abs=0.05)  # ISO 7380 M5 head height
    assert lo[2] == pytest.approx(-8.0, abs=0.05)
    assert hi[0] - lo[0] == pytest.approx(9.5, abs=0.1)  # head diameter


def test_end_fastener_is_a_socket_head_cap_screw():
    ef = tslot.EndFastener("B20-EF-M5")
    assert "Lathe" in [type(o).__name__ for o in ef.operations]
    lo, hi = _bounds(ef)
    assert hi[2] - lo[2] == pytest.approx(5.0 + 30.0, abs=0.05)
    assert hi[0] - lo[0] == pytest.approx(8.5, abs=0.1)  # ISO 4762 M5 dk


def test_tnut_has_a_neck_in_the_opening_and_chamfered_body():
    series = CAT.slot_series("10")
    nut = tslot.TNut("3204")  # standard nut: neck
    lo, hi = _bounds(nut)
    assert hi[2] == pytest.approx(-0.2, abs=1e-6)  # neck stops under the face
    eco = tslot.TNut("3382")  # economy nut: flat bar, no neck
    assert not eco.has_neck
    assert _bounds(eco)[1][2] == pytest.approx(-series.lip)
    roll = tslot.TNut("3923")
    assert "Sphere" in [type(o).__name__ for o in roll.operations]


def test_hinge_is_two_leaves_on_a_revolute_joint():
    h = tslot.Hinge("30", "M6", angle=90)
    assert [type(j).__name__ for j in h.joints] == ["RevoluteJoint"]
    assert h.joints[0].angle.value == pytest.approx(np.pi / 2)
    assert {c.name.value for c in h.components} == {"hinge_leaf_a", "hinge_leaf_b"}
    assert show_dag(h)


def test_enclosure_hinge_leaves_follow_the_door():
    e = tslot.Enclosure(door_angle=90)
    assert e.problems() == []
    for h in e.hinges:
        assert h.joints[0].angle.value == pytest.approx(-np.pi / 2)


def test_end_cap_has_plugs_and_rounded_corners():
    cap = tslot.EndCap("2015")
    lo, hi = _bounds(cap)
    assert lo[0] < -2 * 0.125 * INCH  # plugs reach into the profile
    assert hi[1] - lo[1] == pytest.approx(INCH, abs=1e-3)


def test_series_name_is_explained():
    with pytest.raises(ValueError, match="slot SERIES, not a profile"):
        tslot.box(600, 400, 300, series="10")


def test_multi_cell_sections_are_marked_estimated():
    assert not tslot.TSlotProfile("1020").estimated_section  # measured drawing
    assert tslot.TSlotProfile("B20-2060").estimated_section
    assert not tslot.TSlotProfile("1010").estimated_section
    from cadbuildr.frames.tslot.structure import profile_inertia

    assert profile_inertia(tslot.TSlotProfile("B20-2060"))[2] is False
    assert profile_inertia(tslot.TSlotProfile("1020"))[2] is True


# ------------------------------------------- sections measured from 80/20


TRACED = list(
    __import__(
        "cadbuildr.frames.tslot.catalogs.c8020_sections", fromlist=["SECTIONS"]
    ).SECTIONS
)


@pytest.mark.parametrize("pn", [p for p in TRACED if p in CAT.profiles])
def test_measured_section_matches_published_area_and_inertia(pn):
    """The section traced from 80/20's line drawing reproduces 80/20's
    published area and Ix / Iy within a few percent."""
    spec = CAT.profile(pn)
    sec = tslot.TSlotProfile(pn).section
    assert sec.traced and spec.drawing == pn
    assert sec.area == pytest.approx(spec.area, rel=0.035)
    iu, iv = section_inertia(sec)
    assert iu == pytest.approx(spec.ix, rel=0.06)
    assert iv == pytest.approx(spec.iy, rel=0.06)
    assert "section" not in spec.approximated
    assert "downloads.8020.net" in spec.source


def test_measured_multi_cell_profiles_have_real_hollows():
    sec = tslot.TSlotProfile("1020").section
    holes = sec.cavities()
    assert len(holes) == 3  # two bores + the central hollow
    assert not sec.bores()  # the bores are part of the measured holes


@pytest.mark.parametrize("series", ["20", "25", "30", "40", "45"])
def test_metric_slot_depth_is_measured_not_solved(series):
    s = CAT.slot_series(series)
    assert "depth" not in s.approximated and "undercut" not in s.approximated
    assert "measured" in s.approximated
    assert s.lip < s.depth < s.pitch / 2
    assert s.opening < s.undercut < s.pitch


def test_b20_profiles_use_8020_20_series_data():
    b20 = get_catalog("b20")
    for pn, ref in (("B20-2020", "20-2020"), ("B20-2040", "20-2040")):
        spec = b20.profile(pn)
        assert spec.drawing == ref
        assert spec.ix == pytest.approx(CAT.profile(ref).ix)
        assert spec.area == pytest.approx(CAT.profile(ref).area)
    assert b20.profile("B20-4040").drawing == "20-4040"
    assert b20.profile("B20-4040").ix == pytest.approx(7.8219e4)
    # the profiles without a drawing stay explicitly estimated
    for pn in ("B20-2060", "B20-2080", "B20-4080"):
        assert tslot.TSlotProfile(pn).estimated_section
