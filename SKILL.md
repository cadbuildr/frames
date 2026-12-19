---
name: cadbuildr-frames
description: How to build welded / structural frames (weldments) with cadbuildr.frames — standard sections (EN 10219 SHS/RHS/CHS, ASTM A500 HSS, angle, UPN, IPE, HEA, AISC W, bar, lumber) swept along a skeleton of centre lines, miter / butt / coped corners, gussets, end caps, bolt-hole rows, cut list, weight and stock plan, member anchors/interfaces to mate parts onto a frame, ready-made parametric frames (table/workbench, shelving, ladder/chassis, gate), the connector hook for joint hardware, and aluminium T-slot (80/20, 2020 / 20 mm system, Bosch Rexroth, item) framing with cadbuildr.frames.tslot — box / table / rectangle frames, TSlotFrame on a skeleton, catalog profiles and connector part numbers, feet / casters, doors, projects, TSlot interfaces + connect, BOM / CSV / quote, check() and the errors it raises.
---

# cadbuildr-frames

Structural frames as a library on `cadbuildr.foundation` (the Onshape
Frame / Frame trim / Gusset / End cap / Cut list features). You give a
SKELETON of line / arc segments (the profiles' CENTRE LINES) and a profile;
the library sweeps every member, trims the corners and reports the cut
list. **Never extrude, position, trim or `translate()` tubes by hand** —
lay the skeleton out where the frame belongs. Each member is its own `Part`
inside the frame `Assembly`, placed by a joint, so BOMs and exports see
real cut pieces. For aluminium T-slot (80/20) framing use `cadbuildr.frames.tslot`
(section below: `cadbuildr.frames.tslot`), which is built on this library.

## Fastest path: a parametric frame

```python
from cadbuildr.foundation import show
from cadbuildr.frames import TableFrame

bench = TableFrame(width=1500, depth=700, height=900, section="SHS 40x40x3",
                   shelf_height=150, feet="base_plate")   # or "end_cap" / "none"
bench.member("member_1").drill("top", size="M8", count=6, margin=80)
print(bench.cut_list_table()); print(f"{bench.weight():.1f} kg")
print(bench.stock_plan(stock_length=6000, kerf=3).table())
show(bench)
```

| Class | What | Key inputs |
|---|---|---|
| `RectangularFrame` | flat frame in XY, centred | `width, depth, section, corner="miter"/"butt", gussets` |
| `TableFrame` | table / workbench base, floor at z=0, top face at `height` | `width, depth, height, section, shelf_height, feet` |
| `ShelvingFrame` | 4 posts + a rail rectangle per level | `width, depth, height, levels, bottom, section` |
| `LadderFrame` | 2 rails along X + rungs (ladder, trailer chassis, cart) | `length, width, rungs, section, rung_section` |
| `GateFrame` | gate leaf in XZ, bottom-left at origin | `width, height, section, infill="pickets"/"brace"/"none", pickets` |

`section` is a designation string: `"SHS 40x40x3"`, `"RHS 80x40x3"`,
`"CHS 48.3x3.2"`, `"L50x50x5"`, `"UPN100"`, `"IPE100"`, `"HSS2x2x1/8"`,
`"Lumber 2x4"`… (`cadbuildr.frames.catalog.SECTIONS` lists the widget
options). All of them are `Frame`s.

## Custom frames: `Frame(skeleton, profile, ...)`

```python
from cadbuildr.frames import Frame, Line3D, polyline, EndCap, standard_profile

corners = [(-300, -200), (300, -200), (300, 200), (-300, 200)]
top = polyline([(x, y, 700) for x, y in corners], closed=True)
legs = [Line3D((x, y, 700), (x, y, 0)) for x, y in corners]
frame = Frame(top + legs, standard_profile("SHS", "40x40x3"), corner="butt",
              end_caps=EndCap(thickness=3))
```

- Skeleton (mm): `Line3D(start, end)`, `Arc3D(start, through, end)` (bent
  member); helpers `rectangle(width, depth, center=...)`,
  `polyline(points, closed=False)`, `box_edges(width, depth, height)`,
  `offset_skeleton(segments, (dx, dy, dz))` — concatenate lists with `+`.
  Segments sharing an end point are joined; an end lying inside another
  straight member is a T-junction (rails at mid-height of posts work).
- `profile=` one profile or a list with one per segment.
- `corner=`: `"miter"` (default, bisector cut), `"butt"` (the longer member
  runs through, the other is trimmed to its face; ties: first segment; an
  arc always runs through), `"coped"` (as butt, cut to the through member's
  outer shape — round tube onto round tube). 3+ members at a node: the
  longest runs through. Collinear ends: continuous. Free ends: square.
- `up=(x, y, z)`: which side the profile's v axis faces (default: the plane
  normal of a planar skeleton, else +Z; posts parallel to up use +X).

