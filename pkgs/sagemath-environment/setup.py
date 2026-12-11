import sys

from setuptools import setup

# Request the strict mode for the editable install: setuptools links the files
# of the declared packages and modules into a directory tree of its own and
# puts only that tree on sys.path.  The default (lenient) mode installs a
# finder instead, which gives the implicit namespace packages of the library a
# placeholder path entry that the library's own code does not expect in
# ``__path__`` (see sage.misc.package_dir); declaring a package directory,
# which makes setuptools put the project directory itself on sys.path, would
# make every module of the library importable.  This distribution package
# cannot use sage_setup, which arranges for this in the other distribution
# packages, because it provides the modules that sage_setup imports.  An option
# of the frontend (``--config-settings editable_mode=...``) takes precedence,
# because command line options are applied after these.
options = {}
if 'editable_wheel' in sys.argv:
    options['editable_wheel'] = {'mode': 'strict'}

setup(options=options)
