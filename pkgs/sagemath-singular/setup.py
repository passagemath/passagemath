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

    This is a callable, not a list, because the flags come from the
    pkg-config metadata of ``Singular``, which the SPKG ``singular`` provides
    only when :func:`sage_setup` runs -- the same problem as passagemath
    issue #2848.
    """
    from sage.env import cython_aliases

    aliases = cython_aliases(required_modules=('Singular',), optional_modules=())
    return [Extension("PySingular", ["PySingular.cpp"],
                      extra_compile_args=aliases['SINGULAR_CFLAGS'],
                      include_dirs=aliases['SINGULAR_INCDIR'],
                      libraries=aliases['SINGULAR_LIBRARIES'],
                      library_dirs=aliases['SINGULAR_LIBDIR'],
                      extra_link_args=aliases['SINGULAR_LIBEXTRA'])]


sage_setup(['sagemath-singular'],
           recurse_packages=('sage', 'passagemath_singular'),
           required_modules=('flint', 'Singular', 'factory', 'givaro', 'gsl'),
           spkgs=['singular'],
           package_data={"sage": [
               "ext_data/singular/**",
           ]},
           ext_modules=ext_modules)
