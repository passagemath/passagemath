import sys


def compiler_directives(profile: bool):
    """
    Return a list of Cython directives used for compilation.
    """
    return dict(
        # Do not generate __reduce__ methods
        auto_pickle=False,
        # Do not create __test__ dictionary automatically from docstrings
        autotestdict=False,
        # When enabled, functions will be bound to an instance when looked up as a
        # class attribute (hence the name) and will emulate the attributes of
        # Python functions, including introspections like argument names and
        # annotations
        binding=True,
        c_api_binop_methods=True,
        # Do not check for division by 0 (this is about 35% quicker than with check)
        cdivision=True,
        cpow=True,
        # Embed a textual copy of the call signature in the docstring (to support tools like IPython)
        embedsignature=True,
        fast_getattr=True,
        # Use Python 3 (including source code semantics) for module compilation
        language_level="3",
        legacy_implicit_noexcept=True,
        # Enable support for late includes (make declarations in Cython code available to C include files)
        preliminary_late_includes_cy28=True,
        # Add hooks for Python profilers into the compiled C code
        profile=profile,
    )


def set_embed_pos_in_docstring(parallel=False):
    r"""
    Enable Cython's ``embed_pos_in_docstring`` option.

    With this option, Cython prefixes the docstring of every compiled
    function with ``File: <filename> (starting at line <n>)``.  Sage's
    introspection functions (``sage.misc.sageinspect.sage_getsource``,
    ``sage_getdef``, and the documentation build) rely on this prefix to
    locate the source code of Cython-compiled objects.

    Unlike the settings in :func:`compiler_directives`, this is not a
    compiler directive but a module-level variable of
    ``Cython.Compiler.Options``.

    INPUT:

    - ``parallel`` -- boolean (default: ``False``); whether the sources are
      going to be compiled by a parallel ``cythonize`` call (``nthreads >
      1``).  In this case, the option has to reach the compilation workers
      as well; see :func:`_inherit_cython_options`.
    """
    import Cython.Compiler.Options
    Cython.Compiler.Options.embed_pos_in_docstring = True
    if parallel:
        _inherit_cython_options()


def _inherit_cython_options():
    r"""
    Make the module-level Cython options reach the compilation workers.

    A parallel ``cythonize`` call compiles the sources in the worker
    processes of a ``concurrent.futures.ProcessPoolExecutor``; the workers
    see the module state of the parent process only if the ``fork`` start
    method is used.  With the ``spawn`` and ``forkserver`` start methods
    (that of macOS and Windows, and, since Python 3.14, also that of the
    other POSIX systems -- see
    https://docs.python.org/3/whatsnew/3.14.html), the worker processes
    inherit nothing, so the setting made in
    :func:`set_embed_pos_in_docstring` is lost and no compiled function
    carries the ``File: ... (starting at line ...)`` prefix in its
    docstring.  Request the ``fork`` start method.

    On platforms on which ``fork`` is not available (Windows), the option
    cannot be inherited by the workers; this has always been the case there.
    """
    import multiprocessing
    if 'fork' not in multiprocessing.get_all_start_methods():
        return
    if multiprocessing.get_start_method(allow_none=True) != 'fork':
        multiprocessing.set_start_method('fork', force=True)


def compile_time_env_variables():
    """
    Return a list of environmental variables used for compilation.
    """
    return dict(
        PY_PLATFORM=sys.platform,
        # The following two constants are here only for backwards compatibility of user packages
        PY_VERSION_HEX=sys.hexversion,
        PY_MAJOR_VERSION=sys.version_info[0]
    )
