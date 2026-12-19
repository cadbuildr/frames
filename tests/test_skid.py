import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.frames import DripTray, LiftingLug, SkidBase, lift_check


def test_default_skid_builds_clean():
    s = SkidBase()
    assert s.check() == []
    assert 400 < s.mass_kg() < 600
    cuts = {round(r.length): r.count for r in s.cut_list()}
    assert cuts[3600] == 2 and cuts[1670] == 4


def test_cross_members_follow_stations():
    s = SkidBase(cross_at=(600, 1800, 3000))
    assert sum(r.count for r in s.cut_list() if round(r.length) == 1670) == 5


def test_heavy_load_fails_the_lug_check():
    s = SkidBase(design_mass_kg=40000)
    codes = {c["code"] for c in s.check()}
    assert "skid.lifting_lug" in codes


def test_flat_slings_are_flagged():
    s = SkidBase(sling_angle_deg=30)
    assert "skid.sling_angle" in {c["code"] for c in s.check()}


def test_lift_check_scales_with_mass():
    a, b = lift_check(LiftingLug(), 1000, 60), lift_check(LiftingLug(), 2000, 60)
    assert b.lug_load_kN == pytest.approx(2 * a.lug_load_kN, rel=1e-3)
    assert lift_check(LiftingLug(), 1000, 45).lug_load_kN > a.lug_load_kN


def test_lug_and_tray_report_bom_and_mass():
    lug, tray = LiftingLug(), DripTray(3000, 1500, 60)
    assert min(lug.capacity_kN().values()) > 0 and lug.__bom__()["procurement"] == "make"
    assert tray.capacity_l > 200 and tray.mass_kg() > 0
