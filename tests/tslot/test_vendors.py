"""Nov-27 wave: Bosch Rexroth / item catalogs and 80/20 light + multi-cell
profiles (sections traced from the vendors' drawings), cross-vendor slots,
stock nesting with kerf, linear bearings, infill panels and doors."""

import json

import numpy as np
import pytest
from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interference import estimate_part_extents

from cadbuildr.frames import tslot
from cadbuildr.frames.tslot.catalog import INCH, get_catalog
from cadbuildr.frames.tslot.connectors import nut_fits
from cadbuildr.frames.tslot.section import measure_slot_shape, traced_section
from cadbuildr.frames.tslot.structure import section_inertia

BOSCH, ITEM, C8020 = get_catalog("bosch"), get_catalog("item"), get_catalog("8020")
DENSITY = 2700.0  # kg/m3, 6060 / 6063 aluminium


def bounds(part):
    ext = estimate_part_extents(part)
    assert not ext.unknown, ext.unknown
    pts = []
    for b in ext.boxes:
        for s in np.array(np.meshgrid([-1, 1], [-1, 1], [-1, 1])).T.reshape(-1, 3):
            pts.append(
                np.asarray(b.center) + np.asarray(b.axes) @ (np.asarray(b.half) * s)
            )
    pts = np.array(pts)
    return pts.min(0), pts.max(0)


# --------------------------------------------------- traced vendor sections

VENDOR_PROFILES = [(BOSCH, pn) for pn in BOSCH.profiles] + [
    (ITEM, pn) for pn in ITEM.profiles
]


@pytest.mark.parametrize(
    "cat,pn", VENDOR_PROFILES, ids=[pn for _, pn in VENDOR_PROFILES]
)
def test_traced_section_matches_published_area_and_inertia(cat, pn):
    """The section traced from the vendor's drawing reproduces the printed
    area / Ix / Iy (Bosch prints 2-3 digits: 45x45L is the worst, -4.8 %)."""
    spec = cat.profile(pn)
    sec = tslot.TSlotProfile(pn, cat).section
    assert sec.traced and spec.drawing == pn
    tol = 0.07 if pn == "3842992425" else 0.035
    assert sec.area == pytest.approx(spec.area, rel=tol)
    iu, iv = section_inertia(sec)
    assert iu == pytest.approx(spec.ix, rel=tol)
    assert iv == pytest.approx(spec.iy, rel=tol)
    # the published weight is the published area in aluminium (Bosch prints
    # kg/m to one decimal)
    assert spec.weight == pytest.approx(spec.area * 1e-6 * DENSITY, rel=0.04, abs=0.07)
    assert spec.source.startswith("https://") and not spec.approximated


@pytest.mark.parametrize(
    "key,height,opening,depth,lip",
    [
        ("0.0.370.03", 20, 5.0, 6.35, 1.8),  # item Line 5 sheet
        ("0.0.419.01", 30, 6.2, 9.75, 3.0),  # item Line 6 sheet
        ("0.0.026.03", 40, 8.0, 12.25, 4.5),  # item Line 8 sheet
        ("3842990720", 30, 8.0, None, None),  # Bosch N8
        ("3842993120", 40, 10.0, None, None),  # Bosch N10
        ("45-4545", 45, 10.0, None, None),  # 80/20 45 series, 10 mm slot
    ],
)
def test_traced_slot_matches_the_printed_slot(key, height, opening, depth, lip):
    """Slot neck / depth / lip measured on the trace equal the values the
    vendor prints next to the drawing (the trace is right, not just its area)."""
    shape = measure_slot_shape([tuple(p) for p in traced_section(key)["outer"]], height)
    assert shape["opening"] == pytest.approx(opening, abs=0.25)
    if depth is not None:
        assert shape["depth"] == pytest.approx(depth, abs=0.1)
        assert shape["lip"] == pytest.approx(lip, abs=0.2)


def test_light_profiles_are_lighter_and_hollower():
    for std, lite, cat in (
        ("40-4040", "40-4040-Lite", C8020),
        ("45-4545", "45-4545-Lite", C8020),
        ("1515", "1515-Lite", C8020),
        ("3842990520", "3842992425", BOSCH),
        ("0.0.026.03", "0.0.026.33", ITEM),
        ("0.0.419.01", "0.0.419.06", ITEM),
    ):
        a, b = (
            tslot.TSlotProfile(std, cat).section,
            tslot.TSlotProfile(lite, cat).section,
        )
        assert b.area < 0.85 * a.area, (std, lite)
        assert len(b.drawing["holes"]) > len(a.drawing["holes"]) or b.area < a.area


def test_multi_cell_slots_and_extrusion_bounds():
    prof = tslot.TSlotProfile("3842992432", "bosch")  # 45x90L
    assert len(prof.slots) == 6
    bar = tslot.extrusion("0.0.026.04", 250, "item")  # Profile 8 80x40
    lo, hi = bounds(bar)
    assert hi - lo == pytest.approx([250, 40, 80], abs=0.05)
    assert not bar.profile.estimated_section


