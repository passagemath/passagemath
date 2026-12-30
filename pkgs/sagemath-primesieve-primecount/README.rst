=========================================================
 passagemath: Cython interface to the primecount library
=========================================================

`passagemath <https://github.com/passagemath/passagemath>`__ is open
source mathematical software in Python, released under the GNU General
Public Licence GPLv2+.

It is a fork of `SageMath <https://www.sagemath.org/>`__, which has been
developed 2005-2026 under the motto “Creating a Viable Open Source
Alternative to Magma, Maple, Mathematica, and MATLAB”.

The passagemath fork uses the motto "Creating a Free Passage Between the
Scientific Python Ecosystem and Mathematical Software Communities."
It was created in October 2024 with the following goals:

-  providing modularized installation with pip from binary wheels,

   - this major project was started in May 2020 in the Sage codebase and completed in passagemath 10.5.29 (May 2025),

-  establishing first-class membership in the scientific Python
   ecosystem,

-  giving `clear attribution of upstream
   projects <https://groups.google.com/g/sage-devel/c/6HO1HEtL1Fs/m/G002rPGpAAAJ>`__,

-  providing independently usable Python interfaces to upstream
   libraries,

-  offering `platform portability and integration testing
   services <https://github.com/passagemath/passagemath/issues/704>`__
   to upstream projects,

-  inviting collaborations with upstream projects,

-  `building a professional, respectful, inclusive
   community <https://groups.google.com/g/sage-devel/c/xBzaINHWwUQ>`__,

-  `empowering Sage users to participate in the scientific Python ecosystem
   <https://github.com/passagemath/passagemath/issues/248>`__ by publishing packages,

-  developing a port to WebAssembly (`Pyodide <https://pyodide.org/en/stable/>`__, emscripten-forge) for
   serverless deployment with Javascript,

-  developing a native Windows port

   - passagemath 10.6.1 (July 2025) published the first pip-installable wheel packages for native Windows on x86_64,
   - passagemath packages became available in the `MSYS2 software
     distribution <https://packages.msys2.org/search?t=pkg&q=passagemath>`__
     in November 2025.

Moreover, the passagemath project:

-  provides a stable, frequently updated version of the Sage distribution,
-  integrates additional mathematical software, notably Macaulay2, a full set of GAP packages,
   and the Combinatorial Matrix Recognition library,
-  curates a library of Sage user packages.

`Full documentation <https://passagemath.org/docs/latest/html/en/index.html>`__ is
available online.

passagemath attempts to support and provides binary wheels suitable for
all major Linux distributions and recent versions of macOS.

Binary wheels for native Windows (x86_64, ARM) are available for a subset of
the passagemath distributions. Use of the full functionality of passagemath
on Windows currently requires the use of Windows Subsystem for Linux (WSL)
or virtualization.

The supported Python versions in the passagemath-10.8.x series are 3.11.x-3.14.x;
the passagemath-11.x series is adding support for Python 3.15.


About this pip-installable distribution package
-----------------------------------------------

This pip-installable package ``passagemath-primesieve-primecount`` provides a
Cython interface to the `primesieve <https://github.com/kimwalisch/primesieve>`__
and `primecount <https://github.com/kimwalisch/primecount>`__ C++ libraries.

It vendors a copy of
`primecountpy <https://pypi.org/project/primecountpy/>`_.


What is included
----------------

* the `primecount.primecount <https://pypi.org/project/primecountpy/>`__ module

* the `sage.libs.primesieve <https://passagemath.org/docs/latest/html/en/reference/libs/sage/libs/primesieve.html>`__ module

* see https://github.com/passagemath/passagemath/blob/main/pkgs/sagemath-primesieve-primecount/MANIFEST.in

* the binary wheels on PyPI ship prebuilt copies of the ``primesieve`` and
  ``primecount`` libraries.


Examples
--------

Using the ``primecountpy`` Python interface::

    $ pipx run --spec "passagemath-primesieve-primecount" python3
    >>> from primecountpy.primecount import prime_pi, nth_prime, phi
    >>> prime_pi(1000)
    168
    >>> nth_prime(168)
    997
    >>> phi(1000, 3)
    266

Using the ``sage.libs.primesieve`` interface::

    $ pipx run --spec "passagemath-primesieve-primecount[test]" sage
    ...
    sage: from sage.libs.primesieve import prime_range
    sage: prime_range(20)
    [2, 3, 5, 7, 11, 13, 17, 19]
    sage: prime_range(10, 30)
    [11, 13, 17, 19, 23, 29]

JupyterLite demo
----------------

.. image:: https://jupyterlite.rtfd.io/en/latest/_static/badge.svg
   :target: http://passagemath.org/passagemath-jupyterlite-demo/notebooks/?path=passagemath-primesieve-primecount.ipynb
   :alt: Try it live in JupyterLite

Try the `passagemath-primesieve-primecount demo notebook <https://github.com/passagemath/passagemath-jupyterlite-demo/blob/main/content/passagemath-primesieve-primecount.ipynb>`_ in your browser in the `passagemath JupyterLite demo <http://passagemath.org/passagemath-jupyterlite-demo/>`_.
