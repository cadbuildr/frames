"""cadbuildr.frames.tslot as a Nov-27 library: manifest, interfaces / connect,
anchors + joints placement, the generic 20 mm catalog, feet, doors,
exports, projects, legacy API."""

import csv
import io
import json
import math

import pytest
from cadbuildr.foundation import Assembly
from cadbuildr.foundation.dag_utils import show_dag
from cadbuildr.foundation.interfaces import IncompatibleInterfaces
from cadbuildr.foundation.library import get_manifest

from cadbuildr.frames import tslot
from cadbuildr.frames.tslot.catalog import get_catalog
from cadbuildr.frames.tslot.connectors import nut_fits
from cadbuildr.frames.tslot.section import TSlotSection

B20 = get_catalog("b20")

EXPECTED_ITEMS = {
    "TSlotExtrusion",
    "TSlotBox",
    "TSlotTable",
    "TSlotRectangle",
    "TNut",
    "Screw",
    "AnchorFastener",
    "EndFastener",
    "CornerBracket",
    "JoiningPlate",
    "EndCap",
    "LevelingFoot",
    "Caster",
    "Panel",
    "Hinge",
    "DoorHandle",
    "Workbench",
    "Enclosure",
    "PrinterFrame",
    "InfillPanel",
    "TSlotDoor",
    "LinearBearing",
    "LinearSlide",
}


# ------------------------------------------------------------------ manifest


@pytest.fixture(scope="module")
def manifest():
    errors: list[str] = []
    m = get_manifest("cadbuildr.frames.tslot", errors=errors)
    assert errors == []
    return m


def test_manifest_lists_every_configurable(manifest):
    ids = {i["id"] for i in manifest["items"]}
    assert ids == {f"frames.tslot:{n}" for n in EXPECTED_ITEMS}
    assert manifest["library"]["name"] == "CADbuildr T-slot framing"
    in_toolbar = {i for s in manifest["toolbar"]["sections"] for i in s["items"]}
    assert in_toolbar == ids  # every item is reachable, nothing dangling


def test_manifest_inputs_are_typed_widgets(manifest):
    items = {i["id"]: i for i in manifest["items"]}
    ext = {
        x["name"]: x["widget"] for x in items["frames.tslot:TSlotExtrusion"]["inputs"]
    }
    assert ext["profile"]["kind"] == "enum"
    assert {"1010", "40-4040", "B20-2040"} <= set(ext["profile"]["options"])
    assert ext["length"]["kind"] == "number" and ext["length"]["unit"] == "mm"
    table = {x["name"]: x for x in items["frames.tslot:TSlotTable"]["inputs"]}
    assert table["joints"]["widget"]["kind"] == "enum"
    assert table["shelf_height"]["widget"].get("optional")
    assert "description" in table["series"]
    nut = {x["name"]: x["widget"] for x in items["frames.tslot:TNut"]["inputs"]}
    assert "B20-TNUT-M5" in nut["part_number"]["options"]
    # nothing internal leaks into the widgets
    for item in manifest["items"]:
        for inp in item["inputs"]:
            assert inp["widget"]["kind"] != "existing", (item["id"], inp["name"])
            assert inp["name"] not in ("name", "spec", "legacy", "options")


def test_manifest_interfaces(manifest):
    items = {i["id"]: i for i in manifest["items"]}
    ext = items["frames.tslot:TSlotExtrusion"]["interfaces"]
    slots = [i for i in ext if i["type"] == "TSlot"]
    assert len(slots) == 4 and slots[0]["params"] == {"series": "10", "slot": 6.5}
    assert any(
        i["type"] == "TSlotNutSeat" for i in items["frames.tslot:TNut"]["interfaces"]
    )


@pytest.mark.parametrize(
    "cls",
    [
        tslot.TSlotBox,
        tslot.TSlotTable,
        tslot.TSlotRectangle,
        tslot.Workbench,
        tslot.Enclosure,
        tslot.PrinterFrame,
    ],
)
def test_every_assembly_default_builds_and_checks(cls):
    obj = cls()
    assert obj.problems() == []
    # serialising the DAG is slow on the big ones; one frame + one project
    # (the examples test serialises Workbench / Enclosure scenes too)
    if cls in (tslot.TSlotRectangle, tslot.Enclosure):
        assert show_dag(obj)
    if cls is tslot.PrinterFrame:  # 2020 cube + gantry rectangle
        assert len(obj.main_frame.members) == 16


