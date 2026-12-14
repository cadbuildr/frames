"""Bill of materials for a ``TSlotFrame``: extrusions by cut length (from
the frames cut list), connectors by catalog part number, machining
operations and panels, with totals."""

from __future__ import annotations

import csv
import io
from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .catalog import INCH

if TYPE_CHECKING:  # pragma: no cover
    from .frame import TSlotFrame

FASTENER_KINDS = ("tnut", "screw", "cap_screw", "anchor")


@dataclass(frozen=True)
class BomRow:
    """One BOM line. ``category``: ``extrusion`` | ``connector`` |
    ``machining`` | ``panel``. ``cut_length`` (mm) for extrusions,
    ``weight`` (kg, all pieces of the row) when the catalog lists it."""

    item: int
    category: str
    part_number: str | None
    description: str
    qty: int
    cut_length: float | None = None
    weight: float | None = None


def _fmt_len(mm: float, fractional: bool) -> str:
    return f"{mm:.1f} mm ({mm / INCH:.3f} in)" if fractional else f"{mm:.1f} mm"


def bom_rows(frame: "TSlotFrame") -> list[BomRow]:
    rows: list[BomRow] = []
    by_pn = {m.profile.designation: m.profile for m in frame.layout.members}
    for r in frame.cut_list():
        prof = by_pn[r.profile]
        fractional = prof.series.unit_system == "fractional"
        rows.append(
            BomRow(
                0,
                "extrusion",
                r.profile,
                f"{prof.spec.description}, cut to {_fmt_len(r.length, fractional)}",
                r.count,
                r.length,
                prof.weight_per_m * r.length / 1000.0 * r.count,
            )
        )
    groups: "OrderedDict[str, list]" = OrderedDict()
    for c in frame.hardware():
        groups.setdefault(c.part_number, []).append(c)
    for pn, items in groups.items():
        spec = items[0].spec
        w = spec.weight * len(items) if spec.weight is not None else None
        rows.append(BomRow(0, "connector", pn, spec.description, len(items), None, w))
    ops: "OrderedDict[str, int]" = OrderedDict()
    for rec in frame.joint_rule.records:
        for op in rec.machining:
            ops[op] = ops.get(op, 0) + 1
    for op, n in ops.items():
        rows.append(BomRow(0, "machining", None, op, n))
    panels: "OrderedDict[str, int]" = OrderedDict()
    for p in frame.panels:
        panels[p.description] = panels.get(p.description, 0) + 1
    for desc, n in panels.items():
        rows.append(BomRow(0, "panel", None, desc, n))
    return [
        BomRow(
            i + 1,
            r.category,
            r.part_number,
            r.description,
            r.qty,
            r.cut_length,
            r.weight,
        )
        for i, r in enumerate(rows)
    ]


def totals(frame: "TSlotFrame") -> dict:
    """Extrusion length per profile (mm), connector / fastener counts and
    the known weight (kg)."""
    rows = bom_rows(frame)
    length: "OrderedDict[str, float]" = OrderedDict()
    for r in rows:
        if r.category == "extrusion":
            length[r.part_number] = (
                length.get(r.part_number, 0.0) + r.cut_length * r.qty
            )
    fasteners = sum(1 for c in frame.hardware() if c.kind in FASTENER_KINDS)
    connectors = sum(r.qty for r in rows if r.category == "connector")
    weight = sum(r.weight for r in rows if r.weight is not None)
    return {
        "extrusion_length": dict(length),
        "connectors": connectors,
        "fasteners": fasteners,
        "weight": weight,
    }


def format_bom(frame: "TSlotFrame") -> str:
    rows = bom_rows(frame)
    header = ("Item", "Qty", "Part #", "Description")
    lines = [header] + [
        (str(r.item), str(r.qty), r.part_number or "-", r.description) for r in rows
    ]
    widths = [max(len(row[c]) for row in lines) for c in range(len(header))]
    out = [
        "  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip()
        for row in lines
    ]
    out.insert(1, "  ".join("-" * w for w in widths))
    t = totals(frame)
    out.append("")
    for pn, mm in t["extrusion_length"].items():
        out.append(f"Total {pn}: {mm:.1f} mm ({mm / 1000:.3f} m)")
    out.append(f"Connectors: {t['connectors']} pieces ({t['fasteners']} fasteners)")
    out.append(f"Weight (catalog values): {t['weight']:.2f} kg")
    return "\n".join(out)


