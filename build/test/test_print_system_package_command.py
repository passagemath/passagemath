# -*- coding: utf-8 -*-
"""
Test the sage-print-system-package-command commandline utility
and the print_system_package_command module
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

from sage_bootstrap.print_system_package_command import (print_system_package_command,
                                                         shell_quote)

PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'bin'
)

EXECUTABLE = os.path.join(PATH, 'sage-print-system-package-command')


class PrintSystemPackageCommandTestCase(unittest.TestCase):

    def run_command(self, *args, **kwds):
        env = dict(os.environ)
        env.pop('OUTPUT_RST', None)
        env.update(kwds.get('env', {}))
        env['PATH'] = PATH + os.pathsep + env.get('PATH', '')
        kwds['env'] = env
        kwds['stdout'] = subprocess.PIPE
        kwds['stderr'] = subprocess.PIPE
        kwds['universal_newlines'] = True
        proc = subprocess.Popen([EXECUTABLE] + list(args), **kwds)
        stdout, stderr = proc.communicate()
        return proc.returncode, stdout, stderr

    def test_shell_quote(self):
        self.assertEqual(shell_quote('4ti2'), '4ti2')
        self.assertEqual(shell_quote('--no-install-recommends'), '--no-install-recommends')
        self.assertEqual(shell_quote('a,b'), 'a\\,b')
        self.assertEqual(shell_quote('<nixpkgs>'), '\\<nixpkgs\\>')
        self.assertEqual(shell_quote('#foo'), '\\#foo')
        self.assertEqual(shell_quote('a#b'), 'a#b')

    def test_debian_install(self):
        self.assertEqual(print_system_package_command('debian', 'install', ['zlib1g-dev']),
                         'apt-get install zlib1g-dev \n')

    def test_spkg_install(self):
        self.assertEqual(print_system_package_command('spkg', 'install', ['zlib']),
                         'sage -i zlib \n')
        # with spkg=True the names are translated
        self.assertEqual(print_system_package_command('debian', 'install', ['zlib'], spkg=True),
                         'apt-get install libz-dev \n')

    def test_pip_install(self):
        # the shell metacharacters of the requirement are quoted, as printf %q does
        self.assertEqual(print_system_package_command('pip', 'install', ['cython'], spkg=True),
                         'pip install cython\\>=3.1.0\\,\\<3.4.0 \n')

    def test_repology(self):
        self.assertEqual(print_system_package_command('repology', 'install', ['zlib']),
                         '# See https://repology.org/project/zlib/versions\n')
        self.assertEqual(print_system_package_command('repology', 'install', ['zlib', 'gmp']),
                         '# See https://repology.org/project/zlib/versions, '
                         'https://repology.org/project/gmp/versions\n')

    def test_no_package_needed(self):
        self.assertEqual(print_system_package_command('nix', 'install', []),
                         '# No package needed\n')
        self.assertEqual(print_system_package_command('alpine', 'install', []),
                         '# No package needed\n')

    def test_rst(self):
        self.assertEqual(print_system_package_command('debian', 'install', ['zlib1g-dev'],
                                                      output_rst=True, indent='   '),
                         '\n   .. CODE-BLOCK:: bash\n\n   apt-get install zlib1g-dev \n\n')

    def test_verbose(self):
        self.assertEqual(
            print_system_package_command('homebrew', 'setup-build-env',
                                         verbose=True, comment='    '),
            '    \n'
            '    Homebrew can issue suggestions regarding keg-only packages.\n'
            '    The following command is to automatically apply these suggestions\n'
            '    for packages relevant for Sage to make them available for the build.\n'
            '    Run it once to apply the suggestions for the current session.\n'
            '    Add it to your shell profile to apply them for all future sessions.\n'
            '    \n'
            'source {0}/.homebrew-build-env\n'.format(os.environ.get('SAGE_ROOT') or '.'))

    def test_options(self):
        self.assertEqual(
            print_system_package_command('fedora', 'install', ['zlib-devel'],
                                         yes=True, sudo=True),
            'sudo dnf install -y --allowerasing zlib-devel \n')
        self.assertEqual(
            print_system_package_command('debian', 'install', ['zlib1g-dev'],
                                         ignore_missing=True),
            'for pkg in zlib1g-dev; do apt-get install  $pkg || true; done\n')

    def test_wrap(self):
        self.assertEqual(
            print_system_package_command('debian', 'install',
                                         ['a1', 'a2', 'a3', 'a4', 'a5', 'a6'],
                                         wrap=20, prompt='$ ', continuation='  '),
            '$ apt-get install a1 \\\n'
            '  a2 a3 a4 a5 a6\n')

    def test_unknown_command(self):
        self.assertEqual(print_system_package_command('slackware', 'frobnicate', ['zlib1g-dev']),
                         '# frobnicate the following packages: zlib1g-dev\n')
        self.assertEqual(print_system_package_command('debian', 'frobnicate', ['zlib1g-dev']),
                         'apt-get frobnicate zlib1g-dev \n')
        self.assertEqual(print_system_package_command('debian', 'update', []),
                         'apt-get update \n')

    def test_commandline(self):
        rc, stdout, stderr = self.run_command('debian', '--spkg', 'install', 'zlib')
        self.assertEqual(rc, 0)
        self.assertEqual(stdout, 'apt-get install libz-dev \n')

        rc, stdout, stderr = self.run_command('debian', '--format=rst', 'install', 'zlib1g-dev')
        self.assertEqual(rc, 0)
        self.assertEqual(stdout, '\n.. CODE-BLOCK:: bash\n\napt-get install zlib1g-dev \n\n')

        rc, stdout, stderr = self.run_command('debian', '--wrap', '--prompt', 'install',
                                              'a1', 'a2', 'a3', 'a4', 'a5', 'a6')
        self.assertEqual(rc, 0)
        self.assertTrue(stdout.startswith('$ apt-get install a1 a2'))

    def test_commandline_output_rst_env(self):
        rc, stdout, stderr = self.run_command('debian', 'install', 'zlib1g-dev',
                                              env={'OUTPUT_RST': '1'})
        self.assertEqual(rc, 0)
        self.assertTrue(stdout.startswith('\n.. CODE-BLOCK:: bash\n\n'))
        # --format=plain overrides OUTPUT_RST
        rc, stdout, stderr = self.run_command('debian', '--format=plain', 'install',
                                              'zlib1g-dev', env={'OUTPUT_RST': '1'})
        self.assertEqual(rc, 0)
        self.assertEqual(stdout, 'apt-get install zlib1g-dev \n')

    def test_commandline_usage(self):
        rc, stdout, stderr = self.run_command()
        self.assertEqual(rc, 1)
        self.assertIn('usage: ', stderr)

        rc, stdout, stderr = self.run_command('debian')
        self.assertEqual(rc, 1)
        self.assertIn('usage: ', stderr)

    def test_commandline_unknown_option(self):
        rc, stdout, stderr = self.run_command('debian', '--bogus', 'install', 'zlib1g-dev')
        self.assertEqual(rc, 1)
        self.assertIn('unknown option --bogus', stderr)


if __name__ == '__main__':
    unittest.main()
