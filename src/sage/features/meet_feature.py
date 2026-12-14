# sage_setup: distribution = sagemath-environment
r"""
Meet features
"""

# ****************************************************************************
#       Copyright (C) 2021-2022 Matthias Koeppe
#                     2021-2022 Kwankyu Lee
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#                  https://www.gnu.org/licenses/
# ****************************************************************************

from . import Feature, FeatureTestResult


class MeetFeature(Feature):
    r"""
    Meet of several :class:`Feature` instances.

    The counterpart of :class:`~sage.features.join_feature.JoinFeature` in the
    other direction: the feature is present when at least one of the given
    features is present, where a join needs all of them.  It is what a doctest
    tag needs when the functionality it exercises can be provided by any one
    of several computer algebra systems, for example.

    INPUT:

    - ``name`` -- string; name of the feature, as for :class:`Feature`
    - ``features`` -- iterable of :class:`Feature` instances
    - further arguments as for :class:`Feature`

    EXAMPLES::

        sage: from sage.features.meet_feature import MeetFeature
        sage: from sage.features import Executable
        sage: F = MeetFeature("shell-boolean",
        ....:                  (Executable('shell-true', 'true'),
        ....:                   Executable('xxyyyy', 'xxyyyy-does-not-exist')))
        sage: F.is_present()
        FeatureTestResult('shell-boolean', True)

    The feature is absent only when none of them is present::

        sage: F = MeetFeature("asdfghjkl",
        ....:                  (Executable('a', 'a-does-not-exist'),
        ....:                   Executable('b', 'b-does-not-exist')))
        sage: F.is_present()
        FeatureTestResult('asdfghjkl', False)
        sage: F.require()
        Traceback (most recent call last):
        ...
        FeatureNotPresentError: asdfghjkl is not available.
        None of a, b is available.

    An empty meet feature is present, just as the empty join feature is::

        sage: MeetFeature("empty", ()).is_present()
        FeatureTestResult('empty', True)
    """

    def __init__(self, name, features, spkg=None, url=None, description=None,
                 type=None, **kwds):
        r"""
        TESTS::

            sage: from sage.features.meet_feature import MeetFeature
            sage: from sage.features import Executable
            sage: isinstance(MeetFeature("x", (Executable('sh', 'sh'),)), MeetFeature)
            True
        """
        features = tuple(features)
        if spkg is None:
            spkgs = set(f.spkg for f in features if f.spkg)
            if len(spkgs) == 1:
                spkg = next(iter(spkgs))
        if url is None:
            urls = set(f.url for f in features if f.url)
            if len(urls) == 1:
                url = next(iter(urls))
        if type is None:
            # Any one of the members suffices, so the feature is available
            # whenever the easiest of them is.
            member_types = [f._spkg_type() for f in features]
            if 'standard' in member_types or 'base' in member_types:
                type = 'standard'
            elif 'optional' in member_types:
                type = 'optional'
            else:
                type = 'experimental'

        super().__init__(name, spkg=spkg, url=url, description=description,
                         type=type, **kwds)
        self._features = features

    def _is_present(self):
        r"""
        Test for the presence of any of the features.

        EXAMPLES::

            sage: from sage.features.meet_feature import MeetFeature
            sage: from sage.features import Executable
            sage: MeetFeature("x", (Executable('shell-true', 'true'),))._is_present()
            FeatureTestResult('x', True)
        """
        if not self._features:
            return FeatureTestResult(self, True)
        for f in self._features:
            test = f._is_present()
            if test:
                return FeatureTestResult(self, True)
        return FeatureTestResult(
            self, False,
            reason="None of %s is available." % ", ".join(f.name for f in self._features))

    def hide(self):
        r"""
        Hide this feature and all the features it is made of.

        EXAMPLES::

            sage: from sage.features.meet_feature import MeetFeature
            sage: from sage.features import Executable
            sage: F = MeetFeature("x", (Executable('shell-true', 'true'),))
            sage: F.hide()
            sage: F.is_present()
            FeatureTestResult('x', False)
            sage: F.unhide()
            sage: bool(F.is_present())
            True
        """
        for f in self._features:
            f.hide()
        super().hide()

    def unhide(self):
        r"""
        Revert what :meth:`hide` did.

        EXAMPLES::

            sage: from sage.features.meet_feature import MeetFeature
            sage: from sage.features import Executable
            sage: F = MeetFeature("x", (Executable('shell-true', 'true'),))
            sage: F.hide()
            sage: F.unhide()
            sage: bool(F.is_present())
            True
        """
        for f in self._features:
            f.unhide()
        super().unhide()
