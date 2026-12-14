"""Shared, read-only frames: building a frame takes 1-2 s, so tests that only
inspect one (no add_panel / add_feet / show_dag) share these."""

import pytest

from cadbuildr.frames import tslot


@pytest.fixture(scope="session")
def box_1010():
    """``tslot.box(600, 400, 300)`` (1010, anchor fasteners). Do not mutate."""
    return tslot.box(600, 400, 300, series="1010")


@pytest.fixture(scope="session")
def table_1010():
    """``tslot.table(800, 500, 750, series="1010")``. Do not mutate."""
    return tslot.table(800, 500, 750, series="1010")
