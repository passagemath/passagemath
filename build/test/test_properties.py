# -*- coding: utf-8 -*-
"""
Test the sage-package properties commandline utility and the properties module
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

from sage_bootstrap.properties import DEFAULT_PROPS, properties_text
from sage_bootstrap.expand_class import PackageClass

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(PATH, 'sage-package')


class PropertiesTestCase(unittest.TestCase):

    def run_command(self, *args, **kwds):
        env = dict(os.environ)
        env.update(kwds.get('env', {}))
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        kwds['env'] = env
        kwds['stdout'] = subprocess.PIPE
        kwds['stderr'] = subprocess.PIPE
        kwds['universal_newlines'] = True
        proc = subprocess.Popen([EXECUTABLE] + list(args), **kwds)
        stdout, stderr = proc.communicate()
        return proc.returncode, stdout, stderr

    def text(self, output):
        """Decode the output of a subprocess (Python 2 gives bytes)."""
        if not isinstance(output, type(u'')):
            output = output.decode('utf-8')
        return output

    def test_plain(self):
        self.assertEqual(properties_text(['zipp'], props=['type']),
                         '        type:                        standard\n')

    def test_shell(self):
        self.assertEqual(properties_text(['zipp'], props=['type'], format='shell'),
                         'type_zipp=standard\n')
        # values that need quoting are quoted
        text = properties_text(['zipp'], props=['description'], format='shell')
        self.assertTrue(text.startswith("description_zipp='"))

    def test_none_values(self):
        # _prereq has no version file; a missing version becomes 'none'
        self.assertEqual(properties_text(['_prereq'], props=['version'], format='shell'),
                         'version__prereq=none\n')
        self.assertEqual(properties_text(['zipp'], props=['version'], format='shell'),
                         'version_zipp=3.23.0\n')

    def test_default_props(self):
        text = properties_text(['zipp'], format='shell')
        for prop in DEFAULT_PROPS:
            self.assertIn('{0}_zipp='.format(prop), text)

    def test_commandline(self):
        for format in ('plain', 'shell'):
            rc, stdout, stderr = self.run_command(
                'properties', '--format=' + format, ':standard:')
            self.assertEqual(rc, 0)
            self.assertEqual(self.text(stdout), properties_text(
                PackageClass(':standard:').names, format=format))


if __name__ == '__main__':
    unittest.main()
