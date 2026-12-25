include(`sage_spkg_versions_toml.m4')dnl' -*- conf-toml -*-
[build-system]
# Minimum requirements for the build system to execute.
requires = [
    SPKG_INSTALL_REQUIRES_setuptools
    SPKG_INSTALL_REQUIRES_sage_setup
    SPKG_INSTALL_REQUIRES_pkgconfig
    SPKG_INSTALL_REQUIRES_sage_conf
    SPKG_INSTALL_REQUIRES_sagemath_environment
    SPKG_INSTALL_REQUIRES_sagemath_modules
    SPKG_INSTALL_REQUIRES_sagemath_flint
    SPKG_INSTALL_REQUIRES_scipy
    SPKG_INSTALL_REQUIRES_cython
    SPKG_INSTALL_REQUIRES_gmpy2
    SPKG_INSTALL_REQUIRES_cysignals
    SPKG_INSTALL_REQUIRES_memory_allocator
]
build-backend = "setuptools.build_meta"

[project]
name = "passagemath-schemes"
description = "passagemath: Schemes, varieties, elliptic curves, algebraic Riemann surfaces, modular forms, arithmetic dynamics"
dependencies = [
    SPKG_INSTALL_REQUIRES_gmpy2
    SPKG_INSTALL_REQUIRES_cysignals
    SPKG_INSTALL_REQUIRES_fpylll
    SPKG_INSTALL_REQUIRES_memory_allocator
    SPKG_INSTALL_REQUIRES_scipy
    SPKG_INSTALL_REQUIRES_sagemath_modules
    SPKG_INSTALL_REQUIRES_sagemath_flint
    SPKG_INSTALL_REQUIRES_sagemath_polyhedra
    SPKG_INSTALL_REQUIRES_sagemath_singular
    SPKG_INSTALL_REQUIRES_sage_conf
]
dynamic = ["version"]
include(`pyproject_toml_metadata.m4')dnl'

[project.readme]
file = "README.rst"
content-type = "text/x-rst"

[project.optional-dependencies]
test    = [SPKG_INSTALL_REQUIRES_sagemath_repl]

# extras by packages (same as sagemath-modules)
flint   = []  # No extra needed
fpylll  = []  # No extra needed
gsl     = []  # No extra needed
linbox  = [SPKG_INSTALL_REQUIRES_sagemath_linbox]
m4ri    = ["passagemath-modules[m4ri]"]
m4rie   = ["passagemath-modules[m4rie]"]
meataxe = [SPKG_INSTALL_REQUIRES_sagemath_meataxe]
mpfi    = ["passagemath-modules[flint]"]
mpfr    = []  # No extra needed
mpmath  = []  # No extra needed
ntl     = [SPKG_INSTALL_REQUIRES_sagemath_ntl]
numpy   = [SPKG_INSTALL_REQUIRES_numpy]
pari    = [SPKG_INSTALL_REQUIRES_sagemath_pari]
primecountpy = [SPKG_INSTALL_REQUIRES_sagemath_primesieve_primecount]

# extras by packages (specific to sagemath-schemes)

brial   = [SPKG_INSTALL_REQUIRES_sagemath_brial]
eclib   = [SPKG_INSTALL_REQUIRES_sagemath_eclib]
grobx   = [SPKG_INSTALL_REQUIRES_grobx_sage
           SPKG_INSTALL_REQUIRES_sagemath_brial]
lcalc   = [SPKG_INSTALL_REQUIRES_sagemath_lcalc]
msolve  = [SPKG_INSTALL_REQUIRES_sagemath_msolve]
palp    = [SPKG_INSTALL_REQUIRES_sagemath_palp]
qepcad  = [SPKG_INSTALL_REQUIRES_sagemath_qepcad]
singular = []  # no extra needed
sympow  = [SPKG_INSTALL_REQUIRES_sagemath_sympow]

# extras by rings; same as in sagemath-modules
RDF     = ["passagemath-schemes[numpy]"]
CDF     = ["passagemath-schemes[numpy]"]
RR      = []  # no extra needed
CC      = []  # no extra needed
RIF     = []
CIF     = []
RBF     = ["passagemath-schemes[flint]"]
CBF     = ["passagemath-schemes[flint]"]
GF      = ["passagemath-schemes[pari]"]
GF2     = ["passagemath-schemes[m4ri]"]
GF2e    = ["passagemath-schemes[m4rie]"]
GF2n    = ["passagemath-schemes[m4rie]"]
GFpn    = ["passagemath-schemes[meataxe]"]
QQbar   = ["passagemath-schemes[NumberField]"]
AA      = ["passagemath-schemes[NumberField]"]
UCF     = ["passagemath-schemes[NumberField]"]
Zp      = []  # FIXME
Qp      = ["passagemath-schemes[Zp]"]
Zq      = ["passagemath-schemes[Zp]"]
Qq      = ["passagemath-schemes[Zp]"]
FiniteField     = ["passagemath-schemes[GF]"]
NumberField     = []  # FIXME
QuadraticField  = ["passagemath-schemes[NumberField]"]
CyclotomicField = ["passagemath-schemes[NumberField]"]

# extras by features
toric           = [SPKG_INSTALL_REQUIRES_sagemath_palp
                   SPKG_INSTALL_REQUIRES_sagemath_polyhedra
                   SPKG_INSTALL_REQUIRES_sagemath_graphs]
padics          = ["passagemath-schemes[Zp]"]

# databases
database-kohel = [SPKG_INSTALL_REQUIRES_sagemath_database_kohel]

# the whole package
standard        = ["passagemath-schemes[toric,padics,NumberField,FiniteField,flint,lcalc,linbox,mpfi,ntl,numpy,pari,singular,eclib,sympow]"]

[tool.cibuildwheel.linux]
repair-wheel-command = [
    'python3 -m pip install passagemath-conf auditwheel',
    'python3 {package}/repair_wheel.py {wheel}',
    'auditwheel repair -w {dest_dir} {wheel}',
]
[tool.cibuildwheel.macos]
repair-wheel-command = [
    'python3 -m pip install passagemath-conf auditwheel',
    'python3 {package}/repair_wheel.py {wheel}',
    'delocate-wheel --require-archs {delocate_archs} -w {dest_dir} -v {wheel}',
]

[tool.setuptools]
include-package-data = false

[tool.setuptools.dynamic]
version = {file = ["VERSION.txt"]}


[external]
# External dependencies in the format proposed by https://peps.python.org/pep-0725
build-requires = [
  "virtual:compiler/c",
  "virtual:compiler/cpp",
  "pkg:generic/pkg-config",
]

host-requires = [
  "pkg:generic/gmp",
  "pkg:generic/mpc",
  "pkg:generic/mpfr",
]

dependencies = [
]