@pytest.mark.parametrize(
    "cls",
    [
        tslot.TNut,
        tslot.Screw,
        tslot.CornerBracket,
        tslot.EndCap,
        tslot.JoiningPlate,
        tslot.AnchorFastener,
        tslot.LevelingFoot,
        tslot.Caster,
        tslot.Hinge,
        tslot.DoorHandle,
        tslot.Panel,
        tslot.TSlotExtrusion,
    ],
)
def test_every_part_default_builds(cls):
    assert show_dag(cls())


@pytest.mark.parametrize(
    "cls", [tslot.TSlotBox, tslot.TSlotTable, tslot.TSlotRectangle]
)
def test_frame_configurations_build(manifest, cls):
    item = next(i for i in manifest["items"] if i["cls"] == cls.__name__)
    for config in item["configurations"]:
        values = config["values"]
        if set(values) <= {"series"}:
            continue  # table rows of the profile list: covered by the catalog tests
        frame = cls(**values)
        assert frame.problems() == [], config["name"]


def test_door_configurations_build_a_dag(manifest):
    item = next(i for i in manifest["items"] if i["cls"] == "TSlotDoor")
    for config in [{"name": "default", "values": {}}, *item["configurations"]]:
        assert show_dag(tslot.TSlotDoor(**config["values"])), config["name"]


def test_library_stamp_on_instances():
    box = tslot.TSlotBox(500, 400, 300, series="1515")
    ref = box._library_ref
    assert ref.item.value == "frames.tslot:TSlotBox"
    assert json.loads(ref.inputs.value)["series"] == "1515"


# ---------------------------------------------------------------- interfaces


def test_extrusion_slots_carry_tslot_interfaces():
    bar = tslot.extrusion("20-2020", 300)
    names = {i.anchor.name.value: i.type.value for i in bar.interfaces}
    assert names["slot_top_0"] == "TSlot"
    assert names["end_a"] == "PlaneFace"
    assert sum(1 for t in names.values() if t == "TSlot") == 4


def test_tslot_nut_connects_to_its_slot_and_slides():
    asm = Assembly()
    bar = tslot.extrusion("1010", 300)
    asm.ground(bar)
    nut = tslot.TNut("3382")
    asm.connect(nut.interface("seat"), bar.interface("slot_top_0"), dx=100.0)
    assert len(asm.joints) == 1
    assert type(asm.joints[0]).__name__ == "PlanarJoint"


def test_wrong_series_nut_is_refused():
    asm = Assembly()
    bar = tslot.extrusion("1010", 300)
    asm.ground(bar)
    nut = tslot.TNut("3278")  # 15 series nut, 10 series slot
    with pytest.raises(IncompatibleInterfaces):
        asm.connect(nut.interface("seat"), bar.interface("slot_top_0"))


def test_stdlib_tslot_nut_fits_the_6mm_slot_profiles():
    nuts = pytest.importorskip("cadbuildr.stdlib.fasteners.nuts.t_slot_nut_part")

    def TSlotNut():
        return nuts.TSlotNut("M5", with_thread=False)

    for pn in ("20-2020", "B20-2020"):
        asm = Assembly()
        bar = tslot.extrusion(pn, 200)
        asm.ground(bar)
        nut = TSlotNut()
        asm.connect(nut.interface("slot_seat"), bar.interface("slot_right_0"), dx=50.0)
    # and is refused by the 80/20 inch slot
    asm = Assembly()
    bar = tslot.extrusion("1010", 200)
    asm.ground(bar)
    with pytest.raises(IncompatibleInterfaces):
        asm.connect(TSlotNut().interface("slot_seat"), bar.interface("slot_top_0"))


def test_bracket_and_panel_sit_on_a_slot():
    asm = Assembly()
    bar = tslot.extrusion("1515", 400)
    asm.ground(bar)
    br = tslot.CornerBracket("4302")
    asm.connect(br.interface("face_a"), bar.interface("slot_top_0"), dx=50.0)
    panel = tslot.Panel(300, 200, 6)
    asm.connect(panel.interface("back"), bar.interface("slot_left_0"))
    handle = tslot.DoorHandle("120")
    asm.connect(handle.interface("mount"), bar.interface("slot_bottom_0"), dx=200.0)
    assert len(asm.joints) == 3


def test_screw_head_matches_bracket_hole():
    asm = Assembly()
    br = tslot.CornerBracket("B20-BRACKET-2020")
    asm.ground(br)
    sc = tslot.Screw("B20-SCREW-M5x8")
    asm.connect(sc.interface("under_head"), br.interface("hole_a_0"))
    assert len(asm.joints) == 1