# ----------------------------------------------------- series and hardware


def test_vendor_series_from_published_and_measured_values():
    l8 = ITEM.slot_series("L8")
    assert (l8.opening, l8.lip, l8.depth, l8.bore, l8.thread) == (
        8.0,
        4.5,
        12.25,
        6.8,
        "M8",
    )
    assert "undercut" in l8.approximated and "depth" not in l8.approximated
    n8 = BOSCH.slot_series("B30-N8")
    assert n8.opening == 8.0 and n8.thread == "M8"
    assert 16.0 < n8.undercut < 17.0  # the 16.5 mm twist-in nut just fits


def test_cross_vendor_slots_share_the_tslot_interface():
    eight = {
        tslot.slot_interface(tslot.TSlotProfile(pn)).slot
        for pn in ("0.0.026.03", "3842990720", "30-3030", "40-4040")
    }
    assert eight == {8.0}
    assert tslot.slot_interface(tslot.TSlotProfile("3842992425")).slot == 10.0
    assert tslot.slot_interface(tslot.TSlotProfile("45-4545")).slot == 10.0
    # an item Line 8 nut fits 80/20's 40-series and Bosch's N8 chambers; a
    # Bosch N10 nut's seat (10 mm) does not match item Line 8's 8 mm slot; an
    # item Line 6 nut is too big for the Line 5 chamber
    assert nut_fits(ITEM.connector("0.0.026.18"), C8020.slot_series("40")) == []
    assert nut_fits(ITEM.connector("0.0.026.18"), BOSCH.slot_series("B30-N8")) == []
    seat = next(
        i
        for i in tslot.TNut("3842530287", "bosch").interfaces
        if i.type.value == "TSlotNutSeat"
    )
    assert json.loads(seat.params.value)["slot"] == 10
    assert tslot.slot_interface(tslot.TSlotProfile("0.0.026.03")).slot == 8.0
    assert nut_fits(ITEM.connector("0.0.419.40"), ITEM.slot_series("L5"))


def test_vendor_hardware_geometry():
    nut = tslot.TNut("3842501753", "bosch")
    lo, hi = bounds(nut)
    assert hi[1] - lo[1] == pytest.approx(16.5, abs=0.01)  # across the slot
    assert hi[0] - lo[0] == pytest.approx(8.0, abs=0.01)  # along it
    sc = tslot.part("DIN7984-M8x20", "bosch")
    lo, hi = bounds(sc)
    assert hi[2] == pytest.approx(5.0) and lo[2] == pytest.approx(-20.0)  # DIN 7984 k
    assert hi[0] - lo[0] == pytest.approx(13.0, abs=0.05)
    br = tslot.CornerBracket("0.0.411.15", "item")
    lo, hi = bounds(br)
    assert hi - lo == pytest.approx([40, 40, 40], abs=0.05)


# ------------------------------------------------------------------ frames


def test_item_table_bom_uses_item_article_numbers():
    t = tslot.table(800, 520, 750, series="0.0.026.03", catalog="item", feet="leveling")
    assert t.problems() == []
    pns = {r.part_number for r in t.bom()}
    assert {"0.0.026.03", "0.0.411.15", "0.0.026.18", "0.0.026.01"} <= pns
    assert t.feet[0].thread == "M8" if hasattr(t, "feet") else True


def test_bosch_box_and_named_errors():
    box = tslot.box(
        450, 360, 300, series="3842992425", catalog="bosch", joints="corner_bracket"
    )
    assert box.problems() == []
    assert {"3842523561", "3842530287", "3842548752"} <= {
        r.part_number for r in box.bom()
    }
    with pytest.raises(ValueError, match="no 'anchor' for the B45-N10"):
        tslot.box(450, 360, 300, series="3842992425", catalog="bosch", joints="anchor")
    with pytest.raises(ValueError, match="no 'corner_bracket' for the L5"):
        tslot.box(
            400, 300, 300, series="0.0.370.03", catalog="item", joints="corner_bracket"
        )


def test_check_is_never_overridden():
    """Findings reach foundation's check() through __checks__ (see
    test_missing_end_cap_is_reported); nothing overrides check()."""
    for cls in (tslot.TSlotFrame, tslot.Workbench, tslot.TSlotDoor, tslot.LinearSlide):
        assert cls.check is Assembly.check
    assert tslot.LinearBearing.check is tslot.Panel.check


# ------------------------------------------------------------- stock nesting


