# -*- coding: utf-8 -*-
"""
Write the m4 files that ``SAGE_ROOT/bootstrap`` generates

This is the implementation of ``build/bin/sage-bootstrap-m4``, which replaces
the shell code of the ``bootstrap`` function; see :func:`write_bootstrap_m4`.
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
from sage_bootstrap.expand_class import PackageClass
from sage_bootstrap.install_requires import (VERSIONS_M4, VERSIONS_TOML_M4,
                                             m4_definitions, m4_file_text,
                                             spkgs_with_install_requires)


#: The file, relative to ``SAGE_ROOT``, that contains the SPKG configuration macros
CONFIGURES_M4 = os.path.join('m4', 'sage_spkg_configures.m4')


def configures_text():
    """
    Return the text of ``m4/sage_spkg_configures.m4``.

    The file contains, in this order,

    - the ``SAGE_SPKG_COLLECT_INIT`` invocation with all package names,

    - one ``m4_sinclude`` line for each package with an ``spkg-configure.m4``,

    - the ``m4_define([SPKG_INSTALL_REQUIRES_<spkg>], ...)`` definitions,

    - the ``AS_VAR_SET_IF([SAGE_ENABLE_<spkg>], ...)`` initialization of the
      standard packages, the ``--enable-<spkg>`` options of the
      optional/experimental packages, and the ``SAGE_SPKG_CONFIGURE_<SPKG>``
      invocations of the packages whose ``spkg-configure.m4`` does not use
      ``SAGE_PYTHON_PACKAGE_CHECK``,

    - the ``SAGE_SPKG_CONFIGURE_<SPKG>`` invocations that do use it,

    - the ``SAGE_SPKG_FINALIZE`` invocations for all packages.

    EXAMPLES::

        >>> text = configures_text()
        >>> text.startswith('SAGE_SPKG_COLLECT_INIT([4ti2 ')
        True
        >>> 'm4_define([SPKG_INSTALL_REQUIRES_zipp], ' in text
        True
        >>> text.endswith('SAGE_SPKG_FINALIZE([zlib], [standard], [normal], [SAGE_LOCAL])\\n')
        True
    """
    names = PackageClass(':all:').names
    packages = dict((package.name, package) for package in Package.all())

    # The lines that the shell implementation printed directly
    lines = ['SAGE_SPKG_COLLECT_INIT([{0}])'.format(' '.join(names))]

    configures = []
    configures_python = []
    for name in names:
        package = packages[name]
        if not package.has_spkg_configure:
            continue
        lines.append('m4_sinclude([{0}/spkg-configure.m4])'.format(package.path))
        config = 'SAGE_SPKG_CONFIGURE_{0}'.format(name.upper())
        if package.uses_python_package_check:
            configures_python.append(config)
        else:
            configures.append(config)

    # The definitions from the Python package requirements
    lines.extend(m4_definitions(spkgs_with_install_requires())[2])

    # Initialize SAGE_ENABLE... options for standard packages
    enable_lines = []
    for name in PackageClass(':standard:').names:
        enable_lines.append('AS_VAR_SET_IF([SAGE_ENABLE_{0}], [], [AS_VAR_SET([SAGE_ENABLE_{0}], [yes])])'.format(name))
    # --enable-SPKG options
    for name in PackageClass(':optional:', ':experimental:').names:
        package = packages[name]
        if package.source == 'pip':
            # Issue #29629: Temporary solution for Sage 9.1: Do not provide
            # --enable-SPKG options for installing pip packages
            continue
        if name.startswith('_'):
            # Issue #29124: Do not provide --enable-_recommended and similar
            continue
        if package.source == 'none':
            # Issue #31163: Just an optional dummy package
            enable_lines.append('AC_SUBST(SAGE_ENABLE_{0}, [if_installed])'.format(name))
        else:
            enable_lines.append('AC_SUBST(SAGE_ENABLE_{0}, [if_installed])'.format(name))
            enable_lines.append('SAGE_SPKG_ENABLE([{0}], [{1}], [{0}: {2}])'.format(
                name, package.type, package.description or ''))

    text = ''.join(line + '\n' for line in lines)
    for block in (enable_lines + configures, configures_python):
        text += ''.join('\n' + line for line in block)
        text += '\n'
    text += ''.join('\nSAGE_SPKG_FINALIZE([{0}], [{1}], [{2}], [{3}])'.format(
        name, packages[name].type, packages[name].source, packages[name].trees)
        for name in names)
    return text + '\n'


def write_bootstrap_m4(output_dir=None, quiet=True):
    """
    Write the three m4 files that ``bootstrap`` generates.

    The files are ``m4/sage_spkg_configures.m4``, ``m4/sage_spkg_versions.m4``
    and ``m4/sage_spkg_versions_toml.m4`` in ``output_dir`` (default:
    ``SAGE_ROOT``).  Each file is removed before it is written, and its name is
    reported unless ``quiet``.
    """
    if output_dir is None:
        output_dir = SAGE_ROOT

    m4_dir = os.path.join(output_dir, 'm4')
    try:
        os.makedirs(m4_dir)
    except OSError:
        if not os.path.isdir(m4_dir):
            raise

    spkgs = spkgs_with_install_requires()
    versions, versions_toml, _ = m4_definitions(spkgs)
    contents = [(CONFIGURES_M4, configures_text()),
                (VERSIONS_M4, m4_file_text(versions)),
                (VERSIONS_TOML_M4, m4_file_text(versions_toml))]
    for name, text in contents:
        path = os.path.join(output_dir, name)
        if not quiet:
            sys.stdout.write("{0}: installing '{1}'\n".format(
                os.path.basename(sys.argv[0]), name))
        try:
            os.remove(path)
        except OSError:
            pass
        with open(path, 'wt', encoding='utf-8') as f:
            f.write(text)


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    if argv:
        sys.stderr.write('usage: {0}\n'.format(sys.argv[0]))
        return 1
    write_bootstrap_m4(quiet=os.environ.get('BOOTSTRAP_QUIET') != 'no')
    return 0


if __name__ == '__main__':
    sys.exit(main())
