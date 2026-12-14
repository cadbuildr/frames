"""0.4.0 layout: cadbuildr-tslot lives in cadbuildr.frames.tslot."""

import importlib
import subprocess
import sys
import warnings


def test_old_tslot_import_points_at_the_new_modules():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        old = importlib.import_module("cadbuildr.tslot")
    assert old is importlib.import_module("cadbuildr.frames.tslot")
    for sub in ("builders", "catalogs.c8020", "examples.showcase"):
        assert importlib.import_module(
            f"cadbuildr.tslot.{sub}"
        ) is importlib.import_module(f"cadbuildr.frames.tslot.{sub}")
    from cadbuildr.tslot import TSlotBox
    from cadbuildr.frames.tslot import TSlotBox as NewTSlotBox

    assert TSlotBox is NewTSlotBox
    assert (
        any(issubclass(w.category, DeprecationWarning) for w in caught)
        or "cadbuildr.tslot" in sys.modules
    )


def test_old_tslot_import_warns_in_a_fresh_interpreter():
    code = (
        "import warnings\n"
        "with warnings.catch_warnings(record=True) as w:\n"
        "    warnings.simplefilter('always')\n"
        "    from cadbuildr import tslot\n"
        "assert tslot.__name__ == 'cadbuildr.frames.tslot', tslot.__name__\n"
        "assert any(issubclass(x.category, DeprecationWarning) for x in w), w\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_frames_import_does_not_pull_in_tslot():
    code = (
        "import sys, cadbuildr.frames as f\n"
        "f.Frame; f.SquareTube\n"
        "assert 'cadbuildr.frames.tslot' not in sys.modules, 'tslot imported'\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_item_ids():
    from cadbuildr.frames.catalog import RectangularFrame
    from cadbuildr.frames.tslot import TNut, TSlotBox

    assert TSlotBox.__library_item__.id == "frames.tslot:TSlotBox"
    assert TNut.__library_item__.id == "frames.tslot:TNut"
    assert RectangularFrame.__library_item__.id == "frames:RectangularFrame"