def test_frame_members_carry_interfaces(box_1010):
    box = box_1010
    m = box.members[0]
    by_anchor = {}
    for i in m.interfaces:
        by_anchor.setdefault(i.type.value, set()).add(i.anchor.name.value)
    # four slots, one per side of the 20 mm profile
    assert len(by_anchor["TSlot"]) == 4
    # plane faces on both ends (cap / foot / end-fastener seats) and on the
    # four outer sides (frames' FrameMember face_* anchors)
    assert by_anchor["PlaneFace"] == {
        "end_a",
        "end_b",
        "face_top",
        "face_bottom",
        "face_left",
        "face_right",
    }


# ------------------------------------------------------------- b20 catalog


@pytest.mark.parametrize("pn", list(B20.profiles))
def test_b20_profiles(pn):
    spec = B20.profile(pn)
    sec = TSlotSection(spec, B20.slot_series(spec.series))
    # estimated (parametric) sections: the cavity is capped by the wall rule
    assert abs(sec.area_error) < (0.25 if "section" in spec.approximated else 0.04)
    assert spec.weight == pytest.approx(spec.area * 1e-6 * 2700, rel=1e-6)
    assert spec.source.startswith("https://")
    assert all(v for v in spec.approximated.values())
    bar = tslot.extrusion(pn, 100)
    assert bar.profile.catalog is B20


def test_b20_hardware_fits_and_frames():
    s = B20.slot_series("B20")
    assert nut_fits(B20.default("tnut", "B20"), s) == []
    frame = tslot.box(400, 400, 400, series="B20-2020", joints="corner_bracket")
    assert frame.catalog is B20 and frame.problems() == []
    pns = {r.part_number for r in frame.bom()}
    assert {"B20-2020", "B20-BRACKET-2020", "B20-TNUT-M5", "B20-ENDCAP-2020"} <= pns
    with pytest.raises(ValueError, match="no 'anchor' for the B20 series"):
        tslot.box(400, 400, 400, series="B20-2020", joints="anchor")


def test_unique_part_numbers_across_catalogs():
    all_pn = tslot.all_profiles()
    assert len(all_pn) == len(set(all_pn))
    assert tslot.find_catalog("B20-4040").name == "b20"
    assert tslot.find_catalog("1515").name == "8020"
    with pytest.raises(ValueError, match="unknown T-slot part number"):
        tslot.find_catalog("nope")


# ------------------------------------------------------------- accessories


def test_feet_replace_bottom_caps():
    table = tslot.table(800, 500, 750, series="1010", feet="leveling")
    pn = {r.part_number: r.qty for r in table.bom() if r.part_number}
    assert pn["FOOT-1/4-20-32"] == 4
    assert pn["2015"] == 4  # leg tops only
    assert table.problems() == []
    assert table.foot_height == 14.0


def test_casters_on_a_1515_cart():
    cart = tslot.box(900, 600, 600, series="1515", feet="caster")
    casters = [a for a, _, _ in cart.accessories]
    assert len(casters) == 4 and all(c.thread == "5/16-18" for c in casters)
    assert cart.problems() == []


def test_foot_thread_mismatch_is_reported():
    table = tslot.table(800, 500, 750, series="1010", feet="leveling")
    acc, _, _ = table.accessories[0]
    acc.thread = "M8"  # as if an M8 foot had been screwed into a 1/4-20 tap
    assert any(p.kind == "fit" and "M8" in p.message for p in table.problems())


def test_unknown_sizes_fail_loudly():
    with pytest.raises(ValueError, match="no leveling foot for thread"):
        tslot.LevelingFoot("M3")
    with pytest.raises(ValueError, match="feet must be one of"):
        tslot.box(600, 400, 300, feet="wheels")
    with pytest.raises(ValueError, match="no 33 mm hinge"):
        tslot.Hinge("33")


def test_slot_facing(box_1010):
    box = box_1010
    post = next(
        i for i, m in enumerate(box.layout.members) if abs(m.basis[0][2]) > 0.99
    )
    front = box.slot_facing(post, (0, -1, 0))
    assert front.startswith("slot_")
    with pytest.raises(ValueError, match="no slot facing"):
        box.slot_facing(post, (0.6, 0.8, 0))


# ----------------------------------------------------------------- exports


def test_bom_and_cut_list_csv(box_1010):
    frame = box_1010
    rows = list(csv.DictReader(io.StringIO(frame.bom_csv())))
    assert rows[0]["category"] == "extrusion" and rows[0]["part_number"] == "1010"
    assert sum(int(r["qty"]) for r in rows if r["category"] == "extrusion") == 12
    cuts = list(csv.DictReader(io.StringIO(frame.cut_list_csv())))
    total = sum(float(r["length_mm"]) * int(r["qty"]) for r in cuts)
    assert total == pytest.approx(4793.6, abs=0.5)


