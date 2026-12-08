#!/usr/bin/env python

# PEP 517 builds do not have . in sys.path
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from setuptools import Extension

from sage_setup import sage_setup


def ext_modules():
    """
    Return the extension modules of this distribution

    This is a callable, not a list, because the flags come from
    ``polymake-config``, which does not exist yet when ``setup.py`` is read:
    :func:`sage_setup` installs the SPKG ``polymake`` only afterwards
    (passagemath issue #2848).
    """
    from sage.env import cython_aliases

    aliases = cython_aliases(required_modules=('polymake',), optional_modules=())
    return [Extension("JuPyMake", ["JuPyMake.cpp"],
                      extra_compile_args=aliases['POLYMAKE_CFLAGS'],
                      include_dirs=aliases['POLYMAKE_INCDIR'],
                      libraries=aliases['POLYMAKE_LIBRARIES'],
                      library_dirs=aliases['POLYMAKE_LIBDIR'],
                      extra_link_args=aliases['POLYMAKE_LIBEXTRA'])]


sage_setup(['sagemath-polymake'],
           recurse_packages=('sage', 'passagemath_polymake'),
           spkgs=['polymake'],
           ext_modules=ext_modules)
