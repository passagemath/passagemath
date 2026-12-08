# -*- coding: utf-8 -*-
"""
Test the installation documentation generator (sage_bootstrap.installation_docs)
and the bootstrap_system_packages script of the sagemath_doc_html SPKG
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

from sage_bootstrap.installation_docs import (DOC_VARIANTS, installation_doc_packages,
                                              installation_doc_text, write_installation_docs)

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'pkgs', 'sagemath_doc_html', 'bootstrap_system_packages'
)


class InstallationDocsTestCase(unittest.TestCase):

    def test_packages(self):
        packages = installation_doc_packages('debian')
        self.assertEqual(sorted(packages), sorted(DOC_VARIANTS))
        for variant in DOC_VARIANTS:
            self.assertEqual(packages[variant], sorted(set(packages[variant])))
        self.assertIn('libgmp-dev', packages[''])
        self.assertIn('texlive-latex-extra', packages['-recommended'])
        self.assertIn('git', packages['-develop'])
        # SPKGs that are already listed in another variant are not repeated
        self.assertNotIn('git', packages[''])
        # a system package appears at most once
        self.assertEqual(len(packages['']), len(set(packages[''])))

    def test_packages_without_system_packages(self):
        # OK on systems for which few SPKGs declare distros files
        packages = installation_doc_packages('homebrew')
        self.assertIsInstance(packages[''], list)

    def test_text(self):
        self.assertEqual(installation_doc_text('spkg', ['zlib']).strip(), '$ sage -i zlib')
        self.assertEqual(installation_doc_text('debian', []), '# No package needed\n')

    def test_write(self):
        tmpdir = tempfile.mkdtemp()
        try:
            write_installation_docs(['debian'], output_dir=tmpdir, quiet=True)
            names = sorted(os.listdir(tmpdir))
            self.assertEqual(names, ['debian-develop.txt', 'debian-optional.txt',
                                     'debian-recommended.txt', 'debian.txt'])
            packages = installation_doc_packages('debian')
            for variant in DOC_VARIANTS:
                with open(os.path.join(tmpdir, 'debian' + variant + '.txt'),
                          encoding='utf-8') as f:
                    self.assertEqual(f.read(),
                                     installation_doc_text('debian', packages[variant]))
            with open(os.path.join(tmpdir, 'debian.txt'), encoding='utf-8') as f:
                self.assertTrue(f.read().startswith('$ sudo apt-get install'))
        finally:
            shutil.rmtree(tmpdir)

    def test_script(self):
        # The script writes below SAGE_ROOT, so only its guard is tested here;
        # the output itself is covered by test_write.
        env = dict(os.environ)
        env.pop('SAGE_ROOT', None)
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        proc = subprocess.Popen([EXECUTABLE, 'spkg'], env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                universal_newlines=True)
        stdout, stderr = proc.communicate()
        self.assertEqual(proc.returncode, 1)
        self.assertIn('Please run the top-level bootstrap script', stderr)


if __name__ == '__main__':
    unittest.main()
