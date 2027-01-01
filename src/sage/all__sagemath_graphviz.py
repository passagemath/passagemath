# sage_setup: distribution = sagemath-graphviz

from sage.all__sagemath_environment import *

try:
    from sage.all__sagemath_repl import *
    from sage.all__sagemath_graphs import *
except ImportError:
    pass
