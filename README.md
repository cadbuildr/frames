# cadbuildr-frames

Structural, woodworking and T-slot frames on CADbuildr foundation: profiles swept along a skeleton, corner trims, gussets, end caps and a cut list; aluminium T-slot framing (80/20, Bosch Rexroth, item) with connectors, doors, linear bearings, BOM and stock cut plans.

## Install

```bash
pip install cadbuildr-frames
```

For weld totals in the bill of materials, install the optional `bom` extra:

```bash
pip install "cadbuildr-frames[bom]"
```

Requires Python 3.10 or newer.

## Example

```python
from cadbuildr.foundation import show
from cadbuildr.frames import EndCap, Frame, Gusset, SquareTube, rectangle

# 600 x 400 mm rectangle (skeleton = tube centrelines), 40x40x3 square tube,
# mitered corners, a gusset in each corner.
frame = Frame(
    skeleton=rectangle(600, 400),
    profile=SquareTube(40, 3),
    corner="miter",
    gussets=[Gusset(at=(x, y, 0), size=60, thickness=4)
             for x in (-300, 300) for y in (-200, 200)],
)
print(frame.cut_list_table())
show(frame)
```

## What's included

| Area | Import | What you get |
|---|---|---|
| Welded frames | `cadbuildr.frames` | `Frame` sweeps a profile along lines and arcs; miter, butt and coped corners, gussets, end caps, hole rows, cut list, weight and stock plan. Each member is a part you can mate onto. |
| Profiles and standard sections | `cadbuildr.frames` | Square, rectangular and round tube, bars, angle, channel, I-beam, lumber; EN 10219, ASTM A500, EN 10056, UPN, IPE, HEA and AISC W tables. |
| Parametric frames | `cadbuildr.frames` | `RectangularFrame`, `TableFrame`, `ShelvingFrame`, `LadderFrame`, `GateFrame`, with member and plate configurables for the viewer. |
| Equipment skids | `cadbuildr.frames` | `SkidBase`: perimeter runners and cross members at the equipment stations, four `LiftingLug`s checked to ASME BTH-1 for a 4-leg bridle, a `DripTray`; cut list, mass, `mounts()` and `lift()`. |
| Joint hardware | `cadbuildr.frames` | `ConnectorRule` and `Connection`: add brackets, fasteners or caps at each junction. |
| T-slot framing | `cadbuildr.frames.tslot` | 80/20, Bosch Rexroth, item and generic 20 mm profiles; connectors with part numbers; boxes, tables, rectangles and doors; linear bearings; BOM, CSV and quote export; stock cut plans and checks. |

## Links

- Documentation: [frames](https://documentation.cadbuildr.com/foundation/libraries/frames) and [T-slot](https://documentation.cadbuildr.com/foundation/libraries/tslot)
- Reference: [docs/FRAMES.md](docs/FRAMES.md) (frames) and [docs/TSLOT.md](docs/TSLOT.md) (T-slot)
- Examples (run with `python <file>`):
  - `examples/frames_showcase.py`: four small frames and their cut lists.
  - `examples/workbench.py`: a table workbench with a shelf, base plates and a drilled rail.
  - `examples/welded_workbench.py`: a welded workbench with angle worktop lip and anchor base plates.
  - `examples/trailer_ladder_frame.py`: a trailer ladder frame with a payload check.
  - `cadbuildr/frames/tslot/examples/showcase.py`: T-slot table and box with BOMs (`python -m cadbuildr.frames.tslot.examples.showcase`).
  - `cadbuildr/frames/tslot/examples/projects.py`: enclosure with an open door, workbench quote, T-nut on a slot (`python -m cadbuildr.frames.tslot.examples.projects`).
  - `cadbuildr/frames/tslot/examples/workshop_cart.py`: a T-slot workshop cart on casters.

## Sources and limits

Section sizes and catalog data come from published vendor documents; each catalog row names its source. Standard sections carry their rolled radii (EN 10219 tube corners, EN 10056 / EN 10365 / DIN 1026 root and toe radii), so section properties match the catalogues to about 0.5 %. Weld beads are metadata, not geometry, and thread helices are not modelled.
