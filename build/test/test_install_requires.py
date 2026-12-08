# -*- coding: utf-8 -*-
"""
Test the module that provides the m4 definitions of the Python package requirements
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

import unittest

from sage_bootstrap.install_requires import (CHANGEQUOTE_BEGIN, CHANGEQUOTE_END,
                                             install_requires, m4_definitions, m4_file_text,
                                             spkgs_with_install_requires)


class InstallRequiresTestCase(unittest.TestCase):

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


if __name__ == '__main__':
    unittest.main()
