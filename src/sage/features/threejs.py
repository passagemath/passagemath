# sage_setup: distribution = sagemath-environment
r"""
Feature for testing the presence of ``threejs``
"""
from pathlib import Path

from . import StaticFile


class Threejs(StaticFile):
    r"""
    A :class:`~sage.features.Feature` which describes the presence of
    threejs-sage in a few standard locations.

    EXAMPLES::

        sage: from sage.features.threejs import Threejs
        sage: bool(Threejs().is_present())  # needs threejs
        True
    """

    def __init__(self):
        r"""
        TESTS::

            sage: from sage.features.threejs import Threejs
            sage: isinstance(Threejs(), Threejs)
            True
        """
        from sage.env import sage_data_paths, THREEJS_DIR

        threejs_search_path = []

        if THREEJS_DIR:
            threejs_search_path.append(THREEJS_DIR)

        try:
            import jupyter_threejs_sage.static
        except ImportError:
            pass
        else:
            threejs_search_path.extend(jupyter_threejs_sage.static.__path__)

        threejs_search_path.extend(
            list(sage_data_paths('jupyter/nbextensions/threejs-sage')) + list(sage_data_paths('threejs-sage')) + list(sage_data_paths('threejs'))
        )

        try:
            version = self.required_version()
            filename = Path(version) / "three.min.js"
        except FileNotFoundError:
            filename = 'unknown'

        StaticFile.__init__(
            self, name='threejs',
            filename=filename,
            spkg='threejs',
            type='standard',
            search_path=threejs_search_path,
            description="JavaScript library to display 3D graphics")

    def required_version(self):
        """
        Return the version of threejs that Sage requires.

        Defining what version is required is delegated to the distribution package
        that provides the file ``threejs-version.txt`` in :mod:`sage.ext_data.threejs`.

        If the file is not provided, ``"unknown"`` is returned.

        EXAMPLES::

            sage: from sage.features.threejs import Threejs
            sage: type(Threejs().required_version())
            <class 'str'>
            sage: Threejs().required_version()                                          # needs sage.plot
            'r...'
        """
        from sage.env import sage_ext_data_path

        filename = Path(sage_ext_data_path('threejs', 'threejs-version.txt'))

        try:
            with open(filename) as f:
                return f.read().strip()
        except FileNotFoundError:
            return "unknown"

    def cdn_scripts(self):
        r"""
        Return a script tag that loads Three.js from a CDN.

        This is the online counterpart of
        :meth:`~sage.features.StaticFile.absolute_filename`. It does not need
        the ``threejs`` package to be installed, only the version file that
        **passagemath-plot** ships, so it is usable where the local copy is
        absent or unreachable.

        OUTPUT: string containing a script tag

        EXAMPLES::

            sage: from sage.features.threejs import Threejs
            sage: Threejs().cdn_scripts()                                               # needs sage.plot
            '...<script src="https://cdn.jsdelivr.net/gh/sagemath/threejs-sage@...'
        """
        return """
<script src="https://cdn.jsdelivr.net/gh/sagemath/threejs-sage@{0}/build/three.min.js"></script>
            """.format(self.required_version())


def all_features():
    return [Threejs()]
