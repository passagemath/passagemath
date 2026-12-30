# sage_setup: distribution = sagemath-macaulay2

from sage.misc.lazy_import import lazy_import

lazy_import('sage.interfaces.macaulay2', ['macaulay2', 'Macaulay2'])
