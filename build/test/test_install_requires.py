# -*- coding: utf-8 -*-
"""
Test the sage-spkg-install-requires commandline utility and the install_requires module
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
import shutil
import subprocess
import tempfile
import unittest

from io import open

from sage_bootstrap.install_requires import (CHANGEQUOTE_BEGIN, CHANGEQUOTE_END,
                                             install_requires, m4_definitions, m4_file_text,
                                             spkgs_with_install_requires)

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(PATH, 'sage-spkg-install-requires')


class InstallRequiresTestCase(unittest.TestCase):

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

    def test_spkgs(self):
        spkgs = spkgs_with_install_requires()
        self.assertEqual(spkgs, sorted(spkgs))
        self.assertIn('_sagemath', spkgs)
        self.assertIn('numpy', spkgs)
        # gmp is not a Python package, so it declares no requirements
        self.assertNotIn('gmp', spkgs)

    def test_install_requires(self):
        self.assertEqual(install_requires('numpy'), ('numpy >=2.1', "'numpy >=2.1',"))
        self.assertEqual(install_requires('zipp'), ('zipp >=0.5.2', "'zipp >=0.5.2',"))

    def test_m4_definitions(self):
        versions, versions_toml, configures = m4_definitions(['zipp'])
        self.assertEqual(versions, ['define(>>>SPKG_INSTALL_REQUIRES_zipp<<<, >>>zipp >=0.5.2<<<)dnl'])
        self.assertEqual(versions_toml,
                         ["define(>>>SPKG_INSTALL_REQUIRES_zipp<<<, >>>'zipp >=0.5.2',<<<)dnl"])
        self.assertEqual(configures,
                         ["m4_define([SPKG_INSTALL_REQUIRES_zipp], [['zipp >=0.5.2',]])dnl"])

    def test_multiline_requirement(self):
        # cysignals declares several requirements; m4 definitions hold a single line
        versions, versions_toml, configures = m4_definitions(['cysignals'])
        self.assertEqual(len(versions), 1)
        self.assertNotIn('\n', versions[0])
        self.assertIn("'cysignals !=1.12.4; sys_platform == \"win32\"', "
                      "'cysignals >= 1.12.6; python_version >= \"3.14\"', "
                      "'cysignals >=1.11.2, != 1.12.0',", versions_toml[0])

    def test_double_quote_escaping(self):
        # The m4_define form used by m4/sage_spkg_configures.m4 escapes double quotes
        versions, versions_toml, configures = m4_definitions(['cysignals'])
        self.assertIn('python_version >= "3.14"', versions_toml[0])
        self.assertIn('python_version >= \\"3.14\\"', configures[0])

    def test_m4_file_text(self):
        text = m4_file_text(['define(>>>X<<<, >>>1<<<)dnl'])
        self.assertEqual(text, CHANGEQUOTE_BEGIN + '\ndefine(>>>X<<<, >>>1<<<)dnl\n'
                         + CHANGEQUOTE_END + '\n')

    def test_commandline(self):
        spkgs = spkgs_with_install_requires()
        expected_versions, expected_versions_toml, expected_configures = m4_definitions(spkgs)
        tmpdir = tempfile.mkdtemp()
        try:
            versions = os.path.join(tmpdir, 'sage_spkg_versions.m4')
            versions_toml = os.path.join(tmpdir, 'sage_spkg_versions_toml.m4')
            rc, stdout, stderr = self.run_command('--versions', versions,
                                                  '--versions-toml', versions_toml)
            self.assertEqual(rc, 0)
            with open(versions, encoding='utf-8') as f:
                self.assertEqual(f.read(), m4_file_text(expected_versions))
            with open(versions_toml, encoding='utf-8') as f:
                self.assertEqual(f.read(), m4_file_text(expected_versions_toml))
            self.assertEqual(stdout, '\n'.join(expected_configures) + '\n')
        finally:
            shutil.rmtree(tmpdir)

    def test_usage(self):
        rc, stdout, stderr = self.run_command('--help')
        self.assertEqual(rc, 0)
        self.assertIn('SPKG_INSTALL_REQUIRES', stdout)


if __name__ == '__main__':
    unittest.main()
