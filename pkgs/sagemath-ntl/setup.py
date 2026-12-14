#!/usr/bin/env python

# PEP 517 builds do not have . in sys.path
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sage_setup import sage_setup

sage_setup(['sagemath-ntl'],
           recurse_packages=('sage', 'passagemath_ntl'),
           required_modules=('m4ri',),
           spkgs=['ntl', 'mpfi', 'm4ri'],
           package_data={'sage.libs.ntl': ['*.h', '*.pxi']})
