# sage_setup: distribution = sagemath-environment
r"""
Feature for testing the presence of primesieve
"""

from . import PythonModule
from .join_feature import JoinFeature


class Primesieve(JoinFeature):
    r"""
    A :class:`sage.features.Feature` describing the presence of
    :mod:`sage.libs.primesieve`, the interface to the primesieve
    library.

    EXAMPLES::

        sage: from sage.features.primesieve import Primesieve
        sage: Primesieve().is_present()  # needs primesieve
        FeatureTestResult('primesieve', True)
    """

    def __init__(self):
        r"""
        EXAMPLES::

            sage: from sage.features.primesieve import Primesieve
            sage: Primesieve()
            Feature('primesieve')
        """
        JoinFeature.__init__(self, 'primesieve',
                             [PythonModule('sage.libs.primesieve')],
                             spkg='sagemath_primesieve_primecount',
                             type='standard')


def all_features():
    return [Primesieve()]
