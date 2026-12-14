"""Cut list with saw kerf and stock-bar nesting.

``nest(pieces, stock=6000, kerf=3.0, trim=0.0)`` packs cut pieces into
stock bars first-fit decreasing (longest piece first, into the first bar
with room): every piece takes its length plus one kerf, except a piece that
ends exactly at the bar's end; ``trim`` is squared off each bar's start.
``frame.stock_plan()`` does it for every profile of a frame with the
catalog's stock length.

Stock lengths (``STOCK_LENGTHS``, mm), from the vendors' catalogs:

- 80/20 fractional: 242 in bars (also 120 in); metric: 6.050 m (also 3 m)
  — profile tables of the 80/20 catalog PDF
  (https://downloads.8020.net/downloads/misc/download/id/374, e.g. p. 47 /
  p. 107: "Stock Length 120", 242"" / "3 or 6.050 Meter").
- Bosch Rexroth: 6070 mm usable packing length (MGE 14.0 p. 2-2, "the
  stated length ... relates to the guaranteed usable length"),
  https://docs.rs-online.com/4b0e/A700000009494056.pdf.
- item: 6000 mm ("cut-off max. 6000 mm", item product data sheets).
- b20 (generic): 6000 mm (Estimated: the common 6 m bar of the 20 mm system).

First-fit decreasing uses at most 11/9 OPT + 6/9 bars (Dósa 2007); the
tests compare it with hand-packed cases.
"""

from __future__ import annotations

from dataclasses import dataclass, field

INCH = 25.4

STOCK_LENGTHS: dict[str, float] = {
    "8020:fractional": 242 * INCH,
    "8020:metric": 6050.0,
    "bosch": 6070.0,
    "item": 6000.0,
    "b20": 6000.0,
}

# Typical blade kerf of a carbide aluminium saw blade, mm (Estimated: 80/20
# and item cut with ~3 mm blades; pass your saw's kerf).
DEFAULT_KERF = 3.0


class CutPlanError(ValueError):
    """A piece longer than the usable stock, or bad nesting inputs."""


@dataclass
class Bar:
    """One stock bar: the pieces cut from it (label, length) in order."""

    profile: str
    stock: float
    kerf: float
    trim: float
    pieces: list[tuple[str, float]] = field(default_factory=list)

    @property
    def used(self) -> float:
        """Length consumed: trim + pieces + one kerf per cut."""
        total = self.trim + sum(length for _, length in self.pieces)
        return min(total + self.kerf * len(self.pieces), self.stock)

    @property
    def offcut(self) -> float:
        """What is left of the bar after the last cut (0 when used up)."""
        return max(self.stock - self.used, 0.0)

    def room(self, length: float) -> bool:
        left = self.stock - self.trim - sum(p + self.kerf for _, p in self.pieces)
        # the last piece may end at the bar's end (no kerf after it)
        return length <= left + 1e-9


