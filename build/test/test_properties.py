# -*- coding: utf-8 -*-
"""
Test the sage-package properties commandline utility, the properties module
and the data that it provides for SAGE_ROOT/bootstrap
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
from sage_bootstrap.bootstrap_data import bootstrap_data_text
from sage_bootstrap.expand_class import PackageClass

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(PATH, 'sage-package')
BOOTSTRAP_DATA = os.path.join(PATH, 'sage-package-bootstrap-data')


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


class BootstrapDataTestCase(unittest.TestCase):

    def run_command(self, *args):
        env = dict(os.environ)
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        proc = subprocess.Popen([EXECUTABLE] + list(args), env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        stdout, stderr = proc.communicate()
        return proc.returncode, stdout, stderr

    def text(self, output):
        """Decode the output of a subprocess (Python 2 gives bytes)."""
        if not isinstance(output, type(u'')):
            output = output.decode('utf-8')
        return output

    def test_script(self):
        env = dict(os.environ)
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        proc = subprocess.Popen([BOOTSTRAP_DATA], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        stdout, stderr = proc.communicate()
        self.assertEqual(proc.returncode, 0, stderr)
        self.assertEqual(self.text(stdout), bootstrap_data_text())

    def test_properties_match_commandline(self):
        text = bootstrap_data_text()
        index = text.index('spkg_names=')
        rc, properties, stderr = self.run_command('properties', '--format=shell', ':all:')
        self.assertEqual(rc, 0)
        self.assertEqual(text[:index].rstrip('\n'),
                         self.text(properties).rstrip('\n'))

    def test_name_lists_match_commandline(self):
        text = bootstrap_data_text()
        assignments = {}
        for line in text[text.index('spkg_names='):].splitlines():
            key, _, value = line.partition('=')
            self.assertTrue(value.startswith("'") and value.endswith("'"), line)
            assignments[key] = value[1:-1].split()
        for variable, args in [('spkg_names', []),
                               ('spkg_names_standard', [':standard:']),
                               ('spkg_names_optional_or_experimental',
                                [':optional:', ':experimental:']),
                               ('spkg_names_with_spkg_configure',
                                ['--has-file', 'spkg-configure.m4'])]:
            rc, names, stderr = self.run_command('list', *args)
            self.assertEqual(rc, 0)
            names = self.text(names).split()
            self.assertTrue(names)
            self.assertEqual(assignments[variable], names)


if __name__ == '__main__':
    unittest.main()
