import os
import sys

from setuptools import setup
from setuptools.command.sdist import sdist as setuptools_sdist


# The package database has a few thousand files.  This is not a tight limit but
# a backstop against a repetition of the runaway described in
# _package_data_files, which used to fill the filesystem.
PACKAGE_DATA_LIMIT = 100000


def package_data_files(root, excluded_names=()):
    r"""
    Return the files below ``root``, recursively.

    Unlike ``glob.glob(root + '/**', recursive=True)``, which follows symbolic
    links, this does not descend into a link that leads back to a directory that
    is being listed, and does not leave ``root`` through a link.

    In a checkout of the repository (as opposed to an unpacked sdist),
    ``sage_root/build/pkgs`` is a link to ``build/pkgs``, and
    ``build/pkgs/*/src`` are links to the distribution packages in ``pkgs``,
    some of which contain ``sage_root`` again.  A package data glob followed
    those links and copied the tree into itself until the filesystem was full
    (168 GB observed).

    Directories named ``src*`` are skipped because they are source trees, which
    the sdist does not ship either (``MANIFEST.in``: ``prune
    sage_root/build/pkgs/*/src*``).
    """
    real_root = os.path.realpath(root)
    found = []

    def walk(path, ancestors):
        """
        Collect the files below PATH; ANCESTORS are the real paths of PATH and
        of the directories it was entered from.
        """
        for name in sorted(os.listdir(path)):
            full = os.path.join(path, name)
            if os.path.isdir(full):
                if name in excluded_names or name.startswith('src'):
                    continue
                real_full = os.path.realpath(full)
                if real_full in ancestors:
                    # The link leads back to a directory that is being listed.
                    continue
                if os.path.islink(full) and not real_full.startswith(real_root + os.sep):
                    # The link leads out of the package database.
                    continue
                walk(full, ancestors | {real_full})
            elif name not in excluded_names:
                found.append(full)

    walk(root, {real_root})
    if len(found) > PACKAGE_DATA_LIMIT:
        raise SystemExit("passagemath-bootstrap: refusing to use %d files below %s as package data"
                         % (len(found), root))
    return found


package_data = {
    'sage_root': ['.upstream.d/*']
}


if not (len(sys.argv) > 1 and (sys.argv[1] in ["sdist", "egg_info", "dist_info"])):
    package_data['sage_root'] += [os.path.relpath(filename, 'sage_root')
                                  for filename in package_data_files(os.path.join('sage_root', 'build', 'pkgs'),
                                                                     excluded_names=('unpacked', '__pycache__', '.tox', 'dist'))]


class sdist(setuptools_sdist):
    r"""
    Customized so that the sdist cannot contain a path that reaches back into
    ``sage_root`` through the symbolic links of a checkout (see
    package_data_files).  ``MANIFEST.in`` prunes the source trees of the
    distribution packages, but a path that enters ``sage_root`` a second time is
    wrong whatever the manifest says.
    """
    def add_defaults(self):
        setuptools_sdist.add_defaults(self)
        self.filelist.files[:] = [filename for filename in self.filelist.files
                                  if filename.split('/').count('sage_root') <= 1]


setup(package_data=package_data, cmdclass=dict(sdist=sdist))
