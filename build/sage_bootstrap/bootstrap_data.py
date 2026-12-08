# -*- coding: utf-8 -*-
"""
Write the package data that ``SAGE_ROOT/bootstrap`` evaluates as shell variables

The top-level ``bootstrap`` script needs the properties of all packages and
several lists of package names.  This is the implementation of
``build/bin/sage-package-bootstrap-data``; see :func:`bootstrap_data_text`.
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

import sys

from sage_bootstrap.properties import properties_text
from sage_bootstrap.expand_class import PackageClass


def _quoted_name_list(*package_classes, **filters):
    """
    Return a space-separated list of package names as a single-quoted shell word.

    The names are always quoted, because an unquoted ``name=word word`` would be
    read as an assignment followed by a command.  (Package names consist of
    ``[a-z0-9_]``, so they need no escaping.)
    """
    names = PackageClass(*package_classes, **filters).names
    return "'{0}'".format(' '.join(names))


def bootstrap_data_text():
    """
    Return the shell assignments that ``SAGE_ROOT/bootstrap`` evaluates.

    The assignments are

    - ``<property>_<package>=<value>`` for all properties of all packages, as
      printed by ``sage-package properties --format=shell :all:``;

    - ``spkg_names``, ``spkg_names_standard``,
      ``spkg_names_optional_or_experimental``, and
      ``spkg_names_with_spkg_configure`` -- space-separated, sorted package
      names, as printed by ``sage-package list`` with the corresponding
      options.

    EXAMPLES::

        >>> text = bootstrap_data_text()
        >>> "type_zipp=standard" in text
        True
        >>> "spkg_names='4ti2" in text
        True
    """
    assignments = [
        properties_text(PackageClass(':all:').names, format='shell'),
        "spkg_names={0}".format(_quoted_name_list(':all:')),
        "spkg_names_standard={0}".format(_quoted_name_list(':standard:')),
        "spkg_names_optional_or_experimental={0}".format(
            _quoted_name_list(':optional:', ':experimental:')),
        "spkg_names_with_spkg_configure={0}".format(
            _quoted_name_list(':all:', has_files=['spkg-configure.m4'])),
    ]
    return '\n'.join(a.rstrip('\n') for a in assignments) + '\n'


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    if argv:
        sys.stderr.write('usage: {0}\n'.format(sys.argv[0]))
        return 1
    sys.stdout.write(bootstrap_data_text())
    return 0


if __name__ == '__main__':
    sys.exit(main())
