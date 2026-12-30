#!/usr/bin/env python

# PEP 517 builds do not have . in sys.path
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sage_setup import sage_setup

sage_setup(['sagemath-macaulay2'],
           recurse_packages=('sage', 'passagemath_macaulay2'),
           required_modules=('flint', 'macaulay2'),
           spkgs=['macaulay2'],
           package_data={},
           py_limited_api=True)