## Profiles

Standard sizes (prefer these — real stock, real designations in the cut
list): `standard_profile(family, size)` with family `SHS`, `RHS`, `CHS`,
`HSS`, `L`, `UPN`, `IPE`, `HEA`, `W`, `FL` (flat), `RD` (round bar),
`LUMBER`; or `profile_from_designation("IPE200")`. Tables in
`cadbuildr.frames.standards` (`EN10219_SHS`, `IPE`, `AISC_W`…). Unknown
size -> `UnknownSectionError` listing the known ones.

Free dimensions: `SquareTube(size, wall)`, `RectTube(width, height, wall)`,
`RoundTube(diameter, wall)`, `RoundBar(d)`, `RectBar(w, h)`,
`Angle(w, h, t)`, `Channel(height, width, web, flange)`,
`IBeam(height, width, web, flange)`, `Lumber("2x4")`. `u` (first dim) lies
across the member in the frame's plane, `v` towards `up`. Every profile has
`area` (mm^2) and `mass_per_m(density)` (kg/m).

## Single members (to mate into your own assembly)

`SquareTubeMember(size="40x40x3", length=1000, hole_count=0, hole_size="M8",
hole_face="top", hole_margin=50)` — same for `RectTubeMember`,
`RoundTubeMember`, `HSSMember`, `AngleMember`, `ChannelMember`, `IPEMember`,
`HEAMember`, `WideFlangeMember`, `FlatBarMember`, `RoundBarMember`,
`LumberMember`, or `standard_member("IPE", "IPE200", 3000)`. Along +X from
`end_a` (x=0) to `end_b`.

## Anchors and interfaces — mate parts onto members

Every member (in a `Frame` or standalone) has, in local coordinates (start
node at origin, +X along the member):

- `end_a`, `end_b`: material ends, +Z outward — `PlaneFace`.
- `face_top`, `face_bottom`, `face_left`, `face_right` (straight members):
  outside of the profile at `end_a`, +Z out of the face, +X along the
  member — `PlaneFace`. `anchor("face_top").offset([d, 0, 0], name="x")`
  is a point `d` mm along the face.
- `axis`: at `end_a`, +Z along the member — `Shaft(d)` on round tube / bar.
- `node_a`, `node_b`: the skeleton nodes.

```python
scene = Assembly(); scene.ground(frame)
scene.connect(bracket.interface("seat"), frame.member(0).interface("face_top"))
```

`frame.member(i_or_name)`, `frame.members`, `frame.gussets`, `frame.end_caps`.
Use `connect` / joints, not `add_component(tf=...)`; `frame.check()` should
report no `coordinates` issues.

## Holes, plates

- `member.drill(face="top", size="M8", count=4, margin=50)` — also
  `at=[...]` (mm from `end_a`), `count=` + `pitch=` (centred), `diameter=`,
  `offset=` (across the face), `through=True` (both walls). Returns anchors
  `hole_0…`, each a `ScrewHole(size)` interface (stdlib screws mate here).
  Or `Frame(..., holes=[HolePattern(member=0, face="top", size="M8",
  count=4, margin=50)])`.
- `BasePlate(width, depth, thickness, hole_size, hole_inset)`: foot plate;
  `connect(plate.interface("top"), leg.interface("end_b"))`; holes
  `hole_0..3` are `ScrewHole`s (anchor bolts).
- `TriangularGusset(size, thickness, chamfer)` free-standing; inside a frame
  use `gussets=[Gusset(at=(x, y, z), size=60, thickness=5,
  position="center"/"top"/"bottom")]` (TWO-member corners only).
- `end_caps=EndCap(thickness=3)` on every free end (cut lengths unchanged).

## Cut list, weight, stock

- `frame.cut_list()` -> `CutListItem` rows (`profile`, `length` long point
  to long point, `end_angles` from square, `end_cuts`, `count`, `members`,
  `bend_radius`); `frame.cut_list_table()` prints them.
- `frame.weight(density=STEEL_DENSITY)` kg (also `ALUMINIUM_DENSITY`,
  `STAINLESS_DENSITY`, `SOFTWOOD_DENSITY`); `frame.total_length()` per
  profile.
- `frame.stock_plan(stock_length=6000, kerf=3)` -> `StockPlan` (`.count()`,
  `.utilisation`, `.table()`); `STOCK_LENGTH_20FT` / `_24FT` for US stock.

## Equipment skids

```python
from cadbuildr.frames import SkidBase

base = SkidBase(length=3600, width=1800, section="UPN160", cross_at=(900, 1600, 2490, 3210),
                design_mass_kg=1100, sling_angle_deg=60)
base.cut_list(); base.mass_kg(); base.lift()   # LiftCheck: kN per lug, BTH-1 capacities
```

