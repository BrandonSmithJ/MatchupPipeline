from .l2gen.run     import run_l2gen
from .polymer.run   import run_polymer
from .acolite.run   import run_acolite
from .aquaverse.run import run_aquaverse
from .isofit.run    import run_isofit
from .ocsmart.run   import run_ocsmart
# Dictionary mapping the available AC methods to the
# respective names of the AC program
AC_FUNCTIONS = {
	'l2gen'    : run_l2gen,
	'polymer'  : run_polymer,
	'acolite'  : run_acolite,
    'aquaverse'    : run_aquaverse,
    'isofit'       : run_isofit,
    'ocsmart'      : run_ocsmart,
    }
