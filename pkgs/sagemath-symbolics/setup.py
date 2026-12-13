#!/usr/bin/env python

# PEP 517 builds do not have . in sys.path
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sage_setup import sage_setup

sage_setup(['sagemath-symbolics'],
           recurse_packages=('sage', 'passagemath_symbolics'),
           required_modules=('flint', 'gsl', 'factory'),
           spkgs=['flint', 'gsl', 'singular'],
           package_data={
               # sage/ext_data/magma is the only package data of this
               # distribution under sage/ext_data: the loose files there are
               # tagged for sagemath-gap, sagemath-graphs, sagemath-repl and
               # sagemath-singular, or are untagged (nodoctest, which belongs
               # to the distribution built from the untagged modules).  A
               # pattern "ext_data/*" would copy all of them into this wheel.
               "sage": [
                   "ext_data/magma/*",
                   "ext_data/magma/latex/*",
                   "ext_data/magma/sage/*",
               ],
            })