Top of steel is z = 0; equipment grounds on it at `mounts()`. Set
`design_mass_kg` to the loaded mass: `check()` reports `skid.lifting_lug`
(lug over capacity) and `skid.sling_angle` (slings flatter than 45 deg).

## Connector hook (joint hardware)

`Frame(..., connector=rule)` is called once per junction before members
are added: return `Connection(components=[Placed(part, transform)],
machining=[(end, fn)])` or `None`. Subclass `ConnectorRule` (`connect`,
optional `choose_through` — e.g. make posts run through — and
`prepare_member`) or pass a callable `connector(junction)`.
`Junction.kind` is `free` / `continuous` / `corner` / `tee` / `multi`;
`junction.through`, `junction.butting`, `junction.ends` (each `JunctionEnd`
has `member`, `which`, `into`, `basis`, `cut`).
`basis_transform(junction.node, end.basis)` places hardware at a joint.

## Errors (it fails loudly, never silently)

`ValueError` naming the members for: overlapping members, a coped member
wider than its host, an arc that would need cutting back, a gusset on
something that is not a two-member corner, a profile list of the wrong
length, a hole running off its member / face, a shelf outside the legs.
Not supported yet: T-junctions onto arcs, mitering two non-tangent arcs,
weld beads, holes on bent members.

## T-slot framing: `cadbuildr.frames.tslot`

Formerly the `cadbuildr-tslot` package (`from cadbuildr import tslot`
still works for one release, with a DeprecationWarning). Library item ids
are `frames.tslot:<Class>` (`frames.tslot:TSlotBox`).

T-slot framing from catalog data on top of `cadbuildr.foundation` +
the frames above. You give sizes and a profile; the library cuts the
members, places the hardware and writes the BOM. Never position extrusions,
brackets, nuts or feet by hand.

```python
from cadbuildr.foundation import show
from cadbuildr.frames import tslot
```

### Pick the entry point

1. **A box, a table or a flat frame** — one line, OUTER dimensions in mm
   (X, Y, Z; standing on z = 0, feet not included):
   - `tslot.table(800, 500, 750, series="1010")` — 4 legs + top rails,
     corner brackets, capped feet. Options: `joints=`, `shelf_height=`,
     `top_thickness=`, `end_caps=`, `feet="leveling" | "caster"`.
   - `tslot.box(600, 400, 300, series="1515", joints="anchor")` — 12 members.
   - `tslot.rectangle_frame(500, 700, series="1010", cross_members=1)` — flat
     in XY (a base, a door, a panel frame).
   The classes `TSlotTable`, `TSlotBox`, `TSlotRectangle` take the same
   arguments (they are the library configurables the viewer edits).
2. **A whole project** — `tslot.Workbench(1500, 750, 900, series="1515")`,
   `tslot.Enclosure(500, 500, 550, series="B20-2020", door_angle=30)` (door on
   a revolute joint), `tslot.PrinterFrame(400, 400, 450, gantry_height=380)`.
   `project.bom_table()`, `project.check()`, `project.main_frame`.
3. **Any other shape** — `tslot.TSlotFrame(skeleton, profile="1010",
   joints="corner_bracket")` with a `cadbuildr.frames` skeleton
   (`Line3D`, `rectangle`, `polyline`, `box_edges`) on the profiles' CENTRE
   LINES. Vertical members run through; others butt onto their faces.
4. **One piece** — `tslot.extrusion("1515", 600)`, `tslot.part("4119")`,
   `tslot.TNut("3382")`, `tslot.CornerBracket("B20-BRACKET-2020")`,
   `tslot.LevelingFoot("M8")`, `tslot.Caster("75", "M8")`, `tslot.Hinge("30")`,
   `tslot.DoorHandle("120")`, `tslot.Panel(600, 400, 6)`. `Hinge(size, thread,
   angle=)` is an assembly (two leaves on a revolute joint); `LevelingFoot`,
   `Caster`, `DoorHandle` are envelopes (keep-out bodies).

`series=` / `profile=` take a catalog PROFILE part number ("10" is a slot
series and raises a ValueError naming the profiles to use); the frame's hardware comes
from that profile's catalog:
- 80/20 (`"8020"`): `1010 1020 1030 2020` (10 series, inch), `1515 1530
  1545 3030` (15 series), `20-2020 20-2040 25-2525 30-3030 40-4040 45-4545`
  (metric). 80/20's `"2020"` is 2 x 2 INCH.
- Generic 20 mm / 6 mm slot (`"b20"`, the 3D-printer / CNC "2020" world):
  `B20-2020 B20-2040 B20-2060 B20-2080 B20-4040 B20-4080`. Brackets only
  (no anchor fasteners): use `joints="corner_bracket"` or `"gusset"`.
