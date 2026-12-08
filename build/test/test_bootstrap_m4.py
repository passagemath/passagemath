# -*- coding: utf-8 -*-
"""
Test the generation of the m4 files of SAGE_ROOT/bootstrap
(sage_bootstrap.bootstrap_m4 and the script build/bin/sage-bootstrap-m4)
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
import tempfile
import unittest

from io import open

from sage_bootstrap.bootstrap_m4 import configures_text, write_bootstrap_m4
from sage_bootstrap.expand_class import PackageClass
from sage_bootstrap.install_requires import (VERSIONS_M4, VERSIONS_TOML_M4,
                                             m4_definitions, m4_file_text,
                                             spkgs_with_install_requires)

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(PATH, 'sage-bootstrap-m4')


class ConfiguresTextTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = configures_text()
        cls.lines = cls.text.splitlines()

    def test_collect_init(self):
        names = PackageClass(':all:').names
        self.assertEqual(self.lines[0], 'SAGE_SPKG_COLLECT_INIT([{0}])'.format(' '.join(names)))

    def test_sinclude(self):
        sinclude = [line for line in self.lines if line.startswith('m4_sinclude(')]
        self.assertEqual(len(sinclude), len(PackageClass(':all:', has_files=['spkg-configure.m4']).names))
        self.assertIn('m4_sinclude([{0}/spkg-configure.m4])'.format(
            os.path.join(os.environ['SAGE_ROOT'], 'build', 'pkgs', 'zipp')), sinclude)

    def test_definitions(self):
        # the definitions are those of the install_requires module
        expected = m4_definitions(spkgs_with_install_requires())[2]
        self.assertEqual([line for line in self.lines if line.startswith('m4_define(')],
                         expected)

    def test_enable_options(self):
        # standard packages are always enabled
        self.assertIn('AS_VAR_SET_IF([SAGE_ENABLE_zipp], [], [AS_VAR_SET([SAGE_ENABLE_zipp], [yes])])',
                      self.lines)
        # a pip package gets no --enable option, a dummy package only AC_SUBST
        self.assertNotIn('SAGE_SPKG_ENABLE([admcycles]', self.text)
        self.assertIn('AC_SUBST(SAGE_ENABLE_ffmpeg, [if_installed])', self.lines)
        # an ordinary optional package gets both
        self.assertIn('AC_SUBST(SAGE_ENABLE_4ti2, [if_installed])', self.lines)
        self.assertTrue(any(line.startswith('SAGE_SPKG_ENABLE([4ti2], [optional], [4ti2: ')
                            for line in self.lines))

    def test_configure_invocations(self):
        # the ones that use SAGE_PYTHON_PACKAGE_CHECK come after the others
        python_check = [line for line in self.lines if line == 'SAGE_SPKG_CONFIGURE_ADMCYCLES']
        self.assertEqual(len(python_check), 1)
        index_configure = self.lines.index('SAGE_SPKG_CONFIGURE_ZLIB')
        index_python = self.lines.index('SAGE_SPKG_CONFIGURE_ADMCYCLES')
        index_finalize = self.lines.index('SAGE_SPKG_FINALIZE([4ti2], [optional], [normal], [SAGE_LOCAL])')
        self.assertLess(index_configure, index_python)
        self.assertLess(index_python, index_finalize)

    def test_finalize(self):
        finalize = [line for line in self.lines if line.startswith('SAGE_SPKG_FINALIZE(')]
        self.assertEqual(len(finalize), len(PackageClass(':all:').names))
        self.assertEqual(finalize[-1], 'SAGE_SPKG_FINALIZE([zlib], [standard], [normal], [SAGE_LOCAL])')

    def test_block_structure(self):
        # the three blank lines of the file separate the blocks
        self.assertEqual(len([line for line in self.lines if not line]), 3)
        self.assertTrue(self.text.endswith(')\n'))


class WriteBootstrapM4TestCase(unittest.TestCase):

    def test_write(self):
        tmpdir = tempfile.mkdtemp()
        try:
            self.assertIsNone(write_bootstrap_m4(output_dir=tmpdir))
            self.assertEqual(sorted(os.listdir(os.path.join(tmpdir, 'm4'))),
                             ['sage_spkg_configures.m4', 'sage_spkg_versions.m4',
                              'sage_spkg_versions_toml.m4'])
            with open(os.path.join(tmpdir, 'm4', 'sage_spkg_configures.m4'),
                      encoding='utf-8') as f:
                self.assertEqual(f.read(), configures_text())
            for path, index in [(VERSIONS_M4, 0), (VERSIONS_TOML_M4, 1)]:
                with open(os.path.join(tmpdir, path), encoding='utf-8') as f:
                    self.assertEqual(f.read(), m4_file_text(
                        m4_definitions(spkgs_with_install_requires())[index]))
        finally:
            import shutil
            shutil.rmtree(tmpdir)

    def test_files_are_removed_first(self):
        # the files are removed and rewritten, so stale content cannot survive
        tmpdir = tempfile.mkdtemp()
        try:
            write_bootstrap_m4(output_dir=tmpdir)
            with open(os.path.join(tmpdir, 'm4', 'sage_spkg_versions.m4'), 'w') as f:
                f.write(u'stale')
            write_bootstrap_m4(output_dir=tmpdir)
            with open(os.path.join(tmpdir, 'm4', 'sage_spkg_versions.m4'),
                      encoding='utf-8') as f:
                self.assertTrue(f.read().startswith('changequote('))
        finally:
            import shutil
            shutil.rmtree(tmpdir)

    def test_script(self):
        # the script only writes the files; the list of packages with
        # bootstrap scripts is still produced by `sage-package list`
        env = dict(os.environ)
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        proc = subprocess.Popen([EXECUTABLE], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        stdout, stderr = proc.communicate()
        self.assertEqual(proc.returncode, 0, stderr)
        self.assertEqual(stdout, '')
        # BOOTSTRAP_QUIET=no makes it report the files it writes
        env['BOOTSTRAP_QUIET'] = 'no'
        proc = subprocess.Popen([EXECUTABLE], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        stdout, stderr = proc.communicate()
        self.assertEqual(proc.returncode, 0, stderr)
        self.assertEqual(stdout.splitlines(),
                         ["sage-bootstrap-m4: installing 'm4/sage_spkg_configures.m4'",
                          "sage-bootstrap-m4: installing 'm4/sage_spkg_versions.m4'",
                          "sage-bootstrap-m4: installing 'm4/sage_spkg_versions_toml.m4'"])
        # the arguments are not accepted
        proc = subprocess.Popen([EXECUTABLE, 'zipp'], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        stdout, stderr = proc.communicate()
        self.assertEqual(proc.returncode, 1)
        self.assertIn('usage:', stderr)


if __name__ == '__main__':
    unittest.main()
