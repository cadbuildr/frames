"""T-slot projects: a 2020 printer enclosure with its door open, a 1515
workbench on leveling feet with a price estimate, and a T-nut connected to a
member slot (interfaces, no coordinates).

    python -m cadbuildr.frames.tslot.examples.projects
"""

from cadbuildr.foundation import Assembly

from cadbuildr.frames import tslot

#: An example price list (yours goes here: the library ships no prices).
PRICES = {"1515": 30.0, "3360": 4.5, "FOOT-5/16-18-40": 12.0}


def enclosure(door_angle: float = 60.0):
    """Box frame + panels, door on a revolute joint."""
    return tslot.Enclosure(500, 500, 550, series="B20-2020", door_angle=door_angle)


def workbench():
    return tslot.Workbench(1500, 750, 900, series="1515")


def fixture() -> Assembly:
    """A T-nut sliding in a slot: planar joint, dx along the slot."""
    asm = Assembly()
    rail = tslot.extrusion("1010", 400)
    asm.ground(rail)
    nut = tslot.TNut("3382")
    asm.connect(nut.interface("seat"), rail.interface("slot_top_0"), dx=120.0)
    return asm


def scene() -> Assembly:
    enc, bench, fix = enclosure(), workbench(), fixture()
    print(enc.bom_table())
    print("check:", enc.problems() or "OK")
    q = bench.main_frame.quote(PRICES, cut_fee=2.0)
    print(q.table())
    print(bench.main_frame.cut_list_csv())
    asm = Assembly()
    asm.add_component(enc)
    asm.add_component(bench, at=(1200, 0, 0))
    asm.add_component(fix, at=(0, -800, 0))
    return asm


if __name__ == "__main__":  # pragma: no cover
    from cadbuildr.foundation import show

    show(scene())