`tslot.all_profiles()` lists them all.

`joints=`: `"anchor"` (hidden anchor fastener + counterbore machining),
`"corner_bracket"`, `"gusset"`, `"plate"` (L / T joining plates on the free
outer faces; needs a catalog plate: 10 / 15 series), `"end_fastener"`
(screw through an access hole into the tapped end; single-cell butting
profiles only), or `None`. Two end fasteners into one post at the same node
collide: `check()` reports it, use brackets / plates there. Metric 80/20 series have no
anchor / 2-hole bracket: use `"gusset"` on 40-4040 or `None`.

### Results

```python
print(frame.bom_table())    # part numbers, qty, cut lengths, totals, weight
rows = frame.bom()          # BomRow(item, category, part_number, description, qty, cut_length, weight)
print(frame.cut_list_table())
csv_text = frame.bom_csv()  # also frame.cut_list_csv()
q = frame.quote({"1010": 12.0, "4119": 4.5}, cut_fee=1.0)  # YOUR prices; extrusions per metre
print(q.table(), q.missing)
assert frame.check() == []  # or frame.check(strict=True)
frame.check(load=500)       # + "deflection" problems (N per horizontal member, or {idx: N})
r = frame.deflection(3, 500, case="uniform")   # r.deflection, r.allowed, r.ok
tslot.deflection("1020", span=1000, load=300)  # mm; tslot.max_load(profile, span)
show(frame)
```

Call `frame.check()` BEFORE adding the frame to another assembly (projects
do it for you and `project.check()` returns the result).

### Rules (the code enforces them)

- Members must be perpendicular where they meet, and a butting member must
  land on a SLOT LINE of the member it meets (1020 faces have two slots, at
  ±12.7 mm): otherwise `ValueError: ... lands between the slots of ...`.
- One-liner sizes must exceed twice the profile size.
- Unknown part numbers / sizes raise `ValueError` listing the valid ones.
- `check()` problems: `length` (member too short for its counterbores /
  bracket legs), `fit` (nut / screw too big for the slot, foot stem thread
  not the profile's end tap), `interference` (hardware collisions, e.g. a
  panel on capped leg tops — use `table(top_thickness=...)`, which leaves the
  leg tops uncapped), `catalog` (no end cap listed for a profile).

### Mating your own parts: interfaces + connect

Every slot of an extrusion / frame member is a `TSlot(series, slot)`
interface (`slot` = nominal opening, mm); ends are `PlaneFace`. Connect, do
not place by coordinates:

```python
from cadbuildr.foundation import Assembly
asm = Assembly()
rail = tslot.extrusion("B20-2040", 500)
asm.ground(rail)
asm.connect(tslot.TNut("B20-TNUT-M5").interface("seat"), rail.interface("slot_right_0"), dx=120)
asm.connect(tslot.CornerBracket("B20-BRACKET-2020").interface("face_a"), rail.interface("slot_left_0"), dx=250)
asm.connect(tslot.Panel(400, 150, 4).interface("back"), rail.interface("slot_bottom_0"))
asm.check()   # only "moves" infos = OK
```

- T-nuts: `seat` (`TSlotNutSeat`, slides along the slot: `dx`) and
  `thread` (`NutSeat`). stdlib's 6 mm `TSlotNut` (`slot_seat`) fits
  `20-2020` and every `B20-*`; a nut of the wrong series raises
  `IncompatibleInterfaces`.
- Screws: `under_head` (`ScrewHead`); bracket / plate holes: `ScrewHole`
  (group `"holes"`).
- Bracket legs `face_a` / `face_b`, panel `back`, foot / caster `mount`,
  hinge `leaf_a` / `leaf_b`, handle `mount`: `PlaneFace` (planar on a slot).

### Anchors

Members carry anchors `end_a`, `end_b`, `axis` and `slot_<top|bottom|left|
right>_<i>` (+Z out of the face, +X along the extrusion).
`frame.slot_anchor(member_index, "slot_top_0", at=120)` returns an anchor
`at` mm from the member's `end_a`; `frame.slot_facing(member, (0, -1, 0))`
names the slot facing a world direction; `frame.slot_anchor_at(member,
slot, world_point)` slides it level with a point.

### Panels and feet

- `frame.add_panel("top", thickness=6.35)` — faces `top bottom front back
  left right` of the frame's bounding box (placed by an anchor + rigid
  joint); listed in the BOM.
- `frame.add_feet("leveling")` / `add_feet("caster", wheel="75")` — one per
  downward post end, threaded to the profile's end tap. With the one-liners,
  pass `feet=` (the bottom ends are then left uncapped).
