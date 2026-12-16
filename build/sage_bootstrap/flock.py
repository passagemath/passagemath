#!/usr/bin/env sage-bootstrap-python
# vim: set filetype=python:
"""
This script runs the given command under a file lock (similar to the flock
command on some systems).
"""

# This is originally motivated by pip, but has since been generalized.  We
# should avoid running pip while uninstalling a package because that is prone
# to race conditions. This script runs pip under a lock.  For details, see
# https://github.com/sagemath/sage/issues/21672

import fcntl
import os
import sys
import argparse
import errno
import subprocess

from sage_bootstrap.compat import quote


def _keeps_lock_across_exec():
    """
    Whether handing the process over to the command keeps the lock.

    On POSIX systems the lock is attached to the open file description, which
    exec keeps, so the command can simply replace this process.  Cygwin (and
    thus MSYS2) implements flock with an NT byte-range lock, which Windows
    associates with the locking process, and it can only emulate exec of a
    native Windows program -- such as the Python that runs pip on MSYS2 -- by
    starting a new process and closing the descriptors of the old one.  There
    the lock has to stay in this process, which then waits for the command.
    """
    return not sys.platform.startswith(('msys', 'cygwin'))


class FileType(argparse.FileType):
    """
    Version of argparse.FileType with the option to ensure that the full path
    to the file exists.
    """

    def __init__(self, mode='r', makedirs=False):
        # Note, the base class __init__ takes other arguments too depending on
        # the Python version but we don't care about them for this purpose
        super(FileType, self).__init__(mode=mode)
        self._makedirs = makedirs

    def _make_dirs(self, string):
        if self._makedirs and string != '-':
            dirname = os.path.dirname(string)
            if dirname:
                try:
                    os.makedirs(dirname)
                except OSError as exc:
                    if exc.errno != errno.EEXIST:
                        raise argparse.ArgumentTypeError(
                            "can't create '{0}': {1}".format(dirname, exc))

    def __call__(self, string):
        self._make_dirs(string)

        return super(FileType, self).__call__(string)


class LockFileType(FileType):
    """
    Like FileType, but opens a lock file the way locking wants it: without
    truncating an existing file, and with read access alone when the file
    cannot be written, since a shared lock needs no write access either.
    """

    def __call__(self, string):
        if string == '-':
            return super(LockFileType, self).__call__(string)

        self._make_dirs(string)
        try:
            return open(string, 'r+')
        except (IOError, OSError) as exc:
            if exc.errno == errno.ENOENT:
                # Create it; appending never truncates.
                return open(string, 'a')
            if exc.errno in (errno.EACCES, errno.EPERM):
                # No write access; a shared lock only needs to read the file.
                return open(string, 'r')
            raise


class IntOrFileType(LockFileType):
    """
    Like LockFileType but also accepts an int (e.g. for a file descriptor).
    """

    def __call__(self, string):
        try:
            return int(string)
        except ValueError:
            return super(IntOrFileType, self).__call__(string)


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('-s', '--shared', action='store_true',
                       help='create a shared lock')

    # Note: A exclusive lock is created by default if no other flags are given,
    # but supplying the --exclusive flag explicitly may help clarity
    group.add_argument('-x', '--exclusive', action='store_true',
                       help='create an exclusive lock (the default)')
    group.add_argument('-u', '--unlock', action='store_true',
                       help='release a lock held on the given file descriptor')
    parser.add_argument('lock', metavar='LOCK',
                        type=IntOrFileType(makedirs=True),
                        help='filename of the lock an integer file descriptor')
    parser.add_argument('command', metavar='COMMAND', nargs=argparse.REMAINDER,
                        help='command to run with the lock including any '
                             'arguments to that command')

    args = parser.parse_args(argv)

    if args.shared:
        locktype = fcntl.LOCK_SH
    elif args.unlock:
        locktype = fcntl.LOCK_UN
    else:
        locktype = fcntl.LOCK_EX

    lock = args.lock
    command = args.command

    if isinstance(lock, int) and command:
        parser.error('sage-flock does not accept a command when passed '
                     'a file descriptor number')

    if args.unlock and not isinstance(lock, int):
        parser.error('sage-flock -u can only release a lock on a file '
                     'descriptor inherited from the process that took it; '
                     'a lock on a lock file is released when the process '
                     'holding it exits')

    # First try a non-blocking lock such that we can give an informative
    # message while the user is waiting.
    try:
        fcntl.flock(lock, locktype | fcntl.LOCK_NB)
    except IOError as exc:
        if locktype == fcntl.LOCK_SH:
            kind = "shared"
        elif locktype == fcntl.LOCK_UN:
            # This shouldn't happen
            sys.stderr.write(
                "Unexpected error trying to unlock fd: {0}\n".format(exc))
            return 1
        else:
            kind = "exclusive"

        sys.stderr.write("Waiting for {0} lock to run {1} ... ".format(
            kind, ' '.join(quote(arg) for arg in command)))
        sys.stderr.flush()
        fcntl.flock(lock, locktype)
        sys.stderr.write("ok\n")
        sys.stderr.flush()

    # The command has to inherit the locked file descriptor: Python 3 opens
    # files non-inheritable (PEP 446), so execvp would close it and drop the
    # lock before the command runs.  Python 2 knows nothing of this and
    # inherits the descriptor anyway.
    if not isinstance(lock, int) and hasattr(os, 'set_inheritable'):
        os.set_inheritable(lock.fileno(), True)

    if not (args.unlock or isinstance(lock, int)):
        if _keeps_lock_across_exec():
            os.execvp(command[0], command)
        else:
            # close_fds=False keeps the locked descriptor in the command and
            # its descendants, as exec would.
            status = subprocess.call(command, close_fds=False)
            # Propagate the command's exit status, including death by a
            # signal, as exec would have.
            sys.exit(status if status >= 0 else 128 - status)


if __name__ == '__main__':
    sys.exit(run())
