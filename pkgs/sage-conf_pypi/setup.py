import contextlib
import os
import sys
import shlex
import shutil
import sysconfig
import platform
import fnmatch

from setuptools import setup
from setuptools.dist import Distribution
from distutils.command.build_scripts import build_scripts as distutils_build_scripts
from setuptools.command.build_py import build_py as setuptools_build_py
from setuptools.command.editable_wheel import editable_wheel as setuptools_editable_wheel
from setuptools.command.sdist import sdist as setuptools_sdist
from setuptools.errors import SetupError


# setuptools plugins considered harmful:
# If build isolation is not in use and setuptools_scm is installed,
# then its file_finders entry point is invoked, which we don't need.
# And with setuptools_scm 8, we get more trouble:
# LookupError: pyproject.toml does not contain a tool.setuptools_scm section
# LookupError: setuptools-scm was unable to detect version ...
# We just remove all handling of "setuptools.finalize_distribution_options" entry points.
Distribution._removed = staticmethod(lambda ep: True)

try:
    import fcntl
except ImportError:  # native Windows
    fcntl = None


@contextlib.contextmanager
def _exclusive_lock(path):
    """
    Hold an exclusive lock on the file PATH for the duration of the block.

    Used around the creation and the build of the writable SAGE_ROOT, which
    several packages installing at the same time would otherwise do at the same
    time in the same directory.
    """
    if fcntl is None:
        yield
        return

    # The lock file lives next to the writable SAGE_ROOT in DOT_SAGE, which does
    # not exist yet when passagemath-conf is installed on a fresh system.
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print(f"Waiting for another build to release {path} ...", flush=True)
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _dot_sage():
    return os.environ.get('DOT_SAGE', os.path.join(os.environ.get('HOME'), '.sage'))


<<<<<<< HEAD
def _same_file(a, b):
    r"""
    Return whether A and B name the same file.  False if either does not exist.
    """
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


# The parts of the Sage source tree that passagemath-conf needs in order to
# configure and build a SAGE_ROOT, but that passagemath-bootstrap ships (and
# that this sdist therefore does not, see MANIFEST.in): the package database,
# the upstream URL database, and the sage_bootstrap package.
#
# (source in the site-packages of passagemath-bootstrap, destination in SAGE_ROOT)
BOOTSTRAP_TREES = (
    ('sage_root/.upstream.d', '.upstream.d'),
    ('sage_root/build/pkgs', 'build/pkgs'),
    ('sage_bootstrap', 'build/sage_bootstrap'),
)

# The commands that passagemath-bootstrap installs and that the build
# toolchain invokes by name (or, in build/bin/sage-site, by its path).
BOOTSTRAP_COMMANDS = (
    'sage-download-file',
    'sage-get-system-packages',
    'sage-guess-package-system',
    'sage-package',
    'sage-print-system-package-command',
    'sage-spkg-info',
    'sage-uncompress-spkg',
)


def _bootstrap_site_packages():
    r"""
    Return the site-packages directory in which passagemath-bootstrap is installed.
    """
    try:
        import sage_bootstrap
    except ImportError:
        raise SetupError("passagemath-bootstrap is not installed, but the build of "
                         "passagemath-conf needs the files that it provides. "
                         "Install it with 'pip install passagemath-bootstrap'.")
    return os.path.dirname(os.path.dirname(os.path.abspath(sage_bootstrap.__file__)))


def _bootstrap_commands(commands):
    r"""
    Return a dict that maps the name of each of the given commands of
    passagemath-bootstrap to the path of its installed copy.
    """
    directories = [os.path.dirname(sys.executable)]
    scripts = sysconfig.get_path('scripts')
    if scripts:
        directories.append(scripts)
    result = {}
    for command in commands:
        for directory in directories:
            path = os.path.join(directory, command)
            if os.path.exists(path):
                break
        else:
            path = shutil.which(command)
            if path is None:
                raise SetupError(f"the command {command} of passagemath-bootstrap is not installed")
        result[command] = path
    return result
||||||| 517b73f532c
=======
# A copy of the source tree of Sage has about ten thousand files.  This is not a
# tight limit but a backstop against a repetition of the runaway described in
# _copy_sage_root, which used to fill the filesystem.
SAGE_ROOT_COPY_LIMIT = 100000


