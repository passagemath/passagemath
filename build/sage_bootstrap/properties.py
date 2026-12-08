# -*- coding: utf-8 -*-
"""
Print the properties of packages

This is the implementation of ``sage-package properties``; see
:func:`properties_text`.
"""

# ****************************************************************************
#       Copyright (C) 2016      Volker Braun <vbraun.name@gmail.com>
#                     2020-2026 Matthias Koeppe <mkoeppe@math.ucdavis.edu>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#                  https://www.gnu.org/licenses/
# ****************************************************************************

from __future__ import print_function, unicode_literals

from sage_bootstrap.package import Package
from sage_bootstrap.compat import quote


#: The properties that ``sage-package properties`` shows by default
DEFAULT_PROPS = ('path', 'version_with_patchlevel', 'type', 'source', 'trees',
                 'purl', 'description', 'uses_python_package_check')


def properties_text(package_names, props=None, format='plain'):
    """
    Return the text that ``sage-package properties`` prints.

    INPUT:

    - ``package_names`` -- list of package names

    - ``props`` -- list of strings or ``None`` (default: ``None``); the
      properties to show (see :data:`DEFAULT_PROPS`)

    - ``format`` -- string (default: ``'plain'``); ``'plain'`` for a table, or
      anything else for ``<prop>_<package>=<quoted value>`` shell assignments

    EXAMPLES::

        >>> properties_text(['zipp'], props=['type'], format='shell')
        'type_zipp=standard\\n'
        >>> properties_text(['zipp'], props=['type'])
        '        type:                        standard\\n'
    """
    if props is None:
        props = DEFAULT_PROPS
    printed = []
    for package_name in package_names:
        package = Package(package_name)
        if len(package_names) > 1 and format == 'plain':
            printed.append("{0}:".format(package_name))
        for p in props:
            value = getattr(package, p)
            if value is None:
                if p.startswith('version'):
                    value = 'none'
                else:
                    value = ''
            if format == 'plain':
                printed.append(u"        {0:28} {1}".format(p + ":", value))
            else:
                if isinstance(value, bool):
                    value = str(value)
                printed.append(u"{0}_{1}={2}".format(p, package_name, quote(value)))
    if not printed:
        return ''
    return '\n'.join(printed) + '\n'
