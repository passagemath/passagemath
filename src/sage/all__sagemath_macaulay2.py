# sage_setup: distribution = sagemath-macaulay2
# delvewheel: patch

from sage.all__sagemath_modules import *

try:
    from sage.all__sagemath_categories import *
except ImportError:
    pass

from sage.interfaces.all__sagemath_macaulay2 import *
