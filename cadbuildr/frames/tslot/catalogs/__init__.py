"""Built-in catalogs (each module registers itself): ``8020`` (80/20 Inc.),
``b20`` (generic 20 mm / 6 mm slot system), ``bosch`` (Bosch Rexroth strut
profiles) and ``item`` (item Industrietechnik Line 5 / 6 / 8)."""

from . import c8020  # noqa: F401
from . import b20  # noqa: F401
from . import bosch  # noqa: F401
from . import item  # noqa: F401