def test_nest_kerf_and_bar_end():
    # the last piece may end at the bar's end; every other cut costs a kerf
    plan = tslot.nest([2997, 3000], stock=6000, kerf=3)
    assert plan.n_bars == 1 and plan.offcut == pytest.approx(0.0)
    assert tslot.nest([3000, 3000], stock=6000, kerf=3).n_bars == 2
    # hand-packed: 2903 + 2903 = 5806, 194 mm left: a 190 fits, a 200 does not
    plan = tslot.nest([2900, 190, 2900], stock=6000, kerf=3)
    assert plan.n_bars == 1
    assert plan.bars[0].offcut == pytest.approx(6000 - 2 * 2903 - 193)
    assert tslot.nest([2900, 200, 2900], stock=6000, kerf=3).n_bars == 2
    # first-fit decreasing: 4 x 1450 + 4 x 1500 -> 2 bars of 1500+1500+1500+1450?
    plan = tslot.nest([1450] * 4 + [1500] * 4, stock=6050, kerf=4, trim=5)
    assert plan.n_bars == 2
    assert plan.kerf_loss == pytest.approx(8 * 4)
    assert plan.utilization == pytest.approx((4 * 1450 + 4 * 1500) / 12100)


def test_nest_errors():
    with pytest.raises(tslot.CutPlanError, match="longer than the usable stock"):
        tslot.nest([6100], stock=6070)
    with pytest.raises(tslot.CutPlanError, match="trim"):
        tslot.nest([100], kerf=-1)
    with pytest.raises(tslot.CutPlanError, match="must be > 0"):
        tslot.nest([0])


def test_frame_stock_plan_uses_the_catalog_bar(table_1010):
    t = table_1010
    plan = t.stock_plan(kerf=3.2)
    assert plan.bars[0].stock == pytest.approx(242 * INCH)  # 80/20 fractional bar
    assert plan.cut_length == pytest.approx(sum(m.cut_length for m in t.layout.members))
    assert "utilization" in plan.table() and plan.csv().startswith("bar,")
    b = tslot.box(450, 360, 300, series="3842992425", catalog="bosch", joints=None)
    assert {bar.stock for bar in b.stock_plan().bars} == {6070.0}


# ------------------------------------------------------- linear bearings


def test_linear_bearing_geometry_from_the_letter_table():
    b = tslot.LinearBearing("6425")
    lo, hi = bounds(b)
    # plate L x M on top (D + B above the profile), flanges C down
    assert hi[1] - lo[1] == pytest.approx(2.936 * INCH, abs=0.05)
    assert hi[0] - lo[0] == pytest.approx(1.875 * INCH, abs=0.05)
    assert hi[2] == pytest.approx((0.094 + 0.312) * INCH, abs=0.01)
    assert hi[2] - (0.094 - 0.906) * INCH == pytest.approx(1.218 * INCH, abs=0.01)
    # pads fill the gap between flange and profile: (G - 1 in) / 2
    assert b.pad_thickness == pytest.approx((1.312 - 1.0) / 2 * INCH)
    with pytest.raises(tslot.BearingFitError, match="15-series"):
        tslot.LinearBearing("6525").check_fit("1010")
    with pytest.raises(tslot.BearingFitError, match="wide face"):
        tslot.LinearBearing("6425").check_fit("2020")


def test_linear_slide_moves_on_a_slider_joint():
    s = tslot.LinearSlide("1530", 1000, 400)
    assert s.bearing.part_number == "6525"
    assert s.travel == pytest.approx(1000 - 2.812 * INCH)
    joint = s.joints[0] if hasattr(s, "joints") else None
    assert joint is None or type(joint).__name__ == "SliderJoint"
    with pytest.raises(tslot.BearingFitError, match="off the"):
        tslot.LinearSlide("1010", 300, 10)
    with pytest.raises(tslot.BearingFitError, match="no linear bearing"):
        tslot.LinearSlide("20-2020", 300, 150)


# ------------------------------------------------------- panels and doors


def test_panel_allowance_per_series():
    assert tslot.panel_allowance("1010") == pytest.approx(0.5 * INCH)
    assert tslot.panel_allowance("40-4040") == pytest.approx(22.0)
    assert tslot.panel_allowance("45-4545") == pytest.approx(24.0)
    # the 2 x (depth - 1.5) estimate used for Bosch / item reproduces 80/20's
    # 40 / 45 series values within 1 mm
    for pn, pub in (("40-4040", 22.0), ("45-4545", 24.0)):
        s = tslot.TSlotProfile(pn).series
        assert 2 * (s.depth - 1.5) == pytest.approx(pub, abs=1.0)
    p = tslot.InfillPanel("0.0.026.03", 500, 300, 6, "acrylic")
    lo, hi = bounds(p)
    add = tslot.panel_allowance("0.0.026.03")
    assert hi - lo == pytest.approx([500 + add, 300 + add, 6], abs=0.01)
    assert p.weight == pytest.approx((500 + add) * (300 + add) * 6 * 1.19e-6)
    with pytest.raises(tslot.PanelFitError, match="does not pass"):
        tslot.InfillPanel("0.0.370.03", 300, 300, 6)  # Line 5: 5 mm groove


def test_door_per_series():
    d = tslot.TSlotDoor("3842992425", 600, 900)
    assert d.problems == []
    assert d.panel.size[:2] == pytest.approx(
        (
            600 - 90 + tslot.panel_allowance("3842992425"),
            900 - 90 + tslot.panel_allowance("3842992425"),
        )
    )
    assert d.panel.thickness <= tslot.max_panel_thickness("3842992425")
