# -*- coding: utf-8 -*-
"""
Print the shell command that installs given packages with a system package manager

This is the implementation of the script
``build/bin/sage-print-system-package-command``; see
:func:`print_system_package_command`.
"""

# ****************************************************************************
#       Copyright (C) 2020-2026 Matthias Koeppe <mkoeppe@math.ucdavis.edu>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 2 of the License, or
# (at your option) any later version.
#                  https://www.gnu.org/licenses/
# ****************************************************************************

from __future__ import print_function, unicode_literals

import os
import sys
import textwrap

from sage_bootstrap.get_system_packages import get_system_packages, guess_package_system


#: The characters that bash's ``printf %q`` leaves unescaped.
_SHELL_SAFE = frozenset(
    'abcdefghijklmnopqrstuvwxyz'
    'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    '0123456789'
    '_@%+=:./~#-'
)


def shell_quote(word):
    """
    Quote ``word`` for the shell the way ``printf %q`` does.

    A ``~`` or ``#`` in the first position is escaped because it would be
    special there.

    EXAMPLES::

        >>> shell_quote('4ti2')
        '4ti2'
        >>> shell_quote('--no-install-recommends')
        '--no-install-recommends'
    """
    return ''.join('\\' + c if c not in _SHELL_SAFE or (c in '~#' and not i) else c
                   for i, c in enumerate(word))


