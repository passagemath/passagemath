# -*- coding: utf-8 -*-
"""
Print the dependencies of packages

This is the implementation of ``sage-package dependencies``; see
:func:`dependencies_text`.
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


#: The dependency types that ``sage-package dependencies`` prints by default for
#: the formats ``plain`` and ``rst``, and for the format ``shell``
DEFAULT_TYPES = (('build', 'order_only', 'runtime'),
                 ('build', 'order_only', 'optional', 'runtime', 'check'))


def dependencies_text(package_names, format='plain', types=None):
    """
    Return the text that ``sage-package dependencies`` prints.

    INPUT:

    - ``package_names`` -- list of package names

    - ``format`` -- string (default: ``'plain'``); one of ``'plain'``,
      ``'rst'``, and ``'shell'``

    - ``types`` -- list of strings or ``None`` (default: ``None``); the
      dependency types to list (``'build'``, ``'order_only'``, ``'optional'``,
      ``'runtime'``, ``'check'``).  ``None`` means ``'build'``,
      ``'order_only'`` and ``'runtime'``, merged into one list, for the formats
      ``plain`` and ``rst``, and each of the five types separately for the
      format ``shell``.

    EXAMPLES::

        >>> dependencies_text(['zipp'], format='plain')
        '- $(PYTHON)\\n- pip\\n'
        >>> dependencies_text(['zipp'], format='rst')
        '- $(PYTHON)\\n- :ref:`spkg_pip`\\n'
        >>> dependencies_text(['zipp'], format='shell')
        "build_deps_zipp=''\\norder_only_deps_zipp='$(PYTHON) pip'\\noptional_deps_zipp=''\\nruntime_deps_zipp=''\\ncheck_deps_zipp=''\\n"
    """
    if format in ('plain', 'rst'):
        if types is None:
            typesets = [list(DEFAULT_TYPES[0])]
        else:
            typesets = [[t] for t in types]
    elif format == 'shell':
        if types is None:
            types = DEFAULT_TYPES[1]
        typesets = [[t] for t in types]
    else:
        raise ValueError('format must be one of "plain", "rst", and "shell"')

    printed = []
    for package_name in package_names:
        package = Package(package_name)
        indent1 = ''
        if len(package_names) > 1:
            if format == 'plain':
                printed.append('{0}:'.format(package_name))
                indent1 = '        '
            elif format == 'rst':
                printed.append('\n{0}\n{1}\n'.format(package_name, '~' * len(package_name)))

        for typeset in typesets:
            if len(typesets) > 1:
                if format == 'plain':
                    printed.append(indent1 + '{0}: '.format('/'.join(typeset)))
                    indent2 = indent1 + '        '
                elif format == 'rst':
                    printed.append('\n' + indent1 + '.. tab:: {0}\n'.format('/'.join(typeset)))
                    indent2 = indent1 + '    '
                else:
                    indent2 = indent1
            else:
                indent2 = indent1

            deps = []
            for t in typeset:
                deps.extend(getattr(package, 'dependencies_' + t))
            deps = sorted(set(deps))

            if format in ('plain', 'rst'):
                for dep in deps:
                    if '/' in dep:
                        # Suppress dependencies on source files, e.g. of the form
                        # $(SAGE_ROOT)/..., $(SAGE_SRC)/...
                        continue
                    if dep == 'FORCE':
                        # Suppress FORCE
                        continue
                    if dep.startswith('$('):
                        # Dependencies like $(BLAS)
                        printed.append(indent2 + '- {0}'.format(dep))
                    elif format == 'rst' and Package(dep).has_file('SPKG.rst'):
                        # This RST label is set in src/doc/bootstrap
                        printed.append(indent2 + '- :ref:`spkg_{0}`'.format(dep))
                    else:
                        printed.append(indent2 + '- {0}'.format(dep))
            elif format == 'shell':
                # We single-quote the values because dependencies
                # may contain Makefile variable substitutions
                printed.append('{0}_deps_{1}={2}'.format(
                    t, package_name, quote(' '.join(deps))))
    if not printed:
        return ''
    return '\n'.join(printed) + '\n'
