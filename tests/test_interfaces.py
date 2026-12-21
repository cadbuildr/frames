"""Tests for cadbuildr.frames typed Interface subclasses and @mate_rule contracts."""

import pytest

from cadbuildr.foundation import Assembly
from cadbuildr.foundation.interfaces import IncompatibleInterfaces, find_rule
from cadbuildr.frames import (
    CornerGusset,
    EndCap as FrameEndCapConfig,
    EndCapInterface,
    ExtrusionEnd,
    GussetSeat,
    TSlotChannel,
    TSlotNut,
    TriangularGusset,
    TubeEndCap,
    tslot,
)
from cadbuildr.frames.interfaces import EndCap as EndCapIface


def test_interface_exports_and_backwards_compat():
    assert EndCapInterface is EndCapIface
    assert FrameEndCapConfig is not EndCapIface
    assert FrameEndCapConfig(3.0).thickness == 3.0
    assert find_rule("TSlotChannel", "TSlotNut") is not None
    assert find_rule("TSlotChannel", "GussetSeat") is not None
    assert find_rule("ExtrusionEnd", "EndCap") is not None


def test_tslot_channel_to_tslot_nut_matching_and_mismatch():
    bar = tslot.extrusion("1010", 300)
    nut_ok = tslot.TNut("3382")  # 10 series
    nut_bad = tslot.TNut("3278")  # 15 series

    asm = Assembly()
    asm.ground(bar)
    asm.connect(nut_ok.interface("tslot_nut"), bar.interface("channel_slot_top_0"), dx=80.0)
    assert len(asm.joints) == 1
    assert type(asm.joints[0]).__name__ == "PlanarJoint"

    asm_bad = Assembly()
    asm_bad.ground(bar)
    with pytest.raises(IncompatibleInterfaces):
        asm_bad.connect(nut_bad.interface("tslot_nut"), bar.interface("channel_slot_top_0"))


def test_tslot_channel_to_gusset_seat():
    bar_15 = tslot.extrusion("1515", 400)
    bracket_15 = tslot.CornerBracket("4302")  # 15 series
    bracket_10 = tslot.CornerBracket("4119")  # 10 series

    asm = Assembly()
    asm.ground(bar_15)
    asm.connect(bracket_15.interface("gusset_a"), bar_15.interface("channel_slot_top_0"), dx=50.0)
    assert len(asm.joints) == 1

    asm_bad = Assembly()
    asm_bad.ground(bar_15)
    with pytest.raises(IncompatibleInterfaces):
        asm_bad.connect(bracket_10.interface("gusset_a"), bar_15.interface("channel_slot_top_0"))

    # Generic gussets (TriangularGusset / CornerGusset) carry unsized GussetSeat
    tri = TriangularGusset(80, 6)
    corner = CornerGusset(80, 30, 6)
    asm_gen = Assembly()
    asm_gen.ground(bar_15)
    asm_gen.connect(tri.interface("gusset_seat"), bar_15.interface("channel_slot_right_0"))
    asm_gen.connect(corner.interface("gusset_seat"), bar_15.interface("channel_slot_left_0"))
    assert len(asm_gen.joints) == 2


def test_extrusion_end_to_end_cap_matching_and_mismatch():
    bar_1010 = tslot.extrusion("1010", 300)
    cap_1010 = tslot.EndCap("2015")  # 1010 end cap
    cap_1515 = tslot.EndCap("2030")  # 1515 end cap

    asm = Assembly()
    asm.ground(bar_1010)
    asm.connect(cap_1010.interface("end_cap"), bar_1010.interface("extrusion_end_b"))
    assert len(asm.joints) == 1
    assert type(asm.joints[0]).__name__ == "RigidJoint"

    asm_bad = Assembly()
    asm_bad.ground(bar_1010)
    with pytest.raises(IncompatibleInterfaces):
        asm_bad.connect(cap_1515.interface("end_cap"), bar_1010.interface("extrusion_end_b"))

    # TubeEndCap carries matching EndCap interface
    tube_cap = TubeEndCap("SHS 40x40x3")
    assert any(i.type.value == "EndCap" for i in tube_cap.interfaces)
