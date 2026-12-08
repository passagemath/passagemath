# -*- coding: utf-8 -*-
"""
Write the installation documentation of the system packages

For each supported system, ``src/doc/en/installation/<system>.txt`` and three
variants list the system packages that correspond to the SPKGs of the Sage
distribution; see :func:`installation_doc_packages` and
:func:`write_installation_docs`.
"""

# ****************************************************************************
#       Copyright (C) 2020-2026 Matthias Koeppe <mkoeppe@math.ucdavis.edu>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#                  https://www.gnu.org/licenses/
# ****************************************************************************

from __future__ import print_function, unicode_literals

import os
import sys

from io import open

from sage_bootstrap.env import SAGE_ROOT
from sage_bootstrap.package import Package
from sage_bootstrap.get_system_packages import get_system_packages
from sage_bootstrap.print_system_package_command import print_system_package_command


#: The variants of the installation documentation: the file name suffix and the
#: package list that is shown in it
DOC_VARIANTS = ('', '-optional', '-recommended', '-develop')

#: The directory, relative to ``SAGE_ROOT``, into which the documentation is written.
OUTPUT_DIR = os.path.join('src', 'doc', 'en', 'installation')


def _dependency_names(spkg):
    """
    Return the names listed in the first line of ``build/pkgs/<spkg>/dependencies``.

    This is what the shell implementation read with ``head -n 1``.
    """
    path = os.path.join(SAGE_ROOT, 'build', 'pkgs', spkg, 'dependencies')
    try:
        with open(path, 'rt', encoding='utf-8') as f:
            return set(f.readline().split())
    except (IOError, OSError):
        return set()


def installation_doc_packages(system):
    """
    Return the system package lists of the installation documentation for ``system``.

    OUTPUT: a dict whose keys are the entries of :data:`DOC_VARIANTS` (the file
    name suffix) and whose values are sorted lists of system package names.
    The variant ``''`` lists the system packages of the standard SPKGs that have
    an ``spkg-configure.m4``, ``'-optional'`` those of the optional SPKGs,
    ``'-recommended'`` and ``'-develop'`` those of the SPKGs in the
    ``_recommended``, respectively ``_develop`` dependencies.

    EXAMPLES::

        >>> packages = installation_doc_packages('debian')
        >>> 'libgmp-dev' in packages['']
        True
        >>> packages[''][:3]
        ['bc', 'binutils', 'bison']
    """
    recommended = set(['_recommended']) | _dependency_names('_recommended')
    develop = set(['_develop']) | _dependency_names('_develop')

    lists = dict((variant, []) for variant in DOC_VARIANTS)
    for package in Package.all():
        if not package.has_file(os.path.join('distros', system + '.txt')):
            continue
        # The shell implementation tested `[ -n "PKG_SYSTEM_PACKAGES" ]` -- a
        # non-empty string literal -- so packages without system packages were
        # assigned to a list too, which added nothing to it.
        names = ' '.join(get_system_packages(system, [package.name])).split()
        if not names:
            continue
        if package.has_spkg_configure:
            if package.type == 'standard':
                lists[''].extend(names)
            elif package.name in develop:
                lists['-develop'].extend(names)
            elif package.name in recommended:
                lists['-recommended'].extend(names)
            else:
                lists['-optional'].extend(names)
        else:
            # The shell implementation also collected the system packages of the
            # remaining SPKGs, as SAGELIB_SYSTEM_PACKAGES and
            # SAGELIB_OPTIONAL_SYSTEM_PACKAGES; neither was used.
            if package.name in develop:
                lists['-develop'].extend(names)
    return dict((variant, sorted(set(packages))) for variant, packages in lists.items())


def installation_doc_text(system, packages):
    """
    Return the content of an installation documentation file.

    EXAMPLES::

        >>> installation_doc_text('debian', ['zlib1g-dev']).strip()
        '$ sudo apt-get install zlib1g-dev'
    """
    return '{0}\n'.format(print_system_package_command(
        system, 'install', packages,
        prompt='$ ', continuation='      ', wrap=78, sudo=True).rstrip('\n'))


def write_installation_docs(systems, output_dir=None, quiet=False):
    """
    Write the installation documentation of ``systems`` into ``output_dir``.

    For each system in ``systems``, this writes ``<system>.txt`` and the three
    variants ``<system>-optional.txt``, ``<system>-recommended.txt`` and
    ``<system>-develop.txt``.
    """
    if output_dir is None:
        output_dir = os.path.join(SAGE_ROOT, OUTPUT_DIR)
    try:
        os.makedirs(output_dir)
    except OSError:
        if not os.path.isdir(output_dir):
            raise
    for system in systems:
        packages = installation_doc_packages(system)
        if not quiet:
            sys.stderr.write('{0}: installing {1}/{2}*.txt\n'.format(
                sys.argv[0], OUTPUT_DIR, system))
        for variant in DOC_VARIANTS:
            path = os.path.join(output_dir, system + variant + '.txt')
            with open(path, 'wt', encoding='utf-8') as f:
                f.write(installation_doc_text(system, packages[variant]))