# ------------------------------------------------------------------ exports


def _csv(rows: list[list[object]]) -> str:
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def bom_csv(frame: "TSlotFrame") -> str:
    """The BOM as CSV with a header row."""
    out: list[list[object]] = [
        [
            "item",
            "category",
            "part_number",
            "description",
            "qty",
            "cut_length_mm",
            "weight_kg",
        ]
    ]
    for r in bom_rows(frame):
        out.append(
            [
                r.item,
                r.category,
                r.part_number or "",
                r.description,
                r.qty,
                "" if r.cut_length is None else f"{r.cut_length:.1f}",
                "" if r.weight is None else f"{r.weight:.3f}",
            ]
        )
    return _csv(out)


def cut_list_csv(frame: "TSlotFrame") -> str:
    """Saw list as CSV: profile, length (mm, in), qty, end cuts."""
    out: list[list[object]] = [["profile", "length_mm", "length_in", "qty", "ends"]]
    for r in frame.cut_list():
        out.append(
            [
                r.profile,
                f"{r.length:.1f}",
                f"{r.length / INCH:.3f}",
                r.count,
                " / ".join(getattr(r, "end_cuts", ()) or ()),
            ]
        )
    return _csv(out)


@dataclass(frozen=True)
class QuoteLine:
    """One priced BOM line (``unit``: ``each`` or ``m`` of extrusion)."""

    part_number: str | None
    description: str
    qty: int
    unit: str
    amount: float
    unit_price: float | None
    total: float | None


@dataclass(frozen=True)
class Quote:
    """A cost estimate from a user-supplied price list."""

    lines: tuple[QuoteLine, ...]
    cut_fee_total: float
    currency: str

    @property
    def missing(self) -> list[str]:
        """Part numbers (or descriptions) with no price."""
        return [
            ln.part_number or ln.description
            for ln in self.lines
            if ln.unit_price is None
        ]

    @property
    def total(self) -> float:
        priced = sum(ln.total for ln in self.lines if ln.total is not None)
        return priced + self.cut_fee_total

    def table(self) -> str:
        rows = [("Qty", "Part #", "Description", "Unit price", "Total")]
        for ln in self.lines:
            amount = f"{ln.amount:.3f} m" if ln.unit == "m" else str(ln.qty)
            rows.append(
                (
                    amount,
                    ln.part_number or "-",
                    ln.description,
                    "-" if ln.unit_price is None else f"{ln.unit_price:.2f}/{ln.unit}",
                    "-" if ln.total is None else f"{ln.total:.2f}",
                )
            )
        widths = [max(len(r[c]) for r in rows) for c in range(5)]
        out = ["  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
        out.insert(1, "  ".join("-" * w for w in widths))
        if self.cut_fee_total:
            out.append(f"Cutting: {self.cut_fee_total:.2f}")
        out.append(f"Total: {self.total:.2f} {self.currency}")
        if self.missing:
            out.append("No price for: " + ", ".join(self.missing))
        return "\n".join(out)


def quote(
    frame: "TSlotFrame", prices: dict, cut_fee: float = 0.0, currency: str = "USD"
) -> Quote:
    """Price the BOM with ``prices`` (part number -> unit price; extrusions:
    price per metre; rows without a part number (panels, machining) are
    looked up by their description)."""
    lines: list[QuoteLine] = []
    pieces = 0
    for r in bom_rows(frame):
        if r.category == "extrusion":
            metres = (r.cut_length or 0.0) * r.qty / 1000.0
            pieces += r.qty
            price = prices.get(r.part_number)
            total = None if price is None else price * metres
            lines.append(
                QuoteLine(
                    r.part_number, r.description, r.qty, "m", metres, price, total
                )
            )
            continue
        price = prices.get(r.part_number or r.description)
        total = None if price is None else price * r.qty
        lines.append(
            QuoteLine(
                r.part_number, r.description, r.qty, "each", float(r.qty), price, total
            )
        )
    return Quote(tuple(lines), cut_fee * pieces, currency)
