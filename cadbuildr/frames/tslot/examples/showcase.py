"""T-slot showcase: a 1010 table with corner brackets and end caps, and a
1515 box joined with anchor fasteners, side by side, with their BOMs.

    python -m cadbuildr.frames.tslot.examples.showcase
"""

from cadbuildr.foundation import Assembly

from cadbuildr.frames import tslot


def frames():
    """The two frames: ``(table, box)``."""
    table = tslot.table(800, 500, 750, series="1010")  # corner brackets, end caps
    box = tslot.box(600, 400, 300, series="1515", joints="anchor")
    return table, box


def report(frame) -> str:
    """BOM + check result (check a frame before it joins another assembly)."""
    problems = frame.problems()
    return f"{frame.bom_table()}\ncheck: {problems or 'OK'}"


def scene() -> Assembly:
    table, box = frames()
    for name, frame in (("table", table), ("box", box)):
        print(f"\n{name}\n{report(frame)}")
    asm = Assembly()
    asm.add_component(table)
    asm.add_component(box, at=(900, 0, 0))
    return asm


if __name__ == "__main__":  # pragma: no cover
    from cadbuildr.foundation import show

    show(scene())
