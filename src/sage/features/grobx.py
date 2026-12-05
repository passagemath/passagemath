# sage_setup: distribution = sagemath-environment
r"""
Feature for testing the presence of ``grobx_sage``
"""

# ****************************************************************************
#       Copyright (C) 2026 Matthias Koeppe
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#                  https://www.gnu.org/licenses/
# ****************************************************************************

from . import PythonModule


class GrobxSage(PythonModule):
    r"""
    A :class:`sage.features.Feature` describing the presence of
    :ref:`grobx_sage <spkg_grobx_sage>`.

    The module :mod:`grobx_sage` is the only thing that is tested: it imports
    ``grobx``, which holds the compiled engine of the same distribution, so an
    import that succeeds means that both parts work.

    EXAMPLES::

        sage: from sage.features.grobx import GrobxSage
        sage: GrobxSage()                                   # optional - grobx_sage
        Feature('grobx_sage')
        sage: GrobxSage().is_present()                      # optional - grobx_sage
        FeatureTestResult('grobx_sage', True)

    The doctester finds the feature here, which is what makes the
    ``# optional - grobx_sage`` doctests run without
    ``--optional=sage,grobx_sage``::

        sage: from sage.doctest.external import available_software
        sage: from sage.features.grobx import GrobxSage
        sage: GrobxSage().name in available_software        # optional - grobx_sage
        True
    """
    def __init__(self):
        r"""
        TESTS::

            sage: from sage.features.grobx import GrobxSage
            sage: isinstance(GrobxSage(), GrobxSage)
            True
            sage: GrobxSage().name
            'grobx_sage'
            sage: GrobxSage().is_optional()
            True
        """
        PythonModule.__init__(self, 'grobx_sage', spkg='grobx_sage',
                              url='https://github.com/code1-de/grobx')


def all_features():
    return [GrobxSage()]