def _copy_sage_root(src, dst):
    """
    Copy the source tree of the Sage distribution from SRC to DST.

    DST must not exist yet.  Symbolic links are dereferenced, as they have to
    be: in a checkout of the repository the links in ``sage_root`` point to
    SRC's parent.

    A link that leads back to a directory that is being copied must not be
    followed, or the tree copies itself indefinitely.  The tree contains such
    cycles through two links, ``sage_root/build`` to the ``build`` directory of
    the repository and ``build/pkgs/*/src`` back to the distribution packages,
    and the copy of the distribution packages contains ``sage_root`` again.  A
    build that followed them without looking grew to 168 GB before it ran out
    of disk space.

    A link that points to nothing cannot be followed either.  In a checkout
    that has not been built, ``sage_root/wheels`` is such a link; it is not part
    of an sdist (``MANIFEST.in``: ``prune sage_root/wheels``), and the copy is
    usable without it.
    """
    copied = 0
    src = os.path.abspath(src)

    def ancestors(path):
        """
        Return the real paths of PATH and of the directories below SRC that it
        was entered from.
        """
        reals = {os.path.realpath(src)}
        rel = os.path.relpath(path, src)
        current = src
        if rel != os.curdir:
            for part in rel.split(os.sep):
                current = os.path.join(current, part)
                reals.add(os.path.realpath(current))
        return reals

    def ignore(path, names):
        def is_cycle(name):
            full = os.path.join(path, name)
            if not os.path.isdir(full):
                return False
            return os.path.realpath(full) in ancestors(path)

        def is_dangling(name):
            full = os.path.join(path, name)
            return os.path.islink(full) and not os.path.exists(full)

        # exclude all embedded src trees
        if fnmatch.fnmatch(path, '*/build/pkgs/*'):
            return ['src'] + [name for name in names if is_cycle(name) or is_dangling(name)]
        ### ignore more stuff --- .tox etc.
        return [name for name in names
                if name in ('.tox', '.git', '__pycache__',
                            'sage-env-config',
                            'prefix', 'local', 'venv', 'upstream', 'wheels',
                            'config.status', 'config.log', 'logs')
                or is_cycle(name) or is_dangling(name)]

    def copy_function(src_file, dst_file):
        nonlocal copied
        copied += 1
        if copied > SAGE_ROOT_COPY_LIMIT:
            raise SetupError(f"copying {src} would copy more than {SAGE_ROOT_COPY_LIMIT} files; "
                             "refusing to continue")
        return shutil.copy2(src_file, dst_file)

    shutil.copytree(src, dst, ignore=ignore, copy_function=copy_function)
>>>>>>> passagemath-10.8.17.rc0


class build_py(setuptools_build_py):

    def run(self):

        HERE = os.path.dirname(__file__)

        SAGE_CONF_FILE = os.environ.get('SAGE_CONF_FILE', None)
        SAGE_CONF_ENV_FILE = os.environ.get('SAGE_CONF_ENV_FILE', None)

        if SAGE_CONF_FILE or SAGE_CONF_ENV_FILE:
            try:
                shutil.copyfile(SAGE_CONF_FILE or '/dev/null',
                                os.path.join(HERE, '_sage_conf', '_conf.py'))
            except OSError:
                raise SetupError(f"environment variable SAGE_CONF_FILE is set to {SAGE_CONF_FILE}, "
                                 f"but the file cannot be copied")
            if SAGE_CONF_ENV_FILE and SAGE_CONF_ENV_FILE != '/dev/null':
                try:
                    shutil.copyfile(SAGE_CONF_ENV_FILE or '/dev/null',
                                    os.path.join(HERE, 'bin', 'sage-env-config'))
                except OSError:
                    raise SetupError(f"environment variable SAGE_CONF_ENV_FILE is set to {SAGE_CONF_ENV_FILE}, "
                                     f"but the file cannot be copied")
            else:
                # Remove possible leftover file
                try:
                    os.remove(os.path.join(HERE, 'bin', 'sage-env-config'))
                except OSError:
                    pass
            SAGE_ROOT = None
        else:
            SAGE_ROOT = self._writable_sage_root()

        if SAGE_ROOT:
            # The same SAGE_ROOT serves editable and non-editable installs: an
            # isolated build environment always builds this distribution
            # non-editable, and a package that builds there has to see the same
            # libraries as one that builds in the environment of the developer.
            #
            # Every package that installs at the same time -- sage-conf is a
            # build prerequisite of many of them -- builds in the same
            # writable SAGE_ROOT, and creating it, configuring it and building
            # the base toolchain in it cannot run twice at the same time.
            with _exclusive_lock(SAGE_ROOT + '.lock'):
                self._create_writable_sage_root(SAGE_ROOT)
                self._build_sage_root(SAGE_ROOT)

        setuptools_build_py.run(self)

    def _build_sage_root(self, SAGE_ROOT):
        """
        Configure SAGE_ROOT if it is not configured yet, copy over the files
        that the configure script generated, and run "make base-toolchain".
        """
        HERE = os.path.dirname(__file__)
        self._add_bootstrap_files(SAGE_ROOT)
        # For convenience, set up the homebrew env automatically. This is a no-op if homebrew is not present.
        if os.environ.get('CONDA_PREFIX', ''):
            SETENV = ':'
        else:
            SETENV = '. ./.homebrew-build-env 2> /dev/null'

        SAGE_LOCAL = os.path.join(SAGE_ROOT, 'local')

        if os.path.exists(os.path.join(SAGE_ROOT, 'config.status')):
            print(f'Reusing configured SAGE_ROOT={SAGE_ROOT}')
        else:
            SAGE_CONF_CONFIGURE_ARGS = os.environ.get('SAGE_CONF_CONFIGURE_ARGS', '')
            if os.environ.get('UV', None):
                # https://github.com/passagemath/passagemath/issues/2373#issuecomment-5704501714:
                #   During a uv build, the sys.executable is not necessarily a Python
                #   that has access to the full isolated build environment.
                #   setuptools may be missing, although declared as a build prerequisite.
                # https://docs.astral.sh/uv/reference/environment/#uv
                SAGE_CONF_CONFIGURE_ARGS = "--disable-python-distutils-check " + SAGE_CONF_CONFIGURE_ARGS
            cmd = f"cd {SAGE_ROOT} && ({SETENV}; ./configure --prefix={SAGE_LOCAL} --with-python={sys.executable} --enable-build-as-root --enable-download-from-upstream-url --with-system-python3=force --with-sage-venv=none --disable-notebook --disable-sagelib --disable-sage_conf --disable-doc {SAGE_CONF_CONFIGURE_ARGS})"
            print(f"Running {cmd}")
            sys.stdout.flush()
            if os.system(cmd) != 0:
                print("configure failed; this may be caused by missing build prerequisites.")
                sys.stdout.flush()
                PREREQ_SPKG = "_prereq bzip2 xz libffi"  # includes python3 SPKG_DEPCHECK packages
                os.system(f'cd {SAGE_ROOT} && export SYSTEM=$(build/bin/sage-guess-package-system 2>/dev/null) && export PACKAGES="$(build/bin/sage-get-system-packages $SYSTEM {PREREQ_SPKG})" && [ -n "$PACKAGES" ] && echo "You can install the required build prerequisites using the following shell command" && echo "" && build/bin/sage-print-system-package-command $SYSTEM --verbose --sudo install $PACKAGES && echo ""')
                raise SetupError("configure failed")

        # Copy over files generated by the configure script
        # (see configure.ac AC_CONFIG_FILES)
