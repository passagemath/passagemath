include(`sage_spkg_versions_toml.m4')dnl' -*- conf-toml -*-
[build-system]
# Minimum requirements for the build system to execute.
requires = [
    SPKG_INSTALL_REQUIRES_setuptools
    SPKG_INSTALL_REQUIRES_wheel
]
build-backend = "setuptools.build_meta"

[project]
name = "passagemath-environment"
description = "passagemath: System and software environment"
# packaging is needed in sage.features.fricas
dependencies = [
    SPKG_INSTALL_REQUIRES_packaging
    SPKG_INSTALL_REQUIRES_platformdirs
]
dynamic = ["version"]
include(`pyproject_toml_metadata_supports_windows.m4')dnl'

[project.optional-dependencies]
conf      = [SPKG_INSTALL_REQUIRES_sage_conf]           # sage.env can optionally use passagemath-conf
cython    = [SPKG_INSTALL_REQUIRES_cython]              # For "sage --cython"
docbuild  = [SPKG_INSTALL_REQUIRES_sage_docbuild]       # For "sage --docbuild"
package   = [SPKG_INSTALL_REQUIRES_sage_bootstrap]      # For "sage --package", package installation advice
pytest    = [SPKG_INSTALL_REQUIRES_pytest]              # For "sage --pytest"
rst2ipynb = [SPKG_INSTALL_REQUIRES_rst2ipynb]           # For "sage --rst2ipynb"
sage      = [SPKG_INSTALL_REQUIRES_sagelib]             # For "sage", "sage -t", ...
sws2rst   = [SPKG_INSTALL_REQUIRES_sage_sws2rst]        # For "sage --sws2rst"
tox       = [SPKG_INSTALL_REQUIRES_tox]                 # For "sage --tox"

[project.readme]
file = "README.rst"
content-type = "text/x-rst"

[tool.setuptools]
py-modules = [
    "sage.all__sagemath_environment",
    "sage.env",
    "sage.version",
    "sage.misc.all__sagemath_environment",
    "sage.misc.package",
    "sage.misc.package_dir",
    "sage.misc.temporary_file",
    "sage.misc.viewer",
]
packages = [
    "sage.cli",
    "sage.features",
]
# The directories of the library are implicit namespace packages (PEP 420): they
# have no __init__.py, and setuptools only imports such a package if it is
# declared in "packages" or if an editable install puts the directory that
# contains it on sys.path.  Declaring a package directory makes setuptools use
# the latter for the editable install, as the traditional build does; without
# it, "import sage" fails in editable installs and in build environments.  The
# other distribution packages of the library declare the namespace packages in
# "packages" (see sage_setup.find.namespace_packages).
package-dir = {"" = "."}
script-files = [
    # The sage script
    "bin/sage",
    # Auxiliary scripts for setting up the environment
    "bin/sage-env",
    "bin/sage-num-threads.py",
    "bin/sage-venv-config",
    "bin/sage-version.sh",
    # Auxiliary script for invoking Python in the Sage environment
    "bin/sage-python",
    # Not included:
    # - bin/sage-env-config                  -- installed by sage_conf
    # - bin/sage-env-config.in               -- not to be installed
    # - bin/sage-run, bin/sage-runtests, ... -- installed by sagemath-repl
    # - bin/sage-ipython  -- uses sage.repl, so installed by sagemath-repl
]
include-package-data = false

[tool.setuptools.dynamic]
version = {file = ["VERSION.txt"]}
