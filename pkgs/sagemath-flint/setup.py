#!/usr/bin/env python

# PEP 517 builds do not have . in sys.path
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sage_setup import sage_setup

sage_setup(['sagemath-flint'],
           recurse_packages=('sage', 'passagemath_flint'),
           required_modules=('flint', 'gsl',),
           spkgs=['flint', 'mpfi', 'gsl'],
           package_data={})
