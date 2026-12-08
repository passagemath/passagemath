# -*- coding: utf-8 -*-
"""
Test the sage-package dependencies commandline utility and the dependencies module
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

import os
import subprocess
import unittest

from sage_bootstrap.dependencies import dependencies_text

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(PATH, 'sage-package')


class DependenciesTestCase(unittest.TestCase):

    def run_command(self, *args, **kwds):
        env = dict(os.environ)
        env.update(kwds.get('env', {}))
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        kwds['env'] = env
        kwds['stdout'] = subprocess.PIPE
        kwds['stderr'] = subprocess.PIPE
        kwds['universal_newlines'] = True
        proc = subprocess.Popen([EXECUTABLE, 'dependencies'] + list(args), **kwds)
        stdout, stderr = proc.communicate()
        return proc.returncode, stdout, stderr

    def test_plain(self):
        self.assertEqual(dependencies_text(['zipp'], format='plain'),
                         '- $(PYTHON)\n- pip\n')

    def test_rst(self):
        self.assertEqual(dependencies_text(['zipp'], format='rst'),
                         '- $(PYTHON)\n- :ref:`spkg_pip`\n')

    def test_shell(self):
        self.assertEqual(dependencies_text(['zipp'], format='shell'),
                         "build_deps_zipp=''\n"
                         "order_only_deps_zipp='$(PYTHON) pip'\n"
                         "optional_deps_zipp=''\n"
                         "runtime_deps_zipp=''\n"
                         "check_deps_zipp=''\n")

    def test_types(self):
        self.assertEqual(dependencies_text(['zipp'], format='plain', types=['build']), '')
        self.assertEqual(dependencies_text(['zipp'], format='plain', types=['order_only']),
                         '- $(PYTHON)\n- pip\n')

    def test_multiple_packages(self):
        self.assertEqual(dependencies_text(['zipp', 'zipp'], format='plain'),
                         'zipp:\n'
                         '        - $(PYTHON)\n'
                         '        - pip\n'
                         'zipp:\n'
                         '        - $(PYTHON)\n'
                         '        - pip\n')
        self.assertTrue(dependencies_text(['zipp', '4ti2'], format='rst')
                        .endswith('\n4ti2\n~~~~\n\n- $(MP_LIBRARY)\n'
                                  '- :ref:`spkg_glpk`\n- :ref:`spkg_zlib`\n'))

    def test_bad_format(self):
        self.assertRaises(ValueError, dependencies_text, ['zipp'], format='json')

    def test_commandline(self):
        rc, stdout, stderr = self.run_command('--format=rst', 'zipp')
        self.assertEqual(rc, 0)
        self.assertEqual(stdout, dependencies_text(['zipp'], format='rst'))

        rc, stdout, stderr = self.run_command('--runtime', '--order-only',
                                              '--format=shell', 'zipp')
        self.assertEqual(rc, 0)
        # the types are listed in a fixed order, not in the order of the options
        self.assertEqual(stdout, dependencies_text(['zipp'], format='shell',
                                                   types=['order_only', 'runtime']))


if __name__ == '__main__':
    unittest.main()