<<<<<<< HEAD
        #
        # In an editable install from a source checkout they are the same files,
        # because _sage_conf and sage_root/pkgs/sage-conf are links into the same
        # directory; in an editable install from an unpacked sdist they are not.
        conf_py = os.path.join(SAGE_ROOT, 'pkgs', 'sage-conf', '_sage_conf', '_conf.py')
        if not _same_file(conf_py, os.path.join(HERE, '_sage_conf', '_conf.py')):
            shutil.copyfile(conf_py, os.path.join(HERE, '_sage_conf', '_conf.py'))
||||||| 517b73f532c
        if self.editable_mode:
            pass  # same file
        else:
            shutil.copyfile(os.path.join(SAGE_ROOT, 'pkgs', 'sage-conf', '_sage_conf', '_conf.py'),
                            os.path.join(HERE, '_sage_conf', '_conf.py'))
=======
        shutil.copyfile(os.path.join(SAGE_ROOT, 'pkgs', 'sage-conf', '_sage_conf', '_conf.py'),
                        os.path.join(HERE, '_sage_conf', '_conf.py'))
>>>>>>> passagemath-10.8.17.rc0
        shutil.copyfile(os.path.join(SAGE_ROOT, 'src', 'bin', 'sage-env-config'),
                        os.path.join(HERE, 'bin', 'sage-env-config'))

        # Here we run "make base-toolchain"
        # Alternatives:
        # - "make build" -- which builds everything except for sagelib because we
        #   used configure --disable-sagelib
        # - "make build-local" only builds the non-Python packages of the Sage distribution.
        #   It still makes an (empty) venv in SAGE_VENV, which is unused by default;
        #   but then a user could use "make build-venv" to build compatible wheels for all Python packages.
        # - TODO: A target to only build wheels of tricky packages
        #   (that use native libraries shared with other packages).
        SETMAKE = 'if [ -z "$MAKE" ]; then export MAKE="make -j$(PATH=build/bin:$PATH build/bin/sage-build-num-threads | cut -d" " -f 2)"; fi'
        TARGETS = 'base'
        # Setting PYTHONPATH so that the isolated build environment is pulled in
        cmd = f'cd {SAGE_ROOT} && ({SETENV}; {SETMAKE} && export PYTHONPATH={shlex.quote(os.pathsep.join(sys.path))} && make V=0 ${{SAGE_CONF_TARGETS-{TARGETS}}})'
        print(f"Running {cmd}", flush=True)
        if os.system(cmd) != 0:
            raise SetupError(f"make ${{SAGE_CONF_TARGETS-{TARGETS}}} failed")


    def _writable_sage_root(self):
        HERE = os.path.dirname(__file__)
        DOT_SAGE = _dot_sage()
        with open(os.path.join(HERE, 'VERSION.txt')) as f:
            sage_version = f.read().strip()
        # After #30534, SAGE_LOCAL no longer contains any Python.  So we key the SAGE_ROOT only to Sage version
        # and architecture.
        system = platform.system()
        machine = platform.machine()
        arch_tag = f'{system}-{machine}'
        # TODO: Should be user-configurable with config settings
        return os.path.join(DOT_SAGE, f'sage-{sage_version}-{arch_tag}')

    def _create_writable_sage_root(self, SAGE_ROOT):
        UPSTREAM = os.path.join(_dot_sage(), 'upstream')

        if not os.path.exists(os.path.join(SAGE_ROOT, 'config.status')):
            # config.status and other configure output has to be writable.
            # So (until the Sage distribution supports VPATH builds - #21469), we have to make a copy of sage_root.
            try:
                _copy_sage_root('sage_root', SAGE_ROOT)  # will fail if already exists
                cmd = f'cd {SAGE_ROOT} && mkdir -p {UPSTREAM} && ln -sf {UPSTREAM} .'
                os.system(cmd)
            except Exception as e:
                raise SetupError(f"the directory SAGE_ROOT={SAGE_ROOT} already exists but it is not configured ({e}). "
                                 "Please remove it and try again.")

    def _add_bootstrap_files(self, SAGE_ROOT):
        """
        Copy the parts of the Sage source tree that passagemath-bootstrap ships
        into SAGE_ROOT.

        The sdist does not ship them (see MANIFEST.in) because
        passagemath-bootstrap provides them.  They can not be linked because the
        build environment that they are taken from does not outlive the build,
        whereas the writable SAGE_ROOT is reused by later builds; when it was
        created by an earlier build, there is nothing to do.
        """
        trees = []
        for source, destination in BOOTSTRAP_TREES:
            destination = os.path.join(SAGE_ROOT, *destination.split('/'))
            if not os.path.exists(destination):
                trees.append((source, destination))
        commands = [command for command in BOOTSTRAP_COMMANDS
                    if not os.path.exists(os.path.join(SAGE_ROOT, 'build', 'bin', command))]
        if not trees and not commands:
            return
        site_packages = _bootstrap_site_packages()
        for source, destination in trees:
            source = os.path.join(site_packages, *source.split('/'))
            if not os.path.exists(source):
                raise SetupError(f"the installed passagemath-bootstrap does not provide {source}. "
                                 "The version of passagemath-bootstrap that passagemath-conf requires "
                                 "may be different from the installed one.")
            shutil.copytree(source, destination, ignore=shutil.ignore_patterns('__pycache__'))
        for command, path in _bootstrap_commands(commands).items():
            destination = os.path.join(SAGE_ROOT, 'build', 'bin', command)
            shutil.copyfile(path, destination)
            os.chmod(destination, 0o755)


