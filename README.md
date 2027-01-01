passagemath: General purpose mathematical software system in Python, a pip-installable modularized fork of SageMath
===================================================================================================================

[passagemath](https://github.com/passagemath/passagemath) is open source mathematical
software in Python, released under the GNU General Public Licence GPLv2+.

It is a fork of [SageMath](https://www.sagemath.org/), which has been developed 2005-2026
under the motto "Creating a Viable Open Source Alternative to Magma, Maple, Mathematica,
and MATLAB".

The passagemath fork uses the motto "Creating a Free Passage Between the Scientific Python Ecosystem
and Mathematical Software Communities." It was created in October 2024 with the following goals:

* providing instant, modularized installation with pip from binary wheels,
  - [this major project was started in May 2020 in the Sage codebase](https://github.com/sagemath/sage/issues/29705) and completed in passagemath 10.5.29 (May 2025),
* establishing first-class membership in the scientific Python ecosystem,
* giving [clear attribution of upstream projects](https://groups.google.com/g/sage-devel/c/6HO1HEtL1Fs/m/G002rPGpAAAJ),
* providing independently usable Python interfaces to upstream libraries,
* offering [platform portability and integration testing services](https://github.com/passagemath/passagemath/issues/704) to upstream projects,
* [inviting collaborations](https://github.com/passagemath/passagemath/issues/700) with upstream projects,
* [building a professional, respectful, inclusive community](https://groups.google.com/g/sage-devel/c/xBzaINHWwUQ),
* [empowering Sage users to participate in the scientific Python ecosystem](https://github.com/passagemath/passagemath/issues/248) by publishing packages,
* developing a port to WebAssembly ([Pyodide](https://pyodide.org/en/stable/), [emscripten-forge](https://emscripten-forge.org/)) for serverless deployment with Javascript,
  - passagemath 10.8.1 (February 2026) published the first Wasm32 packages in the prefix.dev [emscripten-forge channels](https://prefix.dev/channels/@emscripten-forge/4x),
  - passagemath 10.8.13 (November 2026) published the first Wasm64 packages in the prefix.dev [emscripten-forge/6x channel](https://prefix.dev/channels/@emscripten-forge/6x),
* developing a [native Windows port](https://github.com/passagemath/passagemath/issues/1044),
  - passagemath 10.6.1 (July 2025) published the first pip-installable wheel packages for native Windows on x86_64,
  - passagemath packages became available in the [MSYS2 software distribution](https://packages.msys2.org/search?t=pkg&q=passagemath) in November 2025.

Moreover, the passagemath project:

* provides a stable, frequently updated version of the Sage distribution,
* periodically merges the compatible changes from the SageMath project
  - passagemath 10.8.1 merged SageMath 10.9.beta3 (January 2026)
* integrates additional mathematical software,
  - notably Macaulay2, a full set of GAP packages, and the Combinatorial Matrix Recognition library,
* curates a library of Sage user packages.

[Full documentation](https://passagemath.org/docs/latest/html/en/index.html) is available online.


passagemath community
---------------------

Join the [Scientific Python Discord server](https://discord.com/invite/vur45CbwMz) and visit the
[#passagemath](https://discord.com/channels/786703927705862175/1446246458910310541) channel.

Join the BlueSky platform and follow [@passagemath.org](https://bsky.app/profile/passagemath.org) to receive announcements.
On Mastodon / in the Fediverse, follow [@passagemath.org@bsky.brid.gy](https://mathstodon.xyz/@passagemath.org@bsky.brid.gy).

Join [passagemath.discourse.group](https://passagemath.discourse.group/) for help and discussions.

As of 2026-12-30, the [passagemath GitHub organization](https://github.com/passagemath) had 200 members.

[People all around the globe](https://www.sagemath.org/development-map.html) have contributed to the
development of SageMath since 2005, and hence of passagemath.

See [CONTRIBUTING.md](https://github.com/passagemath/passagemath/blob/main/CONTRIBUTING.md) for how you can contribute: to passagemath itself or the surrounding [mathematical software landscape](https://github.com/passagemath#passagemath-in-the-mathematical-software-landscape).


Running passagemath in the cloud (Google Colab)
-----------------------------------------------

Just create a [Google Colab](https://colab.google/) notebook and type:

    %pip install passagemath-standard

Then import the top level:

    from sage.all import *

Note that the Colab notebook uses a Python kernel, so no Sage-specific preparsing is in effect.
When following [code examples in the documentation](https://passagemath.org/docs/latest/html/en/a_tour_of_sage/index.html),
be sure to switch to the "Python" tab.


Running passagemath in the cloud (molab.marimo.io)
--------------------------------------------------

Just create a [Marimo notebook on molab](https://molab.marimo.io/).

Use the "Manage Packages" icon on the left to install "passagemath-standard".

Marimo may prompt you a few times that the notebook may need to be restarted; just confirm it.

### Marimo specifics
This information applies to local installs of marimo (using `pip install marimo` or `sage -i marimo`) as well as the cloud.

In the marimo notebook, no Sage-specific preparsing is in effect.
When following [code examples in the documentation](https://passagemath.org/docs/latest/html/en/a_tour_of_sage/index.html),
be sure to switch to the "Python" tab.

By design of the reactive notebook, `from sage.all import *` will not work.
Import the global bindings that you need manually, for example:

    from sage.all import ZZ
    V = ZZ**8; V

The marimo rich output backend will initialize automatically after any `sage.all` imports in an interactive session.
This enables LaTex and 2D/3D plot graphics.

There is a test notebook available in the [passagemath-marimo-notebooks repository](https://github.com/passagemath/passagemath-marimo-notebooks/blob/main/notebook_test_marimo.py)
that displays the compatible rich output functionality.

Local installation of passagemath: Supported platforms
------------------------------------------------------

passagemath attempts to support and provides binary wheels suitable for
all major Linux distributions and recent versions of macOS.
Binary wheels for native Windows (x86_64) are gradually being made available
since the passagemath-10.6.x series.
A part of the functionality is also available on Windows using MSYS2.
Use of the full functionality on Windows currently requires the use of Windows
Subsystem for Linux (WSL) or virtualization.

| Version                                                                      | CPython   | Toolchains         | Operating Systems           | Architectures  | Notes                      |
|------------------------------------------------------------------------------|-----------|--------------------|-----------------------------|----------------|----------------------------|
| [10.4.x](https://github.com/passagemath/passagemath/tree/passagemath-10.4.x) | 3.9–3.12  | GCC 8.4–14, clang  | Linux, macOS, Windows (WSL) | x86_64, ARM    | EOL 2024-12                |
| [10.5.x](https://github.com/passagemath/passagemath/tree/passagemath-10.5.x) | 3.9–3.13  | GCC 9–14, clang    | Linux, macOS, Windows (WSL) | x86_64, ARM    | EOL 2025-10                |
| [10.6.x](https://github.com/passagemath/passagemath/tree/passagemath-10.6.x) | 3.10–3.14 | GCC 9–15, clang    | Linux, macOS, Windows (WSL) | x86_64, ARM    | EOL 2026-10                |
|                                                                              |           | mingw32 + MSVC     | Windows                     | x86_64, ARM    | *partial functionality*    |
|                                                                              |           | mingw32            | Windows (MSYS2)             | x86_64, ARM    | *partial functionality*    |
| [10.8.x](https://github.com/passagemath/passagemath/tree/passagemath-10.8.x) | 3.11–3.14 | GCC 9–16, clang    | Linux, macOS, Windows (WSL) | x86_64, ARM    | stable                     |
|                                                                              |           | mingw32 + MSVC     | Windows                     | x86_64, ARM    | *partial functionality*    |
|                                                                              |           | mingw32            | Windows (MSYS2)             | x86_64, ARM    | *partial functionality*    |
|                                                                              |           | Emscripten         | any                         | Wasm32, Wasm64 | *partial functionality*    |
| 11.x <br>([main](https://github.com/passagemath/passagemath))                | 3.12–3.15 | GCC 10.3–16, clang | Linux, macOS, Windows (WSL) | x86_64, ARM    | development                |
|                                                                              |           | mingw32 + MSVC     | Windows                     | x86_64, ARM    | *partial functionality*    |
|                                                                              |           | mingw32            | Windows (MSYS2)             | x86_64, ARM    | *partial functionality*    |
|                                                                              |           | Emscripten         | any                         | Wasm32, Wasm64 | *partial functionality*    |

Detailed information on supported platforms for a specific version of passagemath
can be found in the
[release notes](https://github.com/passagemath/passagemath/releases).


Full installation of passagemath from binary wheels on PyPI
-----------------------------------------------------------

Complete sets of binary wheels are provided on PyPI for the supported Python versions
for Linux and macOS, both for the x86_64 and ARM architectures. The Linux wheels
are also suitable for use within Windows Subsystem for Linux (WSL).

Unless you need to install passagemath into a specific existing environment, we recommend
to create and activate a fresh virtual environment over a supported Python
for example `~/passagemath-venv/`. (The dollar sign ($) indicates the shell prompt;
do not type it.)

```bash session
$ python3 --version
Python 3.12.7
$ python3 -m venv ~/passagemath-venv
$ source ~/passagemath-venv/bin/activate
```

(Activating the virtual environment only takes effect for the current terminal session;
repeat the last command whenever you open a new terminal session in which you wish to
use passagemath.)

Then install the meta-package [![PyPI: passagemath-standard](https://img.shields.io/pypi/v/passagemath-standard.svg?label=passagemath-standard)](https://pypi.python.org/pypi/passagemath-standard)

```bash session
(passagemath-venv) $ pip install -v passagemath-standard
(passagemath-venv) $ rehash
```

Start the Sage REPL:

```bash session
(passagemath-venv) $ sage
```

Alternatively,

* use a Python (`python3`) or IPython (`ipython`) REPL, or
* use the Python kernel or the provided Sage kernel in a Jupyter notebook (after `pip install notebook`, use `sage -n jupyter`), or
* use the Python kernel or the provided Sage kernel in JupyterLab (after `pip install jupyterlab`, use `sage -n jupyterlab`), or
* use a reactive marimo notebook (`pip install marimo`, followed by `sage -n marimo`). [See above for further information](#marimo-specifics)


Modularized distributions
-------------------------

As the installation using pip shows, passagemath provides the Sage library in a large number of distributions (pip-installable packages) that can also be installed separately.

Authors of packages that depend on the Sage library can declare dependencies on these distributions. The benefit for users of the package: There is no longer a need to first install Sage. Instead, the parts of the Sage library that are needed by the package are automatically installed. Thus, the package becomes a first-class member of the Python ecosystem.

- [sage-numerical-interactive-mip](https://github.com/passagemath/sage-numerical-interactive-mip) is an example of a pure Python package that [declares dependencies](https://github.com/passagemath/sage-numerical-interactive-mip/blob/master/pyproject.toml) on four distributions: passagemath-polyhedra, passagemath-plot, passagemath-repl, and passagemath-flint.
- [kerrgeodesic_gw](https://github.com/BlackHolePerturbationToolkit/kerrgeodesic_gw) is an example of a pure Python package that [declares optional dependencies ("extras-require")](https://github.com/BlackHolePerturbationToolkit/kerrgeodesic_gw/blob/master/setup.py#L49) on three distributions: passagemath-symbolics, passagemath-plot, and passagemath-repl.

- See https://github.com/passagemath/passagemath/issues/248 for many more examples how to change a user package to make it ready for passagemath and the Python ecosystem.

The modularized design also enables productive porting efforts to new platforms.
- Packages marked ‹Windows› are available on PyPI as binary wheels for native Windows.
- Packages marked ‹MSYS2› are available in the [MSYS2 software distribution](https://www.msys2.org/) on Windows.
- Packages marked ‹Wasm› are available in the prefix.dev
[emscripten-forge/4x](https://prefix.dev/channels/@emscripten-forge/4x) and [6x](https://prefix.dev/channels/@emscripten-forge/6x) channels for serverless in-browser use via WebAssembly.

Here is an overview of the distribution packages of passagemath.

### Distributions named after a basic mathematical structure

The packages may also cover a wide range of generalizations/applications of the structure after which they are named. Users who work in a specialized research area will, of course, recognize what structures they need. The down-to-earth naming also creates discoverability by a broader audience.

[![PyPI: passagemath-categories](https://img.shields.io/pypi/v/passagemath-categories.svg?label=passagemath-categories)](https://pypi.python.org/pypi/passagemath-categories) Sage extends Python's object system by dynamic mix-in classes that are driven by categories and axioms. It is loosely modeled on concepts of category theory and inspired by Scratchpad/Axiom/FriCAS, Magma, and MuPAD. This distribution package contains the full set of categories defined by Sage, as well as basic mathematical objects such as integers and rational numbers, a basic implementation of polynomials, and affine spaces.  Like the more basic passagemath-objects, it only depends on the basic arithmetic libraries [GMP](http://gmplib.org), [MPFR](http://mpfr.org/), [MPC](https://www.multiprecision.org/mpc), on the Cython interface [gmpy2](https://pypi.org/project/gmpy2/) to these libraries, and on [cysignals](https://github.com/sagemath/cysignals). ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-combinat](https://img.shields.io/pypi/v/passagemath-combinat.svg?label=passagemath-combinat)](https://pypi.python.org/pypi/passagemath-combinat) provides "everything combinatorial", except for graphs. It consists of about 350 first-party Python and Cython modules and also provides the functionality of [SYMMETRICA](http://www.algorithm.uni-bayreuth.de/en/research/SYMMETRICA), the library for representation theory of the symmetric group, combinatorics of tableaux, symmetric functions, etc. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-graphs](https://img.shields.io/pypi/v/passagemath-graphs.svg?label=passagemath-graphs)](https://pypi.python.org/pypi/passagemath-graphs) provides directed and undirected graphs, but also posets, combinatorial designs, abstract simplicial complexes, quivers, etc.  It consists of over 170 first-party Python and Cython modules and uses the [Boost Graph Library](https://github.com/boostorg/graph), with additional functionality from [NetworkX](https://networkx.github.io/) and several other libraries. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-groups](https://img.shields.io/pypi/v/passagemath-groups.svg?label=passagemath-groups)](https://pypi.python.org/pypi/passagemath-groups) provides groups and invariant theory. It heavily depends on [GAP](https://www.gap-system.org) via passagemath-gap. ‹Linux·macOS·WSL···›

[![PyPI: passagemath-modules](https://img.shields.io/pypi/v/passagemath-modules.svg?label=passagemath-modules)](https://pypi.python.org/pypi/passagemath-modules) provides vector spaces, modules, matrices, tensors, homology, coding theory, abelian groups, matroids, etc. It consists of over 440 first-party Python and Cython modules and depends on the [GNU Scientific Library](http://www.gnu.org/software/gsl/) and [NumPy](https://numpy.org/). ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-polyhedra](https://img.shields.io/pypi/v/passagemath-polyhedra.svg?label=passagemath-polyhedra)](https://pypi.python.org/pypi/passagemath-polyhedra) provides convex polyhedra in arbitrary dimension on the basis of the [Parma Polyhedra Library](https://www.bugseng.com/ppl). It consists of about 130 first-party Python and Cython modules that also provide fans, hyperplane arrangements, polyhedral complexes, linear and mixed-integer optimization, lattice point sets, and toric varieties. ‹Linux·macOS·WSL··MSYS2·Wasm›

[![PyPI: passagemath-schemes](https://img.shields.io/pypi/v/passagemath-schemes.svg?label=passagemath-schemes)](https://pypi.python.org/pypi/passagemath-schemes) provides algebraic varieties, schemes, elliptic curves, modular forms, etc. ‹Linux·macOS·WSL···›

[![PyPI: passagemath-symbolics](https://img.shields.io/pypi/v/passagemath-symbolics.svg?label=passagemath-symbolics)](https://pypi.python.org/pypi/passagemath-symbolics) provides symbolic expressions implemented in Pynac, a fork of [GiNaC](https://www.ginac.de/), symbolic calculus using [Maxima](http://maxima.sourceforge.net), and interfaces to various other symbolic software systems including [SymPy](https://www.sympy.org/en/index.html), as well as differential geometry ([SageManifolds](https://sagemanifolds.obspm.fr/)). ‹Linux·macOS·WSL···Wasm›

### Distributions named after a third-party non-Python dependency

This makes technical sense because the dependencies will be localized to this distribution package, but it also helps give **attribution and visibility** to these libraries and projects that Sage depends on.
| Standard packages | Optional packages  |
| :---------------- | :----------------  |
| [![PyPI: passagemath-cddlib](https://img.shields.io/pypi/v/passagemath-cddlib.svg?label=passagemath-cddlib)](https://pypi.python.org/pypi/passagemath-cddlib) provides the functionality of [cddlib](https://github.com/cddlib/cddlib), the library for polyhedral representation conversion. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-benzene](https://img.shields.io/pypi/v/passagemath-benzene.svg?label=passagemath-benzene)](https://pypi.python.org/pypi/passagemath-benzene) provides the functionality of benzene, generating nonisomorphic fusene and benzenoid graphs. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-cliquer](https://img.shields.io/pypi/v/passagemath-cliquer.svg?label=passagemath-cliquer)](https://pypi.python.org/pypi/passagemath-cliquer) provides the functionality of [cliquer](https://users.aalto.fi/~pat/cliquer.html), finding cliques in weighted graphs. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-bliss](https://img.shields.io/pypi/v/passagemath-bliss.svg?label=passagemath-bliss)](https://pypi.python.org/pypi/passagemath-bliss) provides the functionality of [bliss](https://users.aalto.fi/~tjunttil/bliss/index.html), a tool for computing automorphism groups and canonical forms of graphs. ‹Linux·macOS·WSL··MSYS2·Wasm›  |
| [![PyPI: passagemath-ecl](https://img.shields.io/pypi/v/passagemath-ecl.svg?label=passagemath-ecl)](https://pypi.python.org/pypi/passagemath-ecl) provides the functionality of Embeddable Common Lisp. ‹Linux·macOS·WSL···Wasm› | [![PyPI: passagemath-brial](https://img.shields.io/pypi/v/passagemath-brial.svg?label=passagemath-brial)](https://pypi.python.org/pypi/passagemath-brial) provides the functionality of [BRiAl](https://github.com/BRiAl/BRiAl), a Boolean Ring Algebra implementation using binary decision diagrams (successor to PolyBoRi). ‹Linux·macOS·WSL··MSYS2·Wasm›  |
| [![PyPI: passagemath-eclib](https://img.shields.io/pypi/v/passagemath-eclib.svg?label=passagemath-eclib)](https://pypi.python.org/pypi/passagemath-eclib) provides modules depending on [eclib](https://github.com/JohnCremona/eclib), the library for enumerating and computing with elliptic curves defined over the rational numbers. ‹Linux·macOS·WSL···Wasm› | [![PyPI: passagemath-buckygen](https://img.shields.io/pypi/v/passagemath-buckygen.svg?label=passagemath-buckygen)](https://pypi.python.org/pypi/passagemath-buckygen) provides the functionality of buckygen, generating nonisomorphic fullerene graphs. ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-flint](https://img.shields.io/pypi/v/passagemath-flint.svg?label=passagemath-flint)](https://pypi.python.org/pypi/passagemath-flint) provides modules depending on [FLINT](https://flintlib.org), the Fast Library for Number Theory. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-cmr](https://img.shields.io/pypi/v/passagemath-cmr.svg?label=passagemath-cmr)](https://pypi.python.org/pypi/passagemath-cmr) provides the functionality of the [Combinatorial Matrix Recognition library](https://discopt.github.io/cmr/), Seymour decomposition of TU matrices etc. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›  |
| [![PyPI: passagemath-gap](https://img.shields.io/pypi/v/passagemath-gap.svg?label=passagemath-gap)](https://pypi.python.org/pypi/passagemath-gap) provides modules depending on [GAP](https://www.gap-system.org), the system for computational discrete algebra with emphasis on Computational Group Theory. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-coin-or-cbc](https://img.shields.io/pypi/v/passagemath-coin-or-cbc.svg?label=passagemath-coin-or-cbc&color=6686c1)](https://pypi.python.org/pypi/passagemath-coin-or-cbc) provides a mixed-integer linear programming backend using COIN-OR Cbc.  |
| [![PyPI: passagemath-gfan](https://img.shields.io/pypi/v/passagemath-gfan.svg?label=passagemath-gfan)](https://pypi.python.org/pypi/passagemath-gfan) provides the functionality of [gfan](https://users-math.au.dk/jensen/software/gfan/gfan.html), computing Groebner fans and tropical varieties. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-coxeter3](https://img.shields.io/pypi/v/passagemath-coxeter3.svg?label=passagemath-coxeter3)](https://pypi.python.org/pypi/passagemath-coxeter3) provides the functionality of the [coxeter3](https://github.com/tscrim/coxeter) library. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-giac](https://img.shields.io/pypi/v/passagemath-giac.svg?label=passagemath-giac)](https://pypi.python.org/pypi/passagemath-giac) provides the functionality of [Giac](http://www-fourier.ujf-grenoble.fr/~parisse/giac.html), a general purpose computer algebra system. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-cplex](https://img.shields.io/pypi/v/passagemath-cplex.svg?label=passagemath-cplex&color=6686c1)](https://pypi.python.org/pypi/passagemath-cplex) provides a mixed-integer linear programming backend using CPLEX.  |
| [![PyPI: passagemath-glpk](https://img.shields.io/pypi/v/passagemath-glpk.svg?label=passagemath-glpk)](https://pypi.python.org/pypi/passagemath-glpk) provides a mixed integer linear optimization backend using [GLPK](http://www.gnu.org/software/glpk), the GNU Linear Programming Kit. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-fricas](https://img.shields.io/pypi/v/passagemath-fricas.svg?label=passagemath-fricas)](https://pypi.python.org/pypi/passagemath-fricas) provides the functionality of the computer algebra system FriCAS. ‹Linux·macOS·WSL···›
| [![PyPI: passagemath-gsl](https://img.shields.io/pypi/v/passagemath-gsl.svg?label=passagemath-gsl)](https://pypi.python.org/pypi/passagemath-gsl) provides numerical methods using the GNU Scientific Library. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-frobby](https://img.shields.io/pypi/v/passagemath-frobby.svg?label=passagemath-frobby)](https://pypi.python.org/pypi/passagemath-frobby) provides the functionality of Frobby, computations on monomial ideals. ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-highs](https://img.shields.io/pypi/v/passagemath-highs.svg?label=passagemath-highs)](https://pypi.python.org/pypi/passagemath-highs) provides a mixed-integer linear programming backend using [HiGHS](https://www.highs.dev). ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-gap3](https://img.shields.io/pypi/v/passagemath-gap3.svg?label=passagemath-gap3)](https://pypi.python.org/pypi/passagemath-gap3) provides the functionality of GAP3 for reflection groups. ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-homfly](https://img.shields.io/pypi/v/passagemath-homfly.svg?label=passagemath-homfly)](https://pypi.python.org/pypi/passagemath-homfly) provides the functionality of [libhomfly](https://github.com/miguelmarco/libhomfly), the library to compute the homfly polynomial of knots and links. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-glucose](https://img.shields.io/pypi/v/passagemath-glucose.svg?label=passagemath-glucose)](https://pypi.python.org/pypi/passagemath-glucose) provides an interface to the SAT solver [glucose](http://www.labri.fr/perso/lsimon/glucose/). ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-iml](https://img.shields.io/pypi/v/passagemath-iml.svg?label=passagemath-iml)](https://pypi.python.org/pypi/passagemath-iml) provides the functionality of IML, linear algebra for integer matrices. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-graphviz](https://img.shields.io/pypi/v/passagemath-graphviz.svg?label=passagemath-graphviz)](https://pypi.python.org/pypi/passagemath-graphviz) provides the functionality of Graphviz. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-lcalc](https://img.shields.io/pypi/v/passagemath-lcalc.svg?label=passagemath-lcalc)](https://pypi.python.org/pypi/passagemath-lcalc) provides the functionality of [lcalc](http://oto.math.uwaterloo.ca/~mrubinst/L_function_public/L.html), the L-function calculator. ‹Linux·macOS·WSL···Wasm› | [![PyPI: passagemath-gurobi](https://img.shields.io/pypi/v/passagemath-gurobi.svg?label=passagemath-gurobi&color=6686c1)](https://pypi.python.org/pypi/passagemath-gurobi) provides a mixed-integer linear programming backend using Gurobi.  |
| [![PyPI: passagemath-libbraiding](https://img.shields.io/pypi/v/passagemath-libbraiding.svg?label=passagemath-libbraiding)](https://pypi.python.org/pypi/passagemath-libbraiding) provides the functionality of [libbraiding](https://github.com/miguelmarco/libbraiding), computing centralizers, conjugacy, and other properties of braids. ‹Linux·macOS·WSL··MSYS2·› | [![PyPI: passagemath-kissat](https://img.shields.io/pypi/v/passagemath-kissat.svg?label=passagemath-kissat)](https://pypi.python.org/pypi/passagemath-kissat) provides an interface to the SAT solver [kissat](https://fmv.jku.at/kissat/). ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-libecm](https://img.shields.io/pypi/v/passagemath-libecm.svg?label=passagemath-libecm)](https://pypi.python.org/pypi/passagemath-libecm) provides the functionality of [GMP-ECM](https://gitlab.inria.fr/zimmerma/ecm), the elliptic curve method for integer factorization. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-latte-4ti2](https://img.shields.io/pypi/v/passagemath-latte-4ti2.svg?label=passagemath-latte-4ti2)](https://pypi.python.org/pypi/passagemath-latte-4ti2) provides  interfaces to [LattE integrale](https://www.math.ucdavis.edu/~latte/) and [4ti2](https://github.com/4ti2/4ti2). ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-linbox](https://img.shields.io/pypi/v/passagemath-linbox.svg?label=passagemath-linbox)](https://pypi.python.org/pypi/passagemath-linbox) provides the functionality of the [LinBox suite](https://linalg.org/) (Givaro, fflas-ffpack, LinBox). ‹Linux·macOS·WSL···Wasm› | [![PyPI: passagemath-lie](https://img.shields.io/pypi/v/passagemath-lie.svg?label=passagemath-lie)](https://pypi.python.org/pypi/passagemath-lie) provides the functionality of LiE. ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-m4ri-m4rie](https://img.shields.io/pypi/v/passagemath-m4ri-m4rie.svg?label=passagemath-m4ri-m4rie)](https://pypi.python.org/pypi/passagemath-m4ri-m4rie) provides the functionality of the libraries [m4ri](https://bitbucket.org/malb/m4ri/src/master/) and [m4rie](https://bitbucket.org/malb/m4rie/src/master/). ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-lrslib](https://img.shields.io/pypi/v/passagemath-lrslib.svg?label=passagemath-lrslib)](https://pypi.python.org/pypi/passagemath-lrslib) provides the functionality of [lrslib](http://cgm.cs.mcgill.ca/~avis/C/lrs.html), reverse search for vertex enumeration and convex hull problems. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-maxima](https://img.shields.io/pypi/v/passagemath-maxima.svg?label=passagemath-maxima)](https://pypi.python.org/pypi/passagemath-maxima) provides the functionality of the computer algebra system Maxima. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-macaulay2](https://img.shields.io/pypi/v/passagemath-macaulay2.svg?label=passagemath-macaulay2)](https://pypi.python.org/pypi/passagemath-macaulay2) provides an interface to [Macaulay2](https://github.com/Macaulay2/M2), for computing in commutative algebra, algebraic geometry and related fields. ‹Linux·macOS·WSL···›  |
| | [![PyPI: passagemath-mathilda](https://img.shields.io/pypi/v/passagemath-mathilda.svg?label=passagemath-mathilda)](https://pypi.python.org/pypi/passagemath-mathilda) provides the functionality of the computer algebra system [Mathilda](https://github.com/stblake/mathilda). ‹Linux·macOS·WSL··MSYS2·Wasm›  |
| [![PyPI: passagemath-nauty](https://img.shields.io/pypi/v/passagemath-nauty.svg?label=passagemath-nauty)](https://pypi.python.org/pypi/passagemath-nauty) provides the functionality of [nauty and traces](https://pallini.di.uniroma1.it), computing automorphism groups of graphs and digraphs. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-mcqd](https://img.shields.io/pypi/v/passagemath-mcqd.svg?label=passagemath-mcqd)](https://pypi.python.org/pypi/passagemath-mcqd) provides the functionality of [mcqd](https://gitlab.com/janezkonc/mcqd), finding a maximum clique in a graph. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-ntl](https://img.shields.io/pypi/v/passagemath-ntl.svg?label=passagemath-ntl)](https://pypi.python.org/pypi/passagemath-ntl) provides the functionality of [NTL](http://www.shoup.net/ntl/), a library for doing number theory. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-meataxe](https://img.shields.io/pypi/v/passagemath-meataxe.svg?label=passagemath-meataxe)](https://pypi.python.org/pypi/passagemath-meataxe) provides matrices over small finite fields using [meataxe](http://users.minet.uni-jena.de/~king/SharedMeatAxe). ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-palp](https://img.shields.io/pypi/v/passagemath-palp.svg?label=passagemath-palp)](https://pypi.python.org/pypi/passagemath-palp) provides the functionality of [PALP](http://hep.itp.tuwien.ac.at/~kreuzer/CY/CYpalp.html), lattice polytopes with applications to toric geometry. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-msolve](https://img.shields.io/pypi/v/passagemath-msolve.svg?label=passagemath-msolve)](https://pypi.python.org/pypi/passagemath-msolve) provides an interface to [msolve](https://msolve.lip6.fr/), the polynomial system solver. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-pari](https://img.shields.io/pypi/v/passagemath-pari.svg?label=passagemath-pari)](https://pypi.python.org/pypi/passagemath-pari) provides the functionality of [PARI/GP](http://pari.math.u-bordeaux.fr/), the computer algebra system for fast computations in number theory. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-plantri](https://img.shields.io/pypi/v/passagemath-plantri.svg?label=passagemath-plantri)](https://pypi.python.org/pypi/passagemath-plantri) provides the functionality of [plantri](https://users.cecs.anu.edu.au/~bdm/plantri/), generating planar graphs. ‹Linux·macOS·WSL··MSYS2·›  |
| [![PyPI: passagemath-planarity](https://img.shields.io/pypi/v/passagemath-planarity.svg?label=passagemath-planarity)](https://pypi.python.org/pypi/passagemath-planarity) provides the functionality of the [Edge Addition Planarity Suite](https://github.com/graph-algorithms/edge-addition-planarity-suite/) for graphs. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-polymake](https://img.shields.io/pypi/v/passagemath-polymake.svg?label=passagemath-polymake)](https://pypi.python.org/pypi/passagemath-polymake) provides the functionality of [polymake](https://passagemath.org/docs/latest/html/en/reference/spkg/polymake.html), polyhedral geometry. ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-ppl](https://img.shields.io/pypi/v/passagemath-ppl.svg?label=passagemath-ppl&color=6686c1)](https://pypi.python.org/pypi/passagemath-ppl) provides the functionality of the Parma Polyhedra Library. ‹Linux·macOS·WSL··MSYS2·Wasm› | [![PyPI: passagemath-qepcad](https://img.shields.io/pypi/v/passagemath-qepcad.svg?label=passagemath-qepcad)](https://pypi.python.org/pypi/passagemath-qepcad) provides the functionality of [QEPCAD](https://github.com/chriswestbrown/qepcad), quantifier elimination by partial cylindrical algebraic decomposition. ‹Linux·macOS·WSL···Wasm›  |
| [![PyPI: passagemath-primesieve-primecount](https://img.shields.io/pypi/v/passagemath-primesieve-primecount.svg?label=passagemath-primesieve-primecount&color=6686c1)](https://pypi.python.org/pypi/passagemath-primesieve-primecount) provides the functionality of the primesieve and primecount libraries. ‹Linux·macOS·WSL···Wasm› | [![PyPI: passagemath-rubiks](https://img.shields.io/pypi/v/passagemath-rubiks.svg?label=passagemath-rubiks)](https://pypi.python.org/pypi/passagemath-rubiks) provides algorithms for Rubik's cube. ‹Linux·macOS·WSL···›  |
| [![PyPI: passagemath-rankwidth](https://img.shields.io/pypi/v/passagemath-rankwidth.svg?label=passagemath-rankwidth)](https://pypi.python.org/pypi/passagemath-rankwidth) provides the functionality of [rw](https://sourceforge.net/projects/rankwidth), rank decompositions of graphs. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm› | [![PyPI: passagemath-sirocco](https://img.shields.io/pypi/v/passagemath-sirocco.svg?label=passagemath-sirocco)](https://pypi.python.org/pypi/passagemath-sirocco) provides the functionality of [sirocco](https://github.com/miguelmarco/SIROCCO2), certified root continuation of bivariate polynomials. ‹Linux·macOS·WSL··MSYS2·Wasm›  |
| [![PyPI: passagemath-singular](https://img.shields.io/pypi/v/passagemath-singular.svg?label=passagemath-singular)](https://pypi.python.org/pypi/passagemath-singular) provides the functionality from [Singular](https://www.singular.uni-kl.de/), the CAS for polynomial computations, algebraic geometry, singularity theory. ‹Linux·macOS·WSL···› | [![PyPI: passagemath-tdlib](https://img.shields.io/pypi/v/passagemath-tdlib.svg?label=passagemath-tdlib)](https://pypi.python.org/pypi/passagemath-tdlib) provides the functionality of [treedec](https://gitlab.com/freetdi/treedec), algorithms concerning tree decompositions of graphs. ‹Linux·macOS·WSL··MSYS2·Wasm›  |
| [![PyPI: passagemath-sympow](https://img.shields.io/pypi/v/passagemath-sympow.svg?label=passagemath-sympow)](https://pypi.python.org/pypi/passagemath-sympow) provides the functionality of [sympow](https://gitlab.com/rezozer/forks/sympow), special values of symmetric power elliptic curve L-functions. ‹Linux·macOS·WSL···Wasm› | [![PyPI: passagemath-tides](https://img.shields.io/pypi/v/passagemath-tides.svg?label=passagemath-tides)](https://pypi.python.org/pypi/passagemath-tides) provides the functionality of TIDES, high-precision ODE solving. ‹Linux·macOS·WSL····›  |
| [![PyPI: passagemath-tachyon](https://img.shields.io/pypi/v/passagemath-tachyon.svg?label=passagemath-tachyon)](https://pypi.python.org/pypi/passagemath-tachyon) provides the functionality of the ray tracing system [tachyon](http://jedi.ks.uiuc.edu/~johns/raytracer/). ‹Linux·macOS·WSL···› | [![PyPI: passagemath-topcom](https://img.shields.io/pypi/v/passagemath-topcom.svg?label=passagemath-topcom)](https://pypi.python.org/pypi/passagemath-topcom) provides the functionality of [TOPCOM](https://www.wm.uni-bayreuth.de/de/team/rambau_joerg/TOPCOM/), triangulations of point configurations and oriented matroids. ‹Linux·macOS·WSL···Wasm›  |

### Distributions named after a technical functionality

[![PyPI: passagemath-bootstrap](https://img.shields.io/pypi/v/passagemath-bootstrap.svg?label=passagemath-bootstrap)](https://pypi.python.org/pypi/passagemath-bootstrap) Package database. ‹Linux·macOS·WSL··MSYS2·›

[![PyPI: passagemath-conf](https://img.shields.io/pypi/v/passagemath-conf.svg?label=passagemath-conf)](https://pypi.python.org/pypi/passagemath-conf) Confectionery and configuration system. ‹Linux·macOS·WSL···›

[![PyPI: passagemath-docbuild](https://img.shields.io/pypi/v/passagemath-docbuild.svg?label=passagemath-docbuild)](https://pypi.python.org/pypi/passagemath-docbuild) Build system for the Sage documentation based on Sphinx. ‹Linux·macOS·WSL···›

[![PyPI: passagemath-environment](https://img.shields.io/pypi/v/passagemath-environment.svg?label=passagemath-environment)](https://pypi.python.org/pypi/passagemath-environment) provides the `sage` script for launching the Sage REPL and accessing various developer tools and Python modules that provide the connection to the system and software environment. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-objects](https://img.shields.io/pypi/v/passagemath-objects.svg?label=passagemath-objects)](https://pypi.python.org/pypi/passagemath-objects) Sage extends Python's object system by dynamic   mix-in classes that are driven by categories and axioms. It is loosely modeled on concepts of category theory and inspired by Scratchpad/Axiom/FriCAS, Magma, and MuPAD. This distribution package makes Sage objects, the element/parent framework, basic categories and functors, the coercion system and the related metaclasses available. It only depends on the basic arithmetic libraries [GMP](http://gmplib.org), [MPFR](http://mpfr.org/), [MPC](https://www.multiprecision.org/mpc), on the Cython interface [gmpy2](https://pypi.org/project/gmpy2/) to these libraries, and on [cysignals](https://github.com/sagemath/cysignals). ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-plot](https://img.shields.io/pypi/v/passagemath-plot.svg?label=passagemath-plot)](https://pypi.python.org/pypi/passagemath-plot) Plotting facilities, depending on [matplotlib](https://matplotlib.org) for 2D graphics, [three.js](https://passagemath.org/docs/latest/html/en/reference/spkg/threejs.html) for 3D graphics. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-repl](https://img.shields.io/pypi/v/passagemath-repl.svg?label=passagemath-repl)](https://pypi.python.org/pypi/passagemath-repl) The top-level interactive environment with the preparser that defines the surface language of Sage. This distribution also includes the doctesting facilities (`sage -t`), as the doctests are written in the surface language. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-setup](https://img.shields.io/pypi/v/passagemath-setup.svg?label=passagemath-setup)](https://pypi.python.org/pypi/passagemath-setup) Build system for the Sage library. ‹Linux·macOS·WSL·Windows·MSYS2·Wasm›

[![PyPI: passagemath-standard](https://img.shields.io/pypi/v/passagemath-standard.svg?label=passagemath-standard)](https://pypi.python.org/pypi/passagemath-standard) Everything as provided by a standard installation of the Sage distribution. This is reduced to an empty meta-package. ‹Linux·macOS·WSL···›

[![PyPI: passagemath-standard-no-symbolics](https://img.shields.io/pypi/v/passagemath-standard-no-symbolics.svg?label=passagemath-standard-no-symbolics)](https://pypi.python.org/pypi/passagemath-standard-no-symbolics) Ideally an empty meta-package that depends on everything that is not in passagemath-symbolics; as a catch-all mechanism, this distribution ships all modules that do not carry a `# sage_setup: distribution = ...` directive. ‹Linux·macOS·WSL···›


‹Windows› Installation on Windows
---------------------------------

The modularized packages marked above as ‹Windows› can be installed
into Python on Windows using pip.


‹MSYS2› Installation on Windows from MSYS2 Packages
---------------------------------------------------

The modularized packages marked above as ‹MSYS2› can be installed
using the [MSYS2 software distribution](https://www.msys2.org/).

After installing MSYS2, use pacman to install some of the
[available packages](https://packages.msys2.org/search?t=pkg&q=passagemath).

```bash session
$ pacman -S mingw-w64-ucrt-x86_64-python-passagemath-{cmr,repl}
```

Then start the Sage REPL:

```bash session
$ sage
...
sage: from passagemath_cmr import *
```


‹Wasm› Serverless In-Browser Use with WebAssembly and JupyterLite
-----------------------------------------------------------------

WebAssembly builds of the modularized packages marked above as ‹Wasm›,
using the Emscripten toolchain, are available in the prefix.dev
[emscripten-forge/4x](https://prefix.dev/channels/@emscripten-forge/4x) and
[6x](https://prefix.dev/channels/@emscripten-forge/6x) channels.

They can be used with [JupyterLite](https://github.com/jupyterlite/jupyterlite)
in a web browser for serverless operation, as illustrated by the
[passagemath JupyterLite demo website](http://passagemath.org/passagemath-jupyterlite-demo/)
and the JupyterLite tabs on all code examples in the
[online documentation](https://passagemath.org/docs/latest/html/en/index.html).

[![lite-badge](https://jupyterlite.rtfd.io/en/latest/_static/badge.svg)](http://passagemath.org/passagemath-jupyterlite-demo/notebooks/?path=passagemath-combinat.ipynb)


Building from Source: Table of Contents
---------------------------------------

**The remainder of this README contains self-contained instructions for building passagemath from source.**
This requires you to clone the git repository (as described in this README).

* [\[Windows\] Preparing the Platform](#windows-preparing-the-platform)
* [\[macOS\] Preparing the Platform](#macos-preparing-the-platform)
* [Preparation for Building from Source](#preparation-for-building-from-source)
* [Variant A: Editable Installation with a uv Workspace](#variant-a-editable-installation-with-a-uv-workspace)
* [Variant B: Installation from Source with pip and constraint files](#variant-b-installation-from-source-with-pip-and-constraint-files)
* [Variant C: Traditional Installation from Source as Sage-the-Distribution](#variant-c-traditional-installation-from-source-as-sage-the-distribution)
* [Use With an Existing Jupyter Installation](#use-with-an-existing-jupyter-installation)
* [Directory Layout](#directory-layout)

[Windows] Preparing the Platform
--------------------------------

The preferred way to run Sage on Windows is using Windows Subsystem for
Linux (WSL). Follow the
[official WSL setup guide](https://docs.microsoft.com/en-us/windows/wsl/faq)
to install Ubuntu (or another Linux distribution).
Make sure you allocate WSL sufficient RAM; 5GB is known to work, while
2GB might be not enough for building Sage from source.
Then all instructions for installation in Linux apply.

As an alternative, you can also run Linux on Windows using Docker
or other virtualization solutions.

[macOS] Preparing the Platform
------------------------------

- If your Mac uses the Apple Silicon (M1, M2, M3, M4; arm64) architecture and
  you set up your Mac by transferring files from an older Mac, make sure
  that the directory ``/usr/local`` does not contain an old copy of Homebrew
  (or other software) for the x86_64 architecture that you may have copied
  over.  Note that Homebrew for Apple Silicon is installed in ``/opt/homebrew``,
  not ``/usr/local``.

- We strongly recommend to use Homebrew ("the missing package
  manager for macOS") from https://brew.sh/, which provides the ``gfortran``
  compiler and many libraries.

- Otherwise, if you do not wish to install Homebrew, you will need to install
  the latest version of Xcode Command Line Tools.  Open a terminal window and
  run `xcode-select --install`; then click "Install" in the pop-up window.  If
  the Xcode Command Line Tools are already installed, you may want to check if
  they need to be updated by typing `softwareupdate -l`.

Preparation for Building from Source
------------------------------------

The instructions cover all of Linux, macOS, WSL, and Windows with MSYS2.

More details, providing a background for these instructions, can be found
in the section [Install from Source Code](https://passagemath.org/docs/latest/html/en/installation/source.html)
in the Installation Guide.


1.  Decide on the source/build directory (`SAGE_ROOT`):

    - Any subdirectory of your :envvar:`HOME` directory should do.

    - For example, you could use `SAGE_ROOT=~/sage/passagemath`, which we
      will use as the running example below.

    - You need at least 10 GB of free disk space.

    - The full path to the source directory must contain **no spaces**.

    - After starting the build, you cannot move the source/build
      directory without breaking things.

    - You may want to avoid slow filesystems such as
      [network file systems (NFS)](https://en.wikipedia.org/wiki/Network_File_System)
      and the like.

    - [macOS] macOS allows changing directories without using exact capitalization.
      Beware of this convenience when compiling for macOS. Ignoring exact
      capitalization when changing into :envvar:`SAGE_ROOT` can lead to build
      errors for dependencies requiring exact capitalization in path names.

2.  Clone the sources with `git`:

    - To check that `git` is available, open a terminal and enter
      the following command at the shell prompt (`$`):

            $ git --version
            git version 2.42.0

      The exact version does not matter, but if this command gives an error,
      install `git` using your package manager, using one of these commands:

            $ sudo pacman -S git                          # on Arch Linux
            $ sudo apt-get update && apt-get install git  # on Debian/Ubuntu
            $ sudo yum install git                        # on Fedora/Redhat/CentOS
            $ sudo zypper install git                     # on openSUSE
            $ sudo xbps-install git                       # on Void Linux

    - Create the directory where `SAGE_ROOT` should be established:

            $ mkdir -p ~/sage
            $ cd ~/sage

    - Clone the passagemath git repository:

            $ git clone -c core.symlinks=true --filter blob:none  \
                        --origin passagemath \
                        https://github.com/passagemath/passagemath.git

      This will create the subdirectory `~/sage/passagemath`. (See the section
      [Setting up git](https://passagemath.org/docs/latest/html/en/developer/git_setup.html)
      and the following sections in the Sage Developer's Guide
      for more information.)

    - Change into the created subdirectory:

            $ cd passagemath

    - [Windows] The passagemath source tree contains symbolic links, and the
      build will not work if Windows line endings rather than UNIX
      line endings are used.

      Therefore it is recommended (but not necessary) to use the
      WSL version of `git`.

3.  Install system packages.

    Either refer for this to the [section on installation from
    source](https://passagemath.org/docs/latest/html/en/installation/source.html) in the
    Sage Installation Manual for compilations of system packages
    that you can install.

    The precise list of packages varies with the version of your
    distribution. If a package is not available and gives an error, just skip it
    and try again with the rest of the packages.

    When done, skip to step 7 (bootstrapping).

    Alternatively, follow the more fine-grained approach below.

4.  [Linux, WSL] Install the required minimal build prerequisites:

    - Compilers: `gcc`, `gfortran`, `g++` (GCC versions from 10.3 to 16.x
      and recent versions of Clang (LLVM) are supported).
      See [build/pkgs/gcc/SPKG.rst](build/pkgs/gcc/SPKG.rst) and
      [build/pkgs/gfortran/SPKG.rst](build/pkgs/gfortran/SPKG.rst)
      for a discussion of suitable compilers.

    - Build tools: GNU `make`, GNU `m4`, `perl` (including
      `ExtUtils::MakeMaker`), `ranlib`, `git`, `tar`, `bc`.
      See [build/pkgs/_prereq/SPKG.rst](build/pkgs/_prereq/SPKG.rst) for
      more details.

    - Python 3.4 or later, or Python 2.7, a full installation including
      `urllib`; but ideally version 3.12.x or later, which
      will avoid having to build Sage's own copy of Python 3.
      See [build/pkgs/python3/SPKG.rst](build/pkgs/python3/SPKG.rst)
      for more details.

    We have collected lists of system packages that provide these build
    prerequisites. See, in the folder
    [build/pkgs/_prereq/distros](build/pkgs/_prereq/distros),
    the files
    [arch.txt](build/pkgs/_prereq/distros/arch.txt),
    [debian.txt](build/pkgs/_prereq/distros/debian.txt)
    (also for Ubuntu, Linux Mint, etc.),
    [fedora.txt](build/pkgs/_prereq/distros/fedora.txt)
    (also for Red Hat, CentOS),
    [opensuse.txt](build/pkgs/_prereq/distros/opensuse.txt),
    [slackware.txt](build/pkgs/_prereq/distros/slackware.txt), and
    [void.txt](build/pkgs/_prereq/distros/void.txt), or visit
    https://passagemath.org/docs/latest/html/en/reference/spkg/_prereq.html#spkg-prereq

5.  Optional: It is recommended that you have both LaTeX and
    the ImageMagick tools (e.g. the "convert" command) installed
    since some plotting functionality benefits from them.

6.  Install the bootstrapping prerequisites. See the files in the folder
    [build/pkgs/_bootstrap/distros](build/pkgs/_bootstrap/distros), or
    visit
    https://passagemath.org/docs/latest/html/en/reference/spkg/_bootstrap.html#spkg-bootstrap

7.  Sanitize the build environment. Use the command

        $ env

    to inspect the current environment variables, in particular `PATH`,
    `PKG_CONFIG_PATH`, `LD_LIBRARY_PATH`, `CFLAGS`, `CPPFLAGS`, `CXXFLAGS`,
    and `LDFLAGS` (if set).

    Remove items from these (colon-separated) environment variables
    that Sage should not use for its own build. In particular, remove
    items if they refer to a previous Sage installation.

    - [WSL] In particular, WSL imports many items from the Windows
      `PATH` variable into the Linux environment, which can lead to
      confusing build errors. These items typically start with `/mnt/c`.
      It is best to remove all of them from the environment variables.
      For example, you can set `PATH` using the command:

            $ export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/lib/wsl/lib

    - [macOS with homebrew] Set required environment variables for the build:

            $ source ./.homebrew-build-env

      This is to make some of Homebrew's packages (so-called keg-only
      packages) available for the build. Run it once to apply the
      suggestions for the current terminal session. You may need to
      repeat this command before you rebuild Sage from a new terminal
      session, or after installing additional homebrew packages.  (You
      can also add it to your shell profile so that it gets run
      automatically in all future sessions.)

8.  Bootstrap the source tree using the following command:

        $ make configure

After this step, pick one of the installation variants A, B, C
described in the following sections.


Variant A: Editable Installation with a uv Workspace
----------------------------------------------------

The top-level `pyproject.toml` of the repository declares the modularized
distribution packages in `pkgs/` as members of a
[uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/).  This
is the shortest way to a development installation: `uv` builds the packages from
your clone and installs them in editable mode, so that a change to the Python
sources takes effect without reinstalling.

9.  Install [uv](https://docs.astral.sh/uv/getting-started/installation/).

10. Optionally, configure passagemath-conf to prebuild all standard non-Python
    prerequisites from source.

    ```bash session
    $ export SAGE_CONF_TARGETS="build-local"
    ```

    Otherwise, each Python package will separately request its non-Python
    prerequisites to be built, which is slower.

11. Run ``uv sync``: 

    ```bash session
    $ UV_LOCK_TIMEOUT=10000 uv sync --package passagemath-standard
    ```

    This creates the virtual environment `.venv/` in the source directory and
    installs `passagemath-standard` together with the distribution packages that it
    depends on.  `--package passagemath-standard` selects the dependencies of the
    metapackage passagemath-standard.  You can add several `--package` arguments
    if you wish to build additional, optional packages.

12. Then run Sage as usual:

    ```bash session
    $ source .venv/bin/activate
    (passagemath) $ sage --version
    (passagemath) $ sage -c 'print(factor(2**20 - 1))'
    (passagemath) $ sage -t src/sage/rings/rational.pyx
    ```

Alternatively, without activating the environment, use
`uv run --package passagemath-standard sage` instead of `sage`.

Remarks:

- The first `uv sync` also builds the non-Python prerequisites (*SPKGs*) that the
  distribution packages declare: `passagemath-conf` creates and configures a
  `SAGE_ROOT` in a subdirectory of `~/.sage/`, builds the base toolchain there,
  and the packages install what else they need into it.  This takes a while and
  needs the build prerequisites described in the sections above.
- Editable installs put the directory of each distribution package on
  `sys.path`, as the traditional build does with `SAGE_SRC`.  After changing a
  Cython module, or `pkgs/sage-setup` (the build machinery), run `uv sync` again;
  add `--no-cache` in the latter case, because `uv` caches the editable wheels
  and does not notice changes to a path build requirement that keep its version.


Variant B: Installation from Source with pip and constraint files
-----------------------------------------------------------------

9.  Unless you need to install passagemath into a specific existing environment, we recommend
    to create and activate a fresh virtual environment over a suitable Python (3.12.x-3.15.x),
    for example `~/passagemath-venv/` as follows. (Dollar signs are prompts; do not type them.)

    ```bash session
    $ python3 --version
    Python 3.12.7
    $ python3 -m venv ~/passagemath-venv
    $ source ~/passagemath-venv/bin/activate
    ```

10. Let's configure it so that all ``passagemath-*`` packages are built from your
    local clone of the passagemath repository.

    ```bash session
    (passagemath-venv) $ export SAGE_ROOT=$(pwd)
    (passagemath-venv) $ export PIP_CONSTRAINT="$(pwd)/constraints_pkgs.txt"
    (passagemath-venv) $ export PIP_BUILD_CONSTRAINT="$(pwd)/constraints_pkgs.txt"
    (passagemath-venv) $ export SAGE_CONF_TARGETS="build-local"
    ```

    If you wish to build all Python dependencies from source as well,
    using the pinned and patched versions defined by the Sage distribution,
    instead of taking them from binary wheels on PyPI, replace the last command by:

    ```bash session
    (passagemath-venv) $ export SAGE_CONF_TARGETS="build"
    ```

11. Now install [![PyPI: passagemath-conf](https://img.shields.io/pypi/v/passagemath-conf.svg?label=passagemath-conf)](https://pypi.python.org/pypi/passagemath-conf),
    which builds various all prerequisite non-Python packages in a subdirectory of `~/.sage/`,
    as well as the requested wheels.

    The build can be customized by setting `SAGE_CONF_CONFIGURE_ARGS`.

    ```bash session
    (passagemath-venv) $ python3 -m pip cache remove passagemath_conf
    (passagemath-venv) $ python3 -m pip install --force-reinstall -v passagemath-conf
    (passagemath-venv) $ rehash
    ```

12. Depending on what you chose above, a wheelhouse may now provide various
    Python packages. You can list the wheels using the command:

    ```bash session
    (passagemath-venv) $ ls $(sage-config SAGE_SPKG_WHEELS)
    ```

    If this gives an error saying that `sage-config` is not found, check any messages
    that the `pip install` command may have printed. You may need to adjust your `PATH`,
    for example by:

    ```bash session
    (passagemath-venv) $ export PATH="$(python3 -c 'import sysconfig; print(sysconfig.get_path("scripts", "posix_user"))'):$PATH"
    (passagemath-venv) $ ls $(sage-config SAGE_SPKG_WHEELS)
    ```

13. If there are any wheels, arrange for them to be picked up from the wheelhouse:

    ```bash session
    (passagemath-venv) $ export PIP_FIND_LINKS=$(sage-config SAGE_SPKG_WHEELS)
    (passagemath-venv) $ export PIP_PREFER_BINARY=1
    ```

14. Finally, install the Sage library into your virtual environment
    using the meta-package [![PyPI: passagemath-standard](https://img.shields.io/pypi/v/passagemath-standard.svg?label=passagemath-standard)](https://pypi.python.org/pypi/passagemath-standard):

    ```bash session
    (passagemath-venv) $ python3 -m pip install -v passagemath-standard
    (passagemath-venv) $ rehash
    ```

15. Type `sage` to try it out. At the Sage prompt, try for example `2 + 2`,
    `plot(x^2)`, `plot3d(lambda x, y: x*y, (-1, 1), (-1, 1))`
    to test a simple computation and plotting in 2D and 3D.
    Type <kbd>Ctrl</kbd>+<kbd>D</kbd> or `quit` to quit Sage.


Variant C: Traditional Installation from Source as Sage-the-Distribution
------------------------------------------------------------------------

9.  Optionally, decide on the installation prefix (`SAGE_LOCAL`):

    - Traditionally, and by default, Sage is installed into the
      subdirectory hierarchy rooted at `SAGE_ROOT/local/`.

    - This can be changed using `./configure --prefix=SAGE_LOCAL`,
      where `SAGE_LOCAL` is the desired installation prefix, which
      must be writable by the user.

      Unless you use this option in combination with `--enable-editable`,
      you can delete the entire Sage source tree after completing
      the build process.  What is installed in `SAGE_LOCAL` will be
      a self-contained installation of Sage.

    - Note that in Sage's build process, `make` builds **and**
      installs (`make install` is a no-op).  Therefore the
      installation hierarchy must be writable by the user.

    - See the Sage Installation Manual for options if you want to
      install into shared locations such as `/usr/local/`.
      Do not attempt to build Sage as `root`.

10. Optionally, review the configuration options, which includes
    many optional packages:

        $ ./configure --help

    Notable options for Sage developers are the following:

    - Use the option `--config-cache` to have `configure`
      keep a disk cache of configuration values. This gives a nice speedup
      when trying out ticket branches that make package upgrades, which
      involves automatic re-runs of the configuration step.

    - Use the option `--enable-ccache` to have Sage install and use the
      optional package `ccache`, which is preconfigured to keep a
      disk cache of object files created from source files. This can give
      a great speedup when switching between different branches, at the
      expense of disk space use.

11. Optional, but highly recommended: Set some environment variables to
    customize the build.

    The `MAKEFLAGS` variable controls whether to run several jobs in parallel.
    To saturate all the execution threads of your CPU, we recommend to run
    `export MAKEFLAGS="-j$(nproc) -l$(nproc).5"` if you are on Linux, and
    `export MAKEFLAGS="-j$(sysctl -n hw.ncpu) -l$(sysctl -n hw.ncpu).5"` if you
    are on macOS.

    Note that the compilation may nonetheless use a different number of
    processes, e.g., for parts that are built with `ninja` which automatically
    decides on the amount of parallelity to use. In practice, you might
    therefore see twice as many processes during the build process than your
    CPU has execution threads. Unless your system is low on RAM, this should
    not affect the time the compilation takes substantially.

    To reduce the terminal output during the build, type `export V=0`.
    (`V` stands for "verbosity".)

    Some environment variables deserve a special mention: `CC`,
    `CXX` and `FC`. These variables defining your compilers
    can be set at configuration time and their values will be recorded for
    further use at build time and runtime.

    For an in-depth discussion of more environment variables for
    building Sage, see [the installation
    guide](https://passagemath.org/docs/latest/html/en/installation/source.html#environment-variables).

12. Type `./configure`, followed by any options that you wish to use.
    For example, to build Sage with `gf2x` package supplied by Sage,
    use `./configure --with-system-gf2x=no`.

    At the end of a successful `./configure` run, you may see messages
    recommending to install extra system packages using your package
    manager.

    For a large [list of Sage
    packages](https://github.com/sagemath/sage/issues/27330), Sage is able to
    detect whether an installed system package is suitable for use with
    Sage; in that case, Sage will not build another copy from source.

    Sometimes, the messages will recommend to install packages that are
    already installed on your system. See the earlier configure
    messages or the file `config.log` for explanation.  Also, the
    messages may recommend to install packages that are actually not
    available; only the most recent releases of your distribution will
    have all of these recommended packages.

13. Optional: If you choose to install the additional system packages,
    a re-run of `./configure` will test whether the versions installed
    are usable for Sage; if they are, this will reduce the compilation
    time and disk space needed by Sage. The usage of packages may be
    adjusted by `./configure` parameters (check again the output of
    `./configure --help`).

14. Type `make build`.  That's it! Everything is automatic and
    non-interactive.

    If you followed the above instructions, in particular regarding the
    installation of system packages recommended by the output of
    `./configure` (step 10), and regarding the parallel build (step 11),
    building Sage takes less than one hour on a modern computer.
    (Otherwise, it can take much longer.)

    The build should work fine on all fully supported platforms. If it
    does not, we want to know!

15. Type `./sage` to try it out. In Sage, try for example `2 + 2`,
    `plot(x^2)`, `plot3d(lambda x, y: x*y, (-1, 1), (-1, 1))`
    to test a simple computation and plotting in 2D and 3D.
    Type <kbd>Ctrl</kbd>+<kbd>D</kbd> or `quit` to quit Sage.

16. Optional: Type `make ptestlong` to test all examples in the documentation
    (over 200,000 lines of input!) -- this takes from 10 minutes to
    several hours. Don't get too disturbed if there are 2 to 3 failures,
    but always feel free to email the section of `logs/ptestlong.log` that
    contains errors to the [sage-support mailing list](https://groups.google.com/group/sage-support).
    If there are numerous failures, there was a serious problem with your build.

17. Optional: If you want to build a local HTML version of the
    [documentation](https://passagemath.org/docs/latest/html/en/index.html), run
    `make doc-html`. After a successful build, it resides in the directory
    `local/share/doc/sage/html/`. You may want to bookmark it in your browser.

18. Optional: If you want to build the PDF version of the documentation,
    run `make doc-pdf` (this requires LaTeX to be installed).

19. Optional: Install optional packages of interest to you:
    get a list by typing  `./sage --optional` or by visiting the
    [packages documentation page](https://passagemath.org/docs/latest/html/en/reference/spkg/).

20. Optional: Create a symlink to the installed `sage` script in a
    directory in your `PATH`, for example `/usr/local/bin/`. This will
    allow you to start Sage by typing `sage` from anywhere rather than
    having to either type the full path or navigate to the Sage
    directory and type `./sage`. This can be done by running:

        $ sudo ln -s $(./sage -sh -c 'ls $SAGE_ROOT/venv/bin/sage') /usr/local/bin

Use With an Existing Jupyter Installation
-----------------------------------------

21. Optional: Set up SageMath as a Jupyter kernel in an existing Jupyter notebook
    or JupyterLab installation, as described in the section
    [Launching SageMath](https://passagemath.org/docs/latest/html/en/installation/launching.html)
    in the Sage Installation Guide.

Directory Layout
----------------

Simplified directory layout:
```
SAGE_ROOT                 Root directory (create by git clone)
├── COPYING.txt           Copyright information
├── pkgs                  Source trees of Python distribution packages
│   ├── sage-conf
│   │   ├── sage_conf.py
│   │   └── setup.py
│   ├── sage-docbuild
│   │   ├── sage_docbuild/
│   │   └── setup.py
│   ├── sage-setup
│   │   ├── sage_setup/
│   │   └── setup.py
│   ├── sage-sws2rst
│   │   ├── sage_sws2rst/
│   │   └── setup.py
│   ...
│   └── sagemath-standard
│       ├── bin/
│       ├── sage -> ../../src/sage
│       └── setup.py
├── sage                  Script to start Sage
├── src                   Monolithic Sage library source tree
│   ├── bin/              Scripts that Sage uses internally
│   ├── doc/              Sage documentation sources
│   └── sage/             The Sage library source code
└── VERSION.txt
```
For more details see [our Developer's Guide](https://passagemath.org/docs/latest/html/en/developer/coding_basics.html#files-and-directory-structure).