@dataclass
class CutPlan:
    """Bars per profile, with totals."""

    bars: list[Bar]
    kerf: float

    def for_profile(self, profile: str) -> list[Bar]:
        return [b for b in self.bars if b.profile == profile]

    @property
    def n_bars(self) -> int:
        return len(self.bars)

    def bar_count(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for b in self.bars:
            out[b.profile] = out.get(b.profile, 0) + 1
        return out

    @property
    def cut_length(self) -> float:
        return sum(p for b in self.bars for _, p in b.pieces)

    @property
    def kerf_loss(self) -> float:
        return sum(b.kerf * len(b.pieces) for b in self.bars)

    @property
    def offcut(self) -> float:
        return sum(b.offcut for b in self.bars)

    @property
    def utilization(self) -> float:
        """Cut length / stock bought."""
        stock = sum(b.stock for b in self.bars)
        return self.cut_length / stock if stock else 0.0

    def table(self) -> str:
        lines = [
            "Bar  Profile        Stock mm  Pieces (mm)                       Offcut mm"
        ]
        for i, b in enumerate(self.bars, 1):
            cuts = " + ".join(f"{p:g}" for _, p in b.pieces)
            lines.append(
                f"{i:<4} {b.profile:<14} {b.stock:>8.0f}  {cuts:<33} {b.offcut:>9.1f}"
            )
        lines.append(
            f"{self.n_bars} bars, {self.cut_length / 1000:.3f} m cut, kerf "
            f"{self.kerf:g} mm ({self.kerf_loss:.0f} mm), offcut "
            f"{self.offcut / 1000:.3f} m, utilization {self.utilization:.1%}"
        )
        return "\n".join(lines)

    def csv(self) -> str:
        rows = ["bar,profile,stock_mm,piece,length_mm"]
        for i, b in enumerate(self.bars, 1):
            for label, p in b.pieces:
                rows.append(f"{i},{b.profile},{b.stock:.1f},{label},{p:.1f}")
            rows.append(f"{i},{b.profile},{b.stock:.1f},offcut,{b.offcut:.1f}")
        return "\n".join(rows) + "\n"


def nest(
    pieces: list[tuple[str, float]] | list[float],
    stock: float = 6000.0,
    kerf: float = DEFAULT_KERF,
    trim: float = 0.0,
    profile: str = "",
) -> CutPlan:
    """Pack ``pieces`` (lengths, or ``(label, length)``) into bars of
    ``stock`` mm, first-fit decreasing, ``kerf`` mm per cut and ``trim`` mm
    squared off each bar's start. Raises ``CutPlanError`` for a piece longer
    than the usable bar or bad inputs."""
    if stock <= 0:
        raise CutPlanError(f"stock length must be > 0 mm, got {stock}")
    if kerf < 0 or trim < 0:
        raise CutPlanError(f"kerf and trim must be >= 0, got {kerf} / {trim}")
    items = [
        (p if isinstance(p, tuple) else (f"piece_{i + 1}", float(p)))
        for i, p in enumerate(pieces)
    ]
    for label, length in items:
        if not length > 0:
            raise CutPlanError(f"{label}: length must be > 0 mm, got {length}")
        if length > stock - trim + 1e-9:
            raise CutPlanError(
                f"{label} ({length:g} mm) is longer than the usable stock "
                f"({stock:g} mm bar - {trim:g} mm trim): order it as a special length"
            )
    bars: list[Bar] = []
    for label, length in sorted(items, key=lambda x: -x[1]):
        for b in bars:
            if b.room(length):
                b.pieces.append((label, length))
                break
        else:
            bars.append(Bar(profile, stock, kerf, trim, [(label, length)]))
    return CutPlan(bars, kerf)


def stock_length(catalog_name: str, unit_system: str) -> float:
    """The catalog's standard stock bar (``STOCK_LENGTHS``)."""
    if catalog_name == "8020":
        return STOCK_LENGTHS[f"8020:{unit_system}"]
    if catalog_name in STOCK_LENGTHS:
        return STOCK_LENGTHS[catalog_name]
    raise CutPlanError(
        f"no stock length known for catalog {catalog_name!r}; pass stock="
    )


def frame_stock_plan(
    frame, stock: float | None = None, kerf: float = DEFAULT_KERF, trim: float = 0.0
) -> CutPlan:
    """Nest every member of ``frame`` per profile (stock from the catalog
    unless ``stock`` is given)."""
    by_profile: dict[str, list[tuple[str, float]]] = {}
    series_of: dict[str, str] = {}
    for m in frame.layout.members:
        pn = m.profile.part_number
        by_profile.setdefault(pn, []).append((m.name, round(m.cut_length, 3)))
        series_of[pn] = m.profile.series.unit_system
    bars: list[Bar] = []
    for pn, items in by_profile.items():
        s = stock or stock_length(frame.catalog.name, series_of[pn])
        bars += nest(items, s, kerf, trim, profile=pn).bars
    return CutPlan(bars, kerf)
