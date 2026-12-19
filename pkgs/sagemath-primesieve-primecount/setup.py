#!/usr/bin/env python

# PEP 517 builds do not have . in sys.path
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sage_setup import sage_setup

sage_setup(['sagemath-primesieve-primecount'],
           recurse_packages=('sage', 'passagemath_primesieve_primecount', 'primecountpy'),
           required_modules=('primecount', 'primesieve'),
           spkgs=['primecount', 'primesieve'],
           package_data={'primecountpy': ['*.pxd']},
           py_limited_api=True)
