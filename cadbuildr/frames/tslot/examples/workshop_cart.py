"""Workshop cart: 1 in (1010 series) T-slot frame, top and shelf, on four swivel casters.

Workbench builds the frame, the top and shelf panels and the joints;
feet="caster" puts a swivel caster under each leg by connect (stem in the
leg's tapped end, housing and wheel below the leg). The frame's datum is the
bottom of the legs, so the scene grounds the cart ``foot_height`` up: the
wheels stand on the floor (z = 0) instead of hanging through it.

Run: python -m cadbuildr.frames.tslot.examples.workshop_cart  (or Play in the CADbuildr Prototype)
"""

from cadbuildr.foundation import Assembly, show
from cadbuildr.frames.tslot import Workbench

cart = Workbench(
    width=800,
    depth=500,
    height=850,
    series="1010",
    shelf_height=150,
    top_thickness=19,  # mm plywood top
    shelf_thickness=12,
    feet="caster",
)
FLOOR_TO_LEGS = cart.main_frame.foot_height  # caster height under each leg

scene = Assembly()
scene.ground(cart, at=(0.0, 0.0, FLOOR_TO_LEGS))
show(scene)
