# -*- coding: utf-8 -*-
"""
Provide the m4 definitions of the macros ``SPKG_INSTALL_REQUIRES_<spkg>``

The macros collect the Python package requirements that are declared by the
Python packages (SPKGs) of the Sage distribution and by the top-level
``pyproject.toml``.  ``sage_bootstrap.bootstrap_m4`` writes them into the m4
files of ``bootstrap``.  They are used in two forms:

- ``m4/sage_spkg_versions.m4`` and ``m4/sage_spkg_versions_toml.m4`` are
  ``include``d by the ``pkgs/*/requirements-editable.txt.m4`` and
  ``pkgs/*/pyproject.toml.m4`` templates, so the requirement strings are only
  needed at ``bootstrap`` time;

- ``m4/sage_spkg_configures.m4`` defines the same macros, quoted with
  ``[[...]]`` and with escaped double quotes, for use by
  ``SAGE_PYTHON_PACKAGE_CHECK`` at ``configure`` time.
"""

# ****************************************************************************
#       Copyright (C) 2026 Matthias Koeppe <mkoeppe@math.ucdavis.edu>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#                  https://www.gnu.org/licenses/
# ****************************************************************************

from __future__ import print_function, unicode_literals

import os

from sage_bootstrap.package import Package
from sage_bootstrap.get_system_packages import get_system_packages


#: The files of an SPKG directory in which its Python package requirements are declared.
REQUIREMENTS_FILE_NAMES = ('requirements.txt', 'version_requirements.txt')

#: The m4 files, relative to ``SAGE_ROOT``, that ``bootstrap`` writes from the
#: definitions of this module (see ``sage_bootstrap.bootstrap_m4``).
VERSIONS_M4 = os.path.join('m4', 'sage_spkg_versions.m4')
VERSIONS_TOML_M4 = os.path.join('m4', 'sage_spkg_versions_toml.m4')

#: The m4 quote characters used in the generated files.  They are set to `>>>` and `<<<`
#: so that the requirement strings can contain the default quote characters.
CHANGEQUOTE_BEGIN = "changequote(`>>>', `<<<')dnl"
CHANGEQUOTE_END = "changequote(>>>`<<<, >>>'<<<)dnl"


def spkgs_with_install_requires():
    """
    Return the names of all SPKGs that declare Python package requirements, sorted.

    These are the SPKGs for which ``SPKG_INSTALL_REQUIRES_<spkg>`` is defined.

    EXAMPLES::

        >>> 'numpy' in spkgs_with_install_requires()
        True
    """
    return sorted(pkg.name for pkg in Package.all()
                  if any(pkg.has_file(file_name) for file_name in REQUIREMENTS_FILE_NAMES))


def install_requires(spkg):
    """
    Return the Python package requirements of the SPKG ``spkg`` in the two m4 formats.

    OUTPUT: a pair of strings, giving the requirements in the format of
    ``install-requires`` and of ``install-requires-toml``, respectively.  The
    lines are joined into a single line because that is what an m4 definition
    holds.

    EXAMPLES::

        >>> install_requires('numpy')
        ('numpy >=2.1', "'numpy >=2.1',")
    """
    requires = _join_m4_value(get_system_packages('install-requires', [spkg]))
    requires_toml = _join_m4_value(get_system_packages('install-requires-toml', [spkg]))
    return requires, requires_toml


def _join_m4_value(lines):
    """
    Join the requirement lines into the single, whitespace-normalized line
    that an m4 definition holds.
    """
    return ' '.join(' '.join(lines).split())


def m4_definitions(spkgs):
    """
    Return the m4 definitions that define ``SPKG_INSTALL_REQUIRES_<spkg>`` for ``spkgs``.

    OUTPUT: a triple of lists of lines, to be used for the files
    ``m4/sage_spkg_versions.m4``, ``m4/sage_spkg_versions_toml.m4``, and
    ``m4/sage_spkg_configures.m4``, respectively.

    The definitions for the first two files use the m4 quote characters
    ``>>>`` and ``<<<``; the ones for ``m4/sage_spkg_configures.m4`` are
    quoted with ``[[...]]`` and have their double quotes escaped.
    """
    versions = []
    versions_toml = []
    configures = []
    for spkg in spkgs:
        requires, requires_toml = install_requires(spkg)
        versions.append("define(>>>SPKG_INSTALL_REQUIRES_{0}<<<, >>>{1}<<<)dnl".format(spkg, requires))
        versions_toml.append("define(>>>SPKG_INSTALL_REQUIRES_{0}<<<, >>>{1}<<<)dnl".format(spkg, requires_toml))
        configures.append("m4_define([SPKG_INSTALL_REQUIRES_{0}], [[{1}]])dnl".format(
            spkg, requires_toml.replace('"', '\\"')))
    return versions, versions_toml, configures


def m4_file_text(definitions):
    """
    Return the text of the m4 file that contains the given definitions.

    The definitions are wrapped in the ``changequote`` lines that set up the
    quote characters used by the generated files.
    """
    return '\n'.join([CHANGEQUOTE_BEGIN] + list(definitions) + [CHANGEQUOTE_END]) + '\n'
