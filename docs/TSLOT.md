# T-slot framing (`cadbuildr.frames.tslot`)

T-slot aluminium framing built on the frames connector hook: catalog profiles, connectors with part numbers, parametric boxes, tables, rectangles and doors, linear bearings, a bill of materials and stock cut plans. For the frame library (profiles, corners, gussets), see [FRAMES.md](FRAMES.md).

Upgrading from the former `cadbuildr-tslot` package: use `from cadbuildr.frames import tslot` (`from cadbuildr import tslot` still works for one release and emits a `DeprecationWarning`).


T-slot aluminium framing on the connector hook: catalog profiles (80/20,
Bosch Rexroth, item, generic 20 mm / 6 mm slot), connectors with part
numbers, parametric boxes / tables / doors, feet, projects, TSlot
interfaces, BOM, CSV / quote export and checks. Its items have the ids
`frames.tslot:<Class>` (entry point `frames.tslot`). `from cadbuildr import
tslot` still works for one release (same module objects, DeprecationWarning).

```python
from cadbuildr.frames import tslot
from cadbuildr.foundation import show

table = tslot.table(800, 500, 750, series="1010", feet="leveling")
print(table.bom_table())
print(table.check())        # [] = OK
show(table)

box = tslot.box(600, 400, 300, series="1515", joints="anchor")
cube = tslot.box(400, 400, 400, series="B20-2020", joints="corner_bracket")
```

All sizes are OUTER dimensions in mm (X width, Y depth, Z height, standing on
z = 0, feet not included). Posts / legs run the full height, rails are cut to
fit between them.

| Entry point | What you get |
|---|---|
| `tslot.box(w, d, h, series, joints="anchor", feet=None)` / `TSlotBox` | 12-member box, end caps, optional feet / casters |
| `tslot.table(w, d, h, series, joints="corner_bracket", shelf_height, top_thickness, feet)` / `TSlotTable` | 4 legs + top rails (+ shelf, + top panel) |
| `tslot.rectangle_frame(w, d, series, cross_members=0)` / `TSlotRectangle` | flat frame (base, door, panel frame) in XY |
| `tslot.TSlotFrame(skeleton, profile, joints)` | any `cadbuildr.frames` skeleton (`box_edges`, `rectangle`, `polyline`, `Line3D`) |
| `tslot.Workbench`, `tslot.Enclosure`, `tslot.PrinterFrame` | showcase projects (sub-assemblies, joints, rolled-up BOM) |
| `tslot.extrusion("1515", 600)` / `TSlotExtrusion` | one cut length with slot anchors + interfaces |
| `tslot.part("4119")`, `TNut`, `Screw`, `CornerBracket`, `JoiningPlate`, `EndCap`, `AnchorFastener` | one connector by part number |
| `LevelingFoot`, `Caster`, `DoorHandle` (envelopes), `Hinge` (assembly, `angle`), `Panel` | accessories (generic sizes) |
| `tslot.profiles()`, `tslot.all_profiles()`, `tslot.find_catalog(pn)` | catalog lookups |

`joints`: `"anchor"` (anchor fastener + counterbore machining),
`"corner_bracket"`, `"gusset"`, `"plate"` (L / T joining plates on the free
outer faces, a screw + T-nut per hole), `"end_fastener"` (socket head screw
through an access hole into the tapped end; access hole + tap listed as
machining) or `None`. `series=` takes any catalog's
profile part number; the frame's hardware comes from that profile's catalog.

## Library configurables

Every class above is a library configurable: `python -m
cadbuildr.foundation.library manifest cadbuildr.frames.tslot` lists its items in a
"T-slot" toolbar (Profiles, Frames, Hardware, Caps feet & panels, Panels &
doors, Linear motion, Projects) with enum / number / bool widgets, presets and interfaces. The
entry point is `[project.entry-points."cadbuildr.libraries"] "frames.tslot"`.

## Interfaces

- Profile / member slots: `TSlot(series, slot)` (`slot` = nominal opening, mm).
- Profile / member ends: `PlaneFace`.
- `TNut.seat`: `TSlotNutSeat(slot)` (planar in the slot, `dx` along it),
  `TNut.thread`: `NutSeat(size)`.
- `Screw.under_head`: `ScrewHead(size, length)`; bracket / plate holes:
  `ScrewHole(size, depth)` (group `holes`).
- Bracket legs, panel back, foot / caster mount, hinge leaves, handle
  mount: `PlaneFace` (planar on a `TSlot`).

stdlib's 6 mm `TSlotNut` fits `20-2020` and every `B20-*` slot; it is refused
by the 80/20 inch slots (6.5 / 8.1 mm) with `IncompatibleInterfaces`.

```python
asm = Assembly()
rail = tslot.extrusion("1010", 400)
asm.ground(rail)
asm.connect(tslot.TNut("3382").interface("seat"), rail.interface("slot_top_0"), dx=120)
```

## Frame methods

- `bom()`, `bom_table()`, `bom_csv()`, `cut_list_csv()`, `tslot.totals(frame)`.
- `quote(prices, cut_fee=0)`: a `Quote` from your price list (extrusions per metre).
- `deflection(member, load_N, case="uniform")` -> `MemberDeflection` (simply supported
  beam, E = 68.9 GPa, catalog I or the integrated section); `check(load=N | {idx: N})`
  adds `deflection` problems beyond span / 360 (`limit=`). Module helpers:
  `tslot.deflection(profile, span, load)`, `tslot.max_load(...)`, `tslot.section_inertia(...)`.