class build_scripts(distutils_build_scripts):

    def run(self):
        HERE = os.path.dirname(__file__)

        sage_env_config = os.path.join(HERE, 'bin', 'sage-env-config')
        if os.path.exists(sage_env_config):
            self.distribution.scripts.append(sage_env_config)
        else:
            self.distribution.scripts[:] = [script for script in self.distribution.scripts
                                            if not script.endswith('sage-env-config')]
        if not self.distribution.entry_points:
            self.entry_points = self.distribution.entry_points = dict()
        distutils_build_scripts.run(self)


class editable_wheel(setuptools_editable_wheel):
    r"""
    Customized so that exceptions raised by our build_py
    do not lead to the "Customization incompatible with editable install" message
    """
    _safely_run = setuptools_editable_wheel.run_command


class sdist(setuptools_sdist):
    r"""
    Customized so that the sdist cannot contain a path that reaches back into
    ``sage_root`` through the symbolic links of a checkout (see
    _copy_sage_root).  ``MANIFEST.in`` prunes the source trees of the
    distribution packages, but a path that enters ``sage_root`` a second time is
    wrong whatever the manifest says.
    """
    def add_defaults(self):
        setuptools_sdist.add_defaults(self)
        self.filelist.files[:] = [filename for filename in self.filelist.files
                                  if filename.split('/').count('sage_root') <= 1]


setup(
    cmdclass=dict(build_py=build_py,
                  build_scripts=build_scripts,
                  editable_wheel=editable_wheel,
                  sdist=sdist)
)