def print_system_package_command(system, command, packages=(), spkg=False,
                                 output_rst=False, verbose=False, comment=None,
                                 sudo=False, indent='', prompt='', continuation='',
                                 wrap=None, no_install_recommends=False,
                                 yes=False, ignore_missing=False):
    """
    Return the shell command(s) that ``command`` (``install``, ``update``, ...)
    given ``packages`` with the system package manager ``system``.

    INPUT:

    - ``system`` -- string; a system package manager (``debian``, ``arch``,
      ``conda``, ``pip``, ``spkg``, ``repology``, ...)

    - ``command`` -- string; the package manager command (``install``,
      ``update``, ``remove``, ...) or one of the verbs implemented here
      (``setup-build-env``)

    - ``packages`` -- list of strings; SPKG names if ``spkg`` is true, system
      package names otherwise

    - ``spkg`` -- boolean (default: false); whether ``packages`` are SPKG names
      that are translated with :func:`get_system_packages`

    - ``output_rst`` -- boolean (default: false); format the output as
      reStructuredText code blocks

    - ``verbose`` -- boolean (default: false); also print the explanatory
      comment lines

    - ``comment`` -- string or ``None`` (default: ``None``); the comment prefix.
      The default is ``'# '``, or the empty string when ``output_rst`` is true.

    - ``sudo`` -- boolean (default: false); print ``sudo`` for package managers
      that need it for non-root users

    - ``indent`` -- string (default: ``''``); prepend this to every line

    - ``prompt``, ``continuation`` -- strings (default: ``''``); prepend these
      to the first, respectively the following, lines of a shell command

    - ``wrap`` -- integer or ``None`` (default: ``None``); wrap shell commands
      of six or more words to this line length

    - ``no_install_recommends``, ``yes``, ``ignore_missing`` -- booleans
      (default: false); pass the corresponding options to the package manager

    OUTPUT: a string, with a line separator after every line

    EXAMPLES::

        >>> print_system_package_command('debian', 'install', ['zlib1g-dev'])
        'apt-get install zlib1g-dev \\n'
        >>> print_system_package_command('spkg', 'install', ['zlib'], spkg=True)
        'sage -i zlib \\n'
        >>> print_system_package_command('repology', 'install', ['zlib'])
        '# See https://repology.org/project/zlib/versions\\n'
    """
    if comment is None:
        comment = '' if output_rst else '# '
    comment = indent + comment
    prompt = indent + prompt
    continuation = indent + continuation

    if spkg and system != 'spkg':
        system_packages = get_system_package_names(system, packages)
    else:
        system_packages = ' '.join(packages)

    lines = []

    def print_shell_command(*args):
        if output_rst:
            lines.append('')
            lines.append(indent + '.. CODE-BLOCK:: bash')
            lines.append('')
        # Each argument is expanded unquoted, so it is subject to word splitting;
        # a quoted argument reaches the loop as a single positional parameter
        # but is still split when it is printed.
        words = []
        for arg in args:
            words.extend(arg.split())
        quoted = ''
        for word in words:
            quoted += shell_quote(word) + ' '
        quoted = quoted.replace('@@MINGW_PACKAGE_PREFIX@', '${MINGW_PACKAGE_PREFIX}')
        if not wrap or len(args) < 6:
            lines.append(prompt + quoted)
        else:
            lines.append(' \\\n'.join(textwrap.wrap(
                quoted, wrap,
                initial_indent=prompt, subsequent_indent=continuation,
                break_long_words=False, break_on_hyphens=False)))
        if output_rst:
            lines.append('')

    def print_comment(text):
        if output_rst:
            lines.append('')
        lines.append(comment + text)

    def print_verbose_comment(text=''):
        if verbose:
            lines.append(comment + text)

    def print_no_package_needed():
        if not system_packages:
            print_comment('No package needed')

    options = ''
    env = ''
    system_packages_args = system_packages.split()

    if system.startswith('homebrew') and command == 'setup-build-env':
        print_verbose_comment()
        print_verbose_comment('Homebrew can issue suggestions regarding keg-only packages.')
        print_verbose_comment('The following command is to automatically apply these suggestions')
        print_verbose_comment('for packages relevant for Sage to make them available for the build.')
        print_verbose_comment('Run it once to apply the suggestions for the current session.')
        print_verbose_comment('Add it to your shell profile to apply them for all future sessions.')
        print_verbose_comment()
        lines.append('{0}source {1}/.homebrew-build-env'.format(
            prompt, os.environ.get('SAGE_ROOT') or '.'))
    elif system.startswith('macports') and command == 'setup-build-env':
        print_verbose_comment()
        print_verbose_comment('WARNING: Use of MacPorts is experimental')
        print_verbose_comment()
        print_verbose_comment('MacPorts does not provide unversioned gfortran executables by default')
        print_verbose_comment('To make gfortran available (and build with gcc from XCode), use:')
        print_verbose_comment()
        if verbose:
            print_shell_command('./configure', 'FC=gfortran-mp-11')
    elif command == 'setup-build-env':
        pass  # Nothing needed
    elif (system.startswith('debian') or system.startswith('ubuntu')) and command == 'update':
        print_shell_command(*(_sudo_words(sudo) + ['apt-get'] + [command]
                              + system_packages_args))
    elif system.startswith('debian') or system.startswith('ubuntu'):
        if no_install_recommends:
            options += ' --no-install-recommends'
        if yes:
            options += ' --yes'
            env = 'DEBIAN_FRONTEND=noninteractive '
        if ignore_missing:
            # There is an --ignore-missing option for apt-get, but it only ignores
            # download errors, not completely missing packages.
            if system_packages:
                lines.append('for pkg in {0}; do {1}{2}apt-get {3} {4} $pkg || true; done'.format(
                    system_packages, _sudo(sudo), env, command, options))
        elif system_packages:
            print_shell_command(*(_sudo_words(sudo) + _env_words(env) + ['apt-get']
                                  + [command] + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and (system.startswith('fedora')
                                   or system.startswith('redhat')
                                   or system.startswith('centos')):
        if yes:
            options += ' -y --allowerasing'
        if ignore_missing:
            options += ' --skip-unavailable'
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['dnf'] + [command]
                                  + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('gentoo'):
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['emerge'] + system_packages_args))
        print_no_package_needed()
    elif command == 'update' and (system.startswith('arch')
                                  or system.startswith('msys')
                                  or system.startswith('mingw')):
        print_shell_command(' '.join(_sudo_words(sudo) + ['pacman', '-Sy']))
    elif command == 'install' and (system.startswith('arch')
                                   or system.startswith('msys')
                                   or system.startswith('mingw')):
        if yes:
            options += ' --noconfirm'
        if ignore_missing:
            if system_packages:
                lines.append('for pkg in {0}; do {1}pacman -S {2} $pkg || true; done'.format(
                    system_packages, _sudo(sudo), options))
        elif system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['pacman', '-S']
                                  + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'update' and system.startswith('void'):
        print_shell_command(' '.join(_sudo_words(sudo) + ['xbps-install', '-Suy']))
    elif command == 'install' and system.startswith('void'):
        if yes:
            options += ' --yes'
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['xbps-install']
                                  + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('opensuse'):
        options_pre = ''
        if yes:
            options_pre = '--non-interactive'
        if ignore_missing:
            options_pre += ' --ignore-unknown'
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['zypper']
                                  + options_pre.split() + [command]
                                  + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and 'conda' in system:
        if yes:
            options += ' --yes'
        if system_packages:
            print_shell_command(*(['conda', command]
                                  + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('homebrew'):
        if yes:
            options += ' --overwrite'
        if system_packages:
            print_shell_command(*(['brew', command]
                                  + options.split() + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('macports'):
        if yes:
            options += ' -N'
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['port']
                                  + options.split() + [command] + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('slackware'):
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['slackpkg', command]
                                  + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('freebsd'):
        if system_packages:
            print_shell_command(*(_sudo_words(sudo) + ['pkg', command]
                                  + system_packages_args))
        print_no_package_needed()
    elif command == 'install' and system.startswith('nix'):
        if system_packages:
            print_shell_command("nix-env -f '<nixpkgs>' --install --attr {0}".format(
                system_packages))
        print_no_package_needed()
    elif system == 'alpine' and command == 'update':
        print_shell_command('apk update')
    elif system == 'alpine' and command == 'install':
        if ignore_missing:
            if system_packages:
                lines.append('for pkg in {0}; do apk add $pkg || true; done'.format(
                    system_packages))
        elif system_packages:
            print_shell_command(*(['apk', 'add'] + system_packages_args))
        print_no_package_needed()
    elif system == 'pip' and command == 'install':
        if system_packages:
            print_shell_command(*(['pip', command] + system_packages_args))
        print_no_package_needed()
    elif system == 'cpan' and command == 'install':
        if system_packages:
            print_shell_command(*(['cpan', '-i'] + system_packages_args))
        print_no_package_needed()
    elif system == 'spkg' and command == 'install':
        if system_packages:
            print_shell_command(*(['sage', '-i'] + system_packages_args))
        print_no_package_needed()
    elif system == 'repology' and command == 'install':
        if system_packages:
            links = ', '.join('https://repology.org/project/{0}/versions'.format(pkg)
                              for pkg in system_packages_args)
            print_comment('See {0}'.format(links))
    elif command == 'update':
        pass  # Nothing needed
    else:
        print_comment('{0} the following packages: {1}'.format(command, system_packages))

    if not lines:
        return ''
    return '\n'.join(lines) + '\n'


def _sudo(sudo):
    return 'sudo ' if sudo else ''


def _sudo_words(sudo):
    """The leading ``sudo`` of a shell command, as words"""
    return ['sudo'] if sudo else []


def _env_words(env):
    """The environment assignments in front of a shell command, as words"""
    return env.split()


def get_system_package_names(system, packages):
    """
    Translate SPKG names to the names of the system packages of ``system``.

    OUTPUT: a string; the package names separated by single spaces
    """
    return ' '.join(' '.join(get_system_packages(system, packages)).split())


def parse_options(argv, program):
    """
    Parse the command line of ``sage-print-system-package-command``.

    The option loop stops at the first argument that does not start with ``-``,
    as in the shell implementation; the remaining arguments are the command and
    the package names.

    OUTPUT: a pair (options, remaining arguments), where ``options`` is a dict
    with the keys ``spkg``, ``output_rst``, ``comment``, ``verbose``, ``sudo``,
    ``indent``, ``prompt``, ``continuation``, ``wrap``,
    ``no_install_recommends``, ``yes``, ``ignore_missing``

    EXAMPLES::

        >>> options, rest = parse_options(['--format=rst', '--sudo', 'install', 'zlib'], 'cmd')
        >>> options['output_rst'], options['sudo'], rest
        (True, True, ['install', 'zlib'])
    """
    output_rst = bool(os.environ.get('OUTPUT_RST'))
    options = dict(spkg=False, output_rst=output_rst,
                   comment='' if output_rst else '# ',
                   verbose=False, sudo=False,
                   indent='', prompt='', continuation='', wrap=None,
                   no_install_recommends=False, yes=False, ignore_missing=False)
    i = 0
    while i < len(argv):
        arg = argv[i]
        if not arg.startswith('-') or arg == '-':
            break
        if arg == '--spkg':
            # Whether given package names are SPKG names instead of system package names
            options['spkg'] = True
        elif arg == '--format=plain':
            options['output_rst'] = False
            options['comment'] = '# '
        elif arg == '--format=rst':
            options['output_rst'] = True
            options['comment'] = ''
        elif arg.startswith('--verbose='):
            options['verbose'] = True
            options['comment'] = arg[len('--verbose='):]
        elif arg == '--verbose':
            options['verbose'] = True
        elif arg == '--sudo':
            # Whether to print sudo for package managers that need sudo for non-root users
            options['sudo'] = True
        elif arg.startswith('--indent='):
            options['indent'] = arg[len('--indent='):]
        elif arg.startswith('--prompt='):
            options['prompt'] = arg[len('--prompt='):]
        elif arg == '--prompt':
            options['prompt'] = '$ '
            options['continuation'] = '      '
        elif arg.startswith('--continuation='):
            options['continuation'] = arg[len('--continuation='):]
        elif arg == '--wrap':
            options['wrap'] = 78
        elif arg.startswith('--wrap='):
            options['wrap'] = int(arg[len('--wrap='):])
        elif arg == '--no-install-recommends':
            options['no_install_recommends'] = True
        elif arg == '--yes':
            options['yes'] = True
        elif arg == '--ignore-missing':
            options['ignore_missing'] = True
        else:
            sys.stderr.write('{0}: unknown option {1}\n'.format(program, arg))
            raise SystemExit(1)
        i += 1
    return options, argv[i:]


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]

    program = sys.argv[0] if sys.argv else 'sage-print-system-package-command'

    if not argv:
        system = ''
    else:
        system = argv[0]
    options, remaining = parse_options(argv[1:] if argv else [], program)
    if remaining:
        command = remaining[0]
        packages = remaining[1:]
    else:
        command = ''
        packages = []

    if not system or not command:
        sys.stderr.write(
            'usage: {0} {{auto|debian|arch|conda|...}} [--verbose] [--sudo] [--prompt] '
            '{{update|install|setup-build-env|remove|...}} PACKAGES...\n'.format(program))
        return 1

    if system == 'auto':
        system = guess_package_system()
        if system == 'unknown' or not system:
            sys.stderr.write('unknown package system\n')
            return 1

    try:
        text = print_system_package_command(
            system, command, packages,
            spkg=options['spkg'], output_rst=options['output_rst'],
            verbose=options['verbose'], comment=options['comment'],
            sudo=options['sudo'], indent=options['indent'],
            prompt=options['prompt'], continuation=options['continuation'],
            wrap=options['wrap'],
            no_install_recommends=options['no_install_recommends'],
            yes=options['yes'], ignore_missing=options['ignore_missing'])
    except Exception as e:
        sys.stderr.write('{0}: {1}\n'.format(program, e))
        return 1
    sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