- `check(exact=False, strict=False)` -> `Problem`s: `length`, `fit` (nuts, screws,
  feet threads), `interference`, `catalog`, `deflection`. Check a frame before adding it to
  another assembly.
- `add_panel(face, thickness)`, `add_feet("leveling" | "caster")`.
- `slot_anchor(member, slot, at)`, `slot_facing(member, direction)`,
  `slot_anchor_at(member, slot, world_point)`, `downward_ends()`.
- Inherited from frames: `cut_list()`, `cut_list_table()`, `members`,
  `junctions`, `connectors`.

## Anchors

Extrusions and frame members are built along local +X, profile u (width)
on +Y and v (height) on +Z. Anchors: `end_a`, `end_b` (outward +Z),
`axis`, and one per slot at its opening at the start of the material:
`slot_<face>_<i>` with face `top` (+v), `bottom`, `left` (-u), `right`,
`i` counted along the face; +Z = outward face normal, +X = along the
extrusion (stdlib's `AluExtrusion` convention).

## Catalog coverage

- `8020` (`catalogs/c8020.py`, source URL per row): profiles 1010, 1020,
  1030, 2020, 1515, 1530, 1545, 3030, 20-2020, 20-2040, 25-2525, 30-3030,
  40-4040, 45-4545; T-nuts, button head screws, anchor fasteners, 2- and
  4-hole inside corner and gusseted brackets, straight / L / T joining
  plates, end caps for 1010 / 1020 / 1515.
- `bosch` (`catalogs/bosch.py`): Bosch Rexroth strut profiles, 30 mm / 8 mm
  slot (N8), 40 mm and 45 mm / 10 mm slot (N10), standard and light (`L`)
  sections; cover caps, cap screws, T-nuts and gusset brackets. Part numbers
  and dimensions come from Bosch Rexroth's Basic Mechanic Elements catalog
  (MGE 14.0), section drawings traced from it.
- `item` (`catalogs/item.py`): item Industrietechnik MB Building Kit System,
  Line 5 (20 mm / 5 mm slot), Line 6 (30 mm / 6.2 mm), Line 8 (40 mm / 8 mm),
  standard and light profiles and their end caps. Part numbers are article
  numbers; values come from item's product data sheets.
- `b20` (`catalogs/b20.py`, GENERIC 20 mm / 6 mm slot system, our part
  numbers): B20-2020 / 2040 / 2060 / 2080 / 4040 / 4080, M5 T-nut, M5 x 8
  screw, 20 mm corner and gusset brackets, 2020 / 2040 / 4040 end caps. Only
  the 20 x 20 area / inertia come from a public page; the rest are labelled
  estimates. Verify against your vendor before ordering by weight.
- Accessories (`accessories.py`): leveling feet (M5, M6, M8, 1/4-20,
  5/16-18), casters (50 / 75 / 100 mm), hinges (20 / 30 / 40), U handles
  (100 / 120 / 180 mm). Generic, our designations (`FOOT-M8-40`).

### Approximations

- 10 / 15 series slots: opening and lip are labelled catalog dimensions;
  undercut, chamber depth and bottom width are read from unlabelled drawing
  dimensions (they reproduce the section area within 1.5 % / 3.3 %).
- Metric slots: 80/20 does not publish them; depth is solved so the section
  area matches the catalog area. Multi-cell hollows are sized the same way.
- See each row's `approximated` dict for anchor counterbore positions,
  bracket webs and T-nut letter dimensions.

## Geometry fidelity (what is real, what is estimated)

- Real: single-cell sections from catalog slot data; ISO 7380 button head and
  ISO 4762 socket head screws (lathed heads, hex sockets, tip chamfers; thread
  data in `fastener_data.py`); T-nuts with chamfered bodies, necks
  (standard / roll-in / drop-in) and the roll-in spring ball; tapped holes at
  the tap-drill diameter; the hinge as two leaves with interleaved knuckles
  and a pin on a revolute joint; end caps with the profile corner radius and
  push-in plugs; brackets with a heel fillet; chamfered joining plates.
- Measured sections: every 80/20 profile (1010 … 3030, 20-2020 … 45-4545)
  and B20-2020 / 2040 / 4040 are traced from 80/20's published line drawings
  (`catalogs/c8020_sections.py`, catalog PDF + page cited per row; the PDF is
  not stored). Bosch Rexroth and item sections are traced from their drawings
  the same way (`catalogs/bosch_sections.py`, `catalogs/item_sections.py`).
  Traced area / Ix / Iy match 80/20's published values within
  1-5 % (tested). Metric slot depth and undercut are measured on the same
  drawings; B20-2020 / 2040 / 4040 use 80/20's 20-series published A / I.
- Estimated (each listed in the row's `approximated` / the class docstring):
  B20-2060 / 2080 / 4080 (parametric section, extrapolated area:
  `TSlotProfile.estimated_section`); metric slot opening / lip / bottom used
  by the T-nut fit check (typical values); bracket fillet / gusset webs;
  T-nut neck height; plate chamfers.
- Cosmetic threads: no helix is modelled (shanks at the major diameter,
  tapped holes at the tap drill).
- Envelopes (keep-out bodies, named so): `LevelingFoot`, `Caster`, `DoorHandle`.

## T-slot: not supported (yet)

- Catalogs beyond 80/20, Bosch Rexroth, item and the generic 20 mm system
  (for example Misumi): a vendor catalog module can be added with
  `register_catalog`, but none ships here.
- V-slot wheels, gantry plates and panel retainers.
- 45-degree / non-perpendicular joints; members off a slot line.
- `TSlotFrame` in the viewer (its skeleton has no widget yet).