def test_quote_from_a_price_list(box_1010):
    frame = box_1010
    q = frame.quote({"1010": 10.0, "3395": 3.0}, cut_fee=1.5)
    metres = 4.7936
    anchors = sum(r.qty for r in frame.bom() if r.part_number == "3395")
    assert q.total == pytest.approx(metres * 10 + anchors * 3 + 12 * 1.5, rel=1e-3)
    assert "2015" in q.missing  # end caps not priced
    assert "Total:" in q.table()


# ----------------------------------------------------------------- projects


def test_enclosure_door_opens_on_a_revolute_joint():
    closed = tslot.Enclosure(door_angle=0)
    opened = tslot.Enclosure(door_angle=90)
    j_closed = next(j for j in closed.joints if type(j).__name__ == "RevoluteJoint")
    j_open = next(j for j in opened.joints if type(j).__name__ == "RevoluteJoint")
    assert j_closed.angle.value == 0
    assert j_open.angle.value == pytest.approx(-math.pi / 2)
    assert len(closed.hinges) == 2
    pns = {r.part_number for r in closed.bom()}
    assert {"HINGE-20-M5", "HANDLE-120", "B20-2020"} <= pns


def test_workbench_bom_rolls_up():
    bench = tslot.Workbench(
        width=1200, depth=600, height=850, series="1010", joints="corner_bracket"
    )
    rows = bench.bom()
    assert any(r.category == "panel" and "shelf" not in r.description for r in rows)
    assert (
        sum(r.qty for r in rows if r.part_number and r.part_number.startswith("FOOT"))
        == 4
    )
    assert "Qty" in bench.bom_table()


def test_printer_frame_gantry_bounds():
    with pytest.raises(ValueError, match="gantry_height"):
        tslot.PrinterFrame(height=400, gantry_height=395)


# ---------------------------------------------------------- legacy API


def test_legacy_constructor_forms_still_work():
    cat = get_catalog("8020")
    spec = cat.connector("3382")
    nut = tslot.TNut(spec, cat.slot_series("10"), name="n1")
    assert nut.name.value == "n1" and nut.part_number == "3382"
    br = tslot.CornerBracket(cat.connector("4119"), gusset=True)
    assert br.gusset
    a = tslot.AnchorFastener(cat.connector("3395"), 12.7, 4.0, 2.2)
    assert a.screw_offset == 4.0
    p = tslot.Panel(100, 100, 5, "my_panel")
    assert p.name.value == "my_panel"
    frame = tslot.box(600, 400, 300, profile="1515", catalog="8020")
    assert frame.members[0].part_number == "1515"


# ----------------------------------------------------------------- examples


@pytest.mark.parametrize("name", ["showcase", "projects"])
def test_examples_build(name, capsys):
    import importlib

    mod = importlib.import_module(f"cadbuildr.frames.tslot.examples.{name}")
    scene = mod.scene()
    assert show_dag(scene)
    assert "check: OK" in capsys.readouterr().out


def test_examples_are_not_library_items(manifest):
    assert not any(".examples." in i["module"] for i in manifest["items"])


def test_workbench_casters_sit_under_their_legs():
    # the workshop_cart example: each caster's stem plate on its leg's bottom
    # end, its wheel straight below (same x, y), foot_height down to the floor
    from cadbuildr.foundation.math_utils import tf_relative_to_frame

    cart = tslot.Workbench(
        width=800,
        depth=500,
        height=850,
        series="1010",
        shelf_height=150,
        top_thickness=19,
        shelf_thickness=12,
        feet="caster",
    )
    frame = cart.main_frame

    def at(anchor):
        return tf_relative_to_frame(anchor.frame, cart.frame)[0]

    assert len(frame.accessories) == 4
    legs_xy = set()
    for caster, idx, _ in frame.accessories:
        leg = frame.members[idx]
        bottom = min(
            (at(leg.anchor(e)) for e in ("end_a", "end_b")), key=lambda p: p[2]
        )
        assert at(caster.anchor("mount")) == pytest.approx(bottom)
        floor = at(caster.anchor("floor"))
        assert floor[:2] == pytest.approx(bottom[:2])
        assert bottom[2] - floor[2] == pytest.approx(frame.foot_height)
        legs_xy.add((round(bottom[0]), round(bottom[1])))
    assert len(legs_xy) == 4  # one caster per leg
