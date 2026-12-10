# sage_setup: distribution = sagemath-mathilda

from sage.all__sagemath_categories import *

try:
    from sage.all__sagemath_symbolics import *
except ImportError:
    pass

from sage.interfaces.all__sagemath_mathilda import *
