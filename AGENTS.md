# Agent Guide for `cadbuildr-frames`

Structural, woodworking and T-slot frames on CADbuildr foundation: profiles swept along a skeleton, corner trims, gussets, end caps and a cut list; aluminium T-slot framing (80/20, Bosch Rexroth, item) with connectors, doors, linear bearings, BOM and stock cut plans

## Working in This Library

- Read [`SKILL.md`](SKILL.md) first for domain conventions, coordinate frames, mating interfaces, and usage recipes.
- **Package modules**: `cadbuildr/frames/`, `cadbuildr/tslot/`.
- **Shared interfaces & reuse**: Expose vendor-neutral base classes, anchor coordinate frames (`+Z` outward face normal), and typed `Interface` / `@mate_rule` contracts so `vendor-*` catalogs and downstream CAD projects can subclass or mate parts without duplicating geometry. Reuse fasteners, bearings, bolt circles, and catalog primitives from `cadbuildr-stdlib`.
- **Part registration**: Register public parts with `@part(...)` so the CADbuildr Hub catalog indexes categories, parameters, and examples.
- **Documentation & hygiene**: Describe what the library provides and how to use it in the present tense. Never write changelog, migration, or genealogy notes or internal platform tooling references into descriptions, READMEs, skills, or docstrings.
- **Verification**: Run `uv run pytest` (or `python -m unittest`) and verify example `show()` views build cleanly without geometric interference before pushing or tagging a release.

## Package rules

- Pure layout maths (`layout.py`) is separate from geometry (`frame.py`): the
  cut list is computed from the skeleton + profiles without a kernel, and the
  Parts are built from that same layout — one source of truth.
- Named defaults, no silent magic: `DEFAULT_UP` / `FALLBACK_UP` decide profile
  orientation, "longer member runs through" decides butt corners, and every
  rule is documented on `Frame` and below.
- Unsupported input fails loudly (`ValueError` naming the members): overlapping
  members, a coped member wider than its host, an arc that would need cutting
  back, a gusset on something that is not a two-member corner, a hole that
  runs off its member or face; `UnknownSectionError` lists the known sizes.
- Placement by anchors and joints, never transforms: members are jointed to
  their skeleton node, plates `connect` by interfaces (`assembly.check()`
  reports no coordinate placements). Lay a frame out where it belongs
  (`rectangle(center=...)`, `offset_skeleton`) instead of moving it.
- Every configurable builds from its defaults and from each configuration
  (`tests/test_catalog.py` walks the manifest).
- Publish-first: depends on `cadbuildr-foundation` from PyPI only.
- `cadbuildr.frames` never imports `cadbuildr.frames.tslot`; the T-slot
  sub-package builds on the public frames API (connector hook, anchors).

T-slot (`cadbuildr.frames.tslot`):

- Vendor catalogs are data modules (`catalogs/*.py`): every row names its public source URL.
- A value the source does not publish goes in the row's `approximated` dict with the reason.
- Part numbers are unique across catalogs; non-80/20 catalogs prefix theirs (`B20-2040`).
- One parametric section builder (`section.py`) draws every profile; no per-profile classes.
- Frames is the core: `TSlotFrame` is a frames `Frame(corner="butt")` + the `TSlotJoints` rule.
- Every insertable part / assembly is `@part` / `@assembly` with typed inputs and an `Args:` doc.
- Slots carry `TSlot(series, slot)` interfaces; mating parts get the matching interface type.
- Place with anchors + joints (`RigidJoint`, `RevoluteJoint`, `connect`), not hand-written tf.
- Fail loudly with `ValueError` naming the member / part number; `check()` lists the rest.
- No vendor CAD, drawings or prices ship with the library; `quote()` takes your price list.
