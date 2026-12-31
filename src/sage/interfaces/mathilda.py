# sage_setup: distribution = sagemath-mathilda
# delvewheel: patch
r"""
Interface to the Mathilda computer algebra system

Mathilda runs *inside* the Sage process: :mod:`sage.libs.mathilda` links its C
API (``mathilda_ffi.h``) directly, so this interface is closer to
:mod:`sage.interfaces.polymake` — which calls JuPyMake functions — than to
:class:`sage.interfaces.mathematica.Mathematica`, which drives an external
process through ``Expect``.  Nothing is started, nothing can time out, and the
kernel is a singleton per process, so definitions made through one handle are
visible through every other.

EXPECTATIONS:

- Expression syntax is Mathematica's: ``f[x]`` for application, ``{a, b}`` for
  lists, 1-based ``[[i]]`` for parts.
- Results come back as Mathilda's output text.  :meth:`MathildaElement._sage_` translates the simple forms (numbers, lists and
  arithmetic) back into Sage objects; it does not translate general symbols.

EXAMPLES::

    sage: from sage.interfaces.mathilda import mathilda
    sage: mathilda('FactorInteger[360]')
    {{2, 3}, {3, 2}, {5, 1}}
    sage: mathilda(1/3)
    1/3
    sage: x = var('x')
    sage: e = mathilda('Expand[(x - 1)^3]')
    sage: e
    -1 + 3 x - 3 x^2 + x^3
    sage: e.sage()
    x^3 - 3*x^2 + 3*x - 1
    sage: latex(e)
    -1+3\,x-3\,x^{2}+x^{3}

Elements are live handles on the kernel: each one names a kernel variable, so
arithmetic goes back through Mathilda.  Indexing and length are sent to the
kernel too (1-based, like Mathematica)::

    sage: L = mathilda('FactorInteger[100]')
    sage: L
    {{2, 2}, {5, 2}}
    sage: L[1]
    {2, 2}
    sage: L[1][1]
    2
    sage: len(L)
    2

Called functions are built as text and evaluated in the same kernel::

    sage: mathilda.Sin('Pi/6')
    1/2
    sage: mathilda.Expand('(x + 1)^2')
    1 + 2 x + x^2
    sage: mathilda.Factor('x^4 - 1')
    (-1 + x) (1 + x) (1 + x^2)

Argument groups are Mathilda lists, not parenthesised tuples — an argument is
bound to a fresh kernel variable before the call is made, so it has to be
something Mathilda can assign::

    sage: mathilda.Integrate('x^2', 'x')
    1/3 x^3
    sage: mathilda.Integrate('Exp[-x^2]', '{x, -Infinity, Infinity}')
    Sqrt[Pi]

Assignment and clearing go through the interface::

    sage: mathilda.set('u', '2*x + 1')
    sage: mathilda.get('u')
    '1 + 2 x'
    sage: mathilda.clear('u')
    sage: mathilda.get('u')
    'u'

Sage's constants are sent in the name Mathilda uses for them, and the ones
Mathilda leaves symbolic come back as the same Sage constant::

    sage: from sage.symbolic.constants import euler_gamma, golden_ratio
    sage: mathilda(pi)
    Pi
    sage: mathilda(golden_ratio)
    GoldenRatio
    sage: mathilda(euler_gamma).sage()
    euler_gamma

The kernel is shared with :mod:`sage.libs.mathilda`, so both spellings address
the same state::

    sage: from sage.libs.mathilda import mathilda as kernel
    sage: kernel().eval('v = 11')
    '11'
    sage: mathilda('v + 1')
    12

Errors are reported the way the FFI reports them::

    sage: mathilda.eval('1+')
    Traceback (most recent call last):
    ...
    MathildaError: Parse error: 1+
"""

import os
import re

from sage.interfaces.interface import (Interface, InterfaceElement,
                                       InterfaceFunction,
                                       InterfaceFunctionElement)
from sage.interfaces.tab_completion import ExtraTabCompletion
from sage.misc.sage_eval import sage_eval

#: Names Mathilda prints as function applications that Sage spells differently.
_FUNCTION_NAMES = {
    'Sqrt': 'sqrt', 'Abs': 'abs', 'Exp': 'exp', 'Log': 'log',
    'Sin': 'sin', 'Cos': 'cos', 'Tan': 'tan', 'Cot': 'cot',
    'Sec': 'sec', 'Csc': 'csc',
    'ArcSin': 'asin', 'ArcCos': 'acos', 'ArcTan': 'atan',
    'Sinh': 'sinh', 'Cosh': 'cosh', 'Tanh': 'tanh',
    'ArcSinh': 'asinh', 'ArcCosh': 'acosh', 'ArcTanh': 'atanh',
    'Factorial': 'factorial', 'Binomial': 'binomial', 'Fibonacci': 'fibonacci',
    'GCD': 'gcd', 'LCM': 'lcm', 'Mod': 'mod',
    'DiracDelta': 'dirac_delta', 'HeavisideTheta': 'heaviside',
    'HypergeometricPFQ': 'hypergeometric',
    'Sum': '_mathilda_sum', 'Product': '_mathilda_product',
}

#: Constants whose Sage spelling differs from Mathilda's.
_CONSTANTS = {'E': 'e', 'Pi': 'pi', 'I': 'I', 'Infinity': 'oo',
              'True': 'True', 'False': 'False',
              # Constants that Mathilda leaves symbolic: the name it echoes
              # comes back as the Sage constant of that name.
              'NaN': 'NaN', 'GoldenRatio': 'golden_ratio',
              'EulerGamma': 'euler_gamma', 'Catalan': 'catalan',
              'Glaisher': 'glaisher', 'Khinchin': 'khinchin',
              'TwinPrime': 'twinprime', 'Mertens': 'mertens'}

#: Sage's generic assumptions that name a domain Mathilda knows; the features
#: a domain does not capture are left out.  An even or odd integer is an
#: integer, which is as much of the parity as a domain can carry.
_ASSUMPTION_DOMAINS = {'integer': 'Integers', 'rational': 'Rationals',
                       'real': 'Reals', 'complex': 'Complexes',
                       'even': 'Integers', 'odd': 'Integers'}

_NUMBER = re.compile(r'[0-9]+(?:\.[0-9]*)?(?:[eE][-+]?[0-9]+)?'
                     r'|\.[0-9]+(?:[eE][-+]?[0-9]+)?')


def _registered_function_names():
    r"""
    Return the functions registered for Mathilda through
    :func:`sage.symbolic.expression.register_symbol`, keyed by the name that
    :func:`_to_sage` emits for them.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _registered_function_names
        sage: isinstance(_registered_function_names(), dict)
        True

    Names registered with :func:`sage.symbolic.expression.register_symbol` show
    up under the lower-cased name that :func:`_to_sage` emits::

        sage: from sage.symbolic.expression import register_symbol
        sage: _ = register_symbol(lambda t: t + 1, dict(mathilda='SomeOtherName'))
        sage: _registered_function_names()['someothername'](2)
        3
    """
    try:
        from sage.symbolic.expression import symbol_table
    except ImportError:
        return {}
    return {name.lower(): function
            for (name, _arity), function in symbol_table.get('mathilda', {}).items()}


_DERIVATIVE = re.compile(
    r'Derivative\[([0-9]+(?:\s*,\s*[0-9]+)*)\]\[([A-Za-z$][A-Za-z0-9$]*)\]'
    r'\[([^()\[\]]+)\]')


def _expand_derivative(match):
    r"""
    Rewrite :mathilda:`Derivative[n, m][F][x, y] <calculus/Derivative>` as
    ``diff[f[x, y], x, n, y, m]`` for the main loop of :func:`_to_sage`.
    """
    orders = [int(order) for order in match.group(1).split(',')]
    arguments = [arg.strip() for arg in match.group(3).split(',')]
    if len(orders) != len(arguments):
        return match.group(0)
    name = match.group(2).lower()
    return ('_mathilda_derivative[{%s}, %s, %s]'
            % (', '.join(str(order) for order in orders),
               name, ', '.join(arguments)))


def _to_sage(expr):
    r"""
    Translate Mathilda output into Sage input, as far as the simple forms go.

    Handles the four differences that matter for machine-generated output:
    ``{...}`` becomes a list, ``f[...]`` becomes ``f(...)``, ``^`` becomes
    ``**``, and implicit multiplication is made explicit.  Function names are
    mapped through a short table and otherwise lower-cased
    (:mathilda:`Factor <algebra/Factor>` is not in the table, so it would
    become ``factor``).

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _to_sage
        sage: _to_sage('{{2, 3}, {3, 2}}')
        '[[2, 3], [3, 2]]'
        sage: _to_sage('-1 + 3 x - 3 x^2 + x^3')
        '-1+3*x-3*x**2+x**3'
        sage: _to_sage('Sqrt[Pi]')
        'sqrt(pi)'
        sage: _to_sage('E^x')
        'e**x'
        sage: _to_sage('HypergeometricPFQ[{1, 1}, {3}, 1/2]')
        'hypergeometric([1, 1], [3], 1/2)'
        sage: _to_sage('1e+80')
        '1e+80'

    Quoted strings are left alone::

        sage: _to_sage('"a b"')
        '"a b"'

    Derivative operators that Mathilda did not evaluate are rewritten as calls
    of :func:`_mathilda_derivative`::

        sage: _to_sage('Derivative[1, 0][F][x, y]')
        '_mathilda_derivative([1, 0], f, x, y)'
    """
    expr = _DERIVATIVE.sub(_expand_derivative, expr)
    out = []
    closers = []
    prev_atom = False
    i, n = 0, len(expr)
    while i < n:
        c = expr[i]
        if c.isspace():
            i += 1
            continue
        if c == '"':
            j = i + 1
            while j < n and expr[j] != '"':
                j += 2 if expr[j] == '\\' else 1
            j = min(j + 1, n)
            if prev_atom:
                out.append('*')
            out.append(expr[i:j])
            prev_atom = True
            i = j
            continue
        if c.isdigit() or (c == '.' and i + 1 < n and expr[i + 1].isdigit()):
            match = _NUMBER.match(expr, i)
            if prev_atom:
                out.append('*')
            out.append(match.group())
            prev_atom = True
            i = match.end()
            continue
        if c.isalpha() or c in ('$', '_'):
            j = i
            while j < n and (expr[j].isalnum() or expr[j] in ('$', '_')):
                j += 1
            name = expr[i:j]
            if j < n and expr[j] == '[':
                if prev_atom:
                    out.append('*')
                out.append(_FUNCTION_NAMES.get(name, name.lower()))
                out.append('(')
                closers.append(')')
                prev_atom = False
                i = j + 1
                continue
            if prev_atom:
                out.append('*')
            out.append(_CONSTANTS.get(name, name))
            prev_atom = True
            i = j
            continue
        if c == '{':
            if prev_atom:
                out.append('*')
            out.append('[')
            closers.append(']')
            prev_atom = False
            i += 1
            continue
        if c in '([':
            if prev_atom:
                out.append('*')
            out.append('(')
            closers.append(')')
            prev_atom = False
            i += 1
            continue
        if c in ')]}':
            out.append(closers.pop() if closers else c)
            prev_atom = True
            i += 1
            continue
        if c == '^':
            out.append('**')
            prev_atom = False
            i += 1
            continue
        if c == ',':
            out.append(', ')
            prev_atom = False
            i += 1
            continue
        out.append(c)
        prev_atom = False
        i += 1
    return ''.join(out)


def _mathilda_derivative(orders, function, *arguments):
    r"""
    Return the derivative of ``function`` with ``orders`` at ``arguments``.

    This is the Python function :func:`_to_sage` emits for the derivative
    operators that Mathilda did not evaluate, such as
    :mathilda:`Derivative[1, 0][F][x, y] <calculus/Derivative>`.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _mathilda_derivative
        sage: x, y = var('x, y')
        sage: F = function('F')
        sage: _mathilda_derivative([1, 0], F, x, y)
        diff(F(x, y), x)
        sage: _mathilda_derivative([1, 0], F, 2, 3)
        D[0](F)(2, 3)
    """
    from sage.symbolic.operators import D
    indices = []
    for index, order in enumerate(orders):
        indices.extend([index] * int(order))
    if not indices:
        return function(*arguments)
    return D[tuple(indices)](function)(*arguments)


def _mathilda_sum(expression, *args):
    r"""
    Return :mathilda:`Sum[expr, {v, a, b}] <calculus/Sum>` as Sage's formal
    sum.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda
        sage: m, n = var('m, n')
        sage: mathilda('Sum[Sin[m], {m, 1, n}]').sage(locals={'m': m, 'n': n})
        sum(sin(m), m, 1, n)
    """
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        args = tuple(args[0])
    if len(args) != 3:
        raise TypeError("Sum expects an iterator {v, a, b}")
    from sage.functions.other import symbolic_sum
    return symbolic_sum(expression, *args, hold=True)


def _mathilda_product(expression, *args):
    r"""
    Return :mathilda:`Product[expr, {v, a, b}] <calculus/Product>` as Sage's
    formal product.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda
        sage: m, n = var('m, n')
        sage: mathilda('Product[Sin[m], {m, 1, n}]').sage(locals={'m': m, 'n': n})
        product(sin(m), m, 1, n)
    """
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        args = tuple(args[0])
    if len(args) != 3:
        raise TypeError("Product expects an iterator {v, a, b}")
    from sage.functions.other import symbolic_product
    return symbolic_product(expression, *args, hold=True)


def mathilda_bound_functions(*expressions):
    r"""
    Return the generic symbolic functions of ``expressions`` for converting
    a Mathilda result.

    :func:`_to_sage` writes a function application as the lower-cased function
    name.  Passing the dictionary returned here as ``locals`` to
    :meth:`~sage.interfaces.mathilda.MathildaElement._sage_` restores custom
    symbolic functions such as ``G(x, y)``.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda_bound_functions
        sage: G = function('G')
        sage: x, y = var('x, y')
        sage: bound = mathilda_bound_functions(G(x, y) + sin(x))
        sage: sorted(bound)
        ['g', 'sin']
        sage: bound['g'](x, y)
        G(x, y)
        sage: bound['sin'](x)
        sin(x)
    """
    from sage.symbolic.function import Function

    bound = {}

    def collect(expression):
        try:
            operands = expression.operands()
        except AttributeError:
            return
        operator = expression.operator()
        function = getattr(operator, 'function', operator)
        if function is not operator:
            function = function()
        if isinstance(function, Function):
            bound[str(function).lower()] = function
        for operand in operands:
            collect(operand)

    for expression in expressions:
        collect(expression)
    return bound


def _mathilda_hide_trig(expression):
    r"""
    Replace trigonometric and hyperbolic functions by generic holders.

    Mathilda rewrites quotients of trigonometric functions as soon as it
    parses them (for example ``sin(x)/cos(x)`` becomes ``tan(x)``), whereas
    Maxima's rational and radical simplifiers leave them alone.  The
    functions are replaced by distinct generic functions while Mathilda
    works on the expression and restored by :func:`_mathilda_restore_trig`.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import (_mathilda_hide_trig,
        ....:                                        _mathilda_restore_trig)
        sage: x = var('x')
        sage: e, holders, w = _mathilda_hide_trig(sin(x) + cos(x))
        sage: e
        mdrcos(x) + mdrsin(x)
        sage: _mathilda_restore_trig(e, holders, w)
        cos(x) + sin(x)
    """
    from sage.functions.hyperbolic import cosh, sinh, tanh
    from sage.functions.trig import cos, cot, csc, sec, sin, tan
    from sage.symbolic.function_factory import function as symbolic_function
    from sage.symbolic.ring import SR

    w = SR.wild()
    holders = []
    for name, function in (('mdrsin', sin), ('mdrcos', cos),
                           ('mdrtan', tan), ('mdrcot', cot),
                           ('mdrsec', sec), ('mdrcsc', csc),
                           ('mdrsinh', sinh), ('mdrcosh', cosh),
                           ('mdrtanh', tanh)):
        holder = symbolic_function(name)
        holders.append((holder, function))
        expression = expression.subs({function(w): holder(w)})
    return expression, holders, w


def _mathilda_restore_trig(expression, holders, w):
    r"""
    Restore the trigonometric functions hidden by :func:`_mathilda_hide_trig`.
    """
    for holder, function in reversed(holders):
        expression = expression.subs({holder(w): function(w)})
    return expression


def _mathilda_is_power(expression):
    r"""
    Return whether ``expression`` is a power.
    """
    return getattr(expression.operator(), '__name__', '') == 'pow'


def _same_expression(first, second):
    r"""
    Return whether ``first`` and ``second`` are structurally equal.

    Unlike ``==`` on symbolic expressions, this does not build a symbolic
    relation, whose truth value would call the symbolic relation checker.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _same_expression
        sage: x, y = var('x, y')
        sage: _same_expression(x + y, x + y)
        True
        sage: _same_expression(x + y, y + x + 1)
        False
    """
    from sage.symbolic.expression import Expression
    if first is second:
        return True
    if isinstance(first, Expression) and isinstance(second, Expression):
        return bool(first.is_trivially_equal(second))
    return first == second


def _same_tuple(first, second):
    r"""
    Return whether two tuples of expressions are structurally equal.
    """
    return (len(first) == len(second)
            and all(_same_expression(a, b) for a, b in zip(first, second)))


def _is_one(expression):
    r"""
    Return whether ``expression`` is the constant one.
    """
    from sage.symbolic.expression import Expression
    from sage.symbolic.ring import SR
    if isinstance(expression, Expression):
        return bool(expression.is_trivially_equal(SR.one()))
    return expression == 1


def _replace_exact(expression, replacements):
    r"""
    Replace exact subexpressions by their entries in ``replacements``.

    ``replacements`` is a list of ``(old, new)`` pairs; comparisons are
    structural.
    """
    from sage.symbolic.expression import Expression
    for old, new in replacements:
        if _same_expression(expression, old):
            return new
    if not isinstance(expression, Expression):
        return expression
    try:
        operands = expression.operands()
    except AttributeError:
        return expression
    if not operands:
        return expression
    operator = expression.operator()
    new_operands = tuple(_replace_exact(op, replacements) for op in operands)
    if _same_tuple(new_operands, operands):
        return expression
    try:
        return operator(*new_operands)
    except Exception:
        return expression


def _mathilda_cre_atoms(expression):
    r"""
    Return the atoms of ``expression`` in the sense of Maxima's canonical
    rational expressions.

    Atoms are symbols, symbolic constants, function applications and
    non-integer powers that involve an atom.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _mathilda_cre_atoms
        sage: x, y = var('x, y')
        sage: sorted(str(a) for a in _mathilda_cre_atoms(x^2*sin(x*y) + pi))
        ['pi', 'sin(x*y)', 'x']
    """
    from sage.symbolic.expression import Expression
    from sage.symbolic.function import Function

    atoms = []

    def add(atom):
        for other in atoms:
            if _same_expression(other, atom):
                return
        atoms.append(atom)

    def walk(e):
        if not isinstance(e, Expression):
            return
        if e.is_relational() or e.is_numeric():
            return
        operator = e.operator()
        if (operator is None or isinstance(operator, Function)
                or hasattr(operator, 'function')):
            add(e)
            return
        if _mathilda_is_power(e):
            base, exponent = e.operands()
            n = len(atoms)
            walk(base)
            if (isinstance(exponent, Expression)
                    and not exponent.is_numeric()):
                walk(exponent)
            if len(atoms) == n:
                return
            if (not isinstance(exponent, Expression)
                    or not exponent.is_numeric() or not exponent.is_integer()):
                del atoms[n:]
                add(e)
            return
        for operand in e.operands():
            walk(operand)

    walk(expression)
    return atoms


def _mathilda_cre_atom_key(atom):
    r"""
    Return the sort key of an atom, in the order of Maxima's variables.

    A function application ranks directly above the highest atom of its
    arguments; non-integer powers rank above all symbols, and exponentials
    below them.
    """
    from sage.functions.log import exp as exp_function
    from sage.symbolic.function import Function

    operator = atom.operator()
    if isinstance(operator, Function) or hasattr(operator, 'function'):
        if operator is exp_function:
            return ('', '!exp', str(atom))
        key = ('', '')
        for argument in atom.operands():
            for inner in _mathilda_cre_atoms(argument):
                inner_key = _mathilda_cre_atom_key(inner)
                if inner_key > key:
                    key = inner_key
        return key + ('~', str(atom))
    if _mathilda_is_power(atom):
        return ('\x7f', str(atom))
    return (str(atom),)


def _mathilda_cre_numeric_part(coefficient):
    r"""
    Return the constant factor of ``coefficient``, or ``None``.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _mathilda_cre_numeric_part
        sage: x = var('x')
        sage: _mathilda_cre_numeric_part(3*x)
        3
        sage: _mathilda_cre_numeric_part(pi*x) is None
        True
    """
    from sage.symbolic.expression import Expression
    if not isinstance(coefficient, Expression):
        return None
    if not _mathilda_cre_atoms(coefficient):
        return coefficient
    from sage.symbolic.operators import mul_vararg
    if coefficient.operator() is mul_vararg:
        numeric = [factor for factor in coefficient.operands()
                   if not _mathilda_cre_atoms(factor)]
        if not numeric:
            return None
        product = numeric[0]
        for factor in numeric[1:]:
            product = product * factor
        return product
    return None


def _mathilda_cre_split_term(term, atom):
    r"""
    Return the power of ``atom`` in ``term`` and the remaining coefficient.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _mathilda_cre_split_term
        sage: x, y = var('x, y')
        sage: _mathilda_cre_split_term(3*y*x^2, x)
        (2, 3*y)
    """
    from sage.symbolic.expression import Expression
    from sage.symbolic.ring import SR
    from sage.symbolic.operators import mul_vararg

    if not isinstance(term, Expression):
        return 0, term
    factors = (term.operands() if term.operator() is mul_vararg
               else (term,))
    power = 0
    rest = []
    for factor in factors:
        if _same_expression(factor, atom):
            power += 1
        elif (_mathilda_is_power(factor)
              and _same_expression(factor.operands()[0], atom)
              and factor.operands()[1].is_integer()):
            power += int(factor.operands()[1])
        else:
            rest.append(factor)
    if not rest:
        return power, SR.one()
    coefficient = rest[0]
    for factor in rest[1:]:
        coefficient = coefficient * factor
    return power, coefficient


def _mathilda_cre_poly(expression, atoms):
    r"""
    Rewrite the expanded ``expression`` as a polynomial in ``atoms``.

    The atoms are in decreasing order of Maxima's variable ordering;
    coefficients of each power of the leading atom are recursively
    decomposed in the remaining atoms, as Maxima's ``ratsimp`` prints them.
    """
    from sage.symbolic.expression import Expression
    import math
    from sage.rings.integer_ring import ZZ
    from sage.rings.rational_field import QQ
    from sage.symbolic.operators import add_vararg, mul_vararg

    if not atoms:
        return expression
    atom = atoms[0]
    rest = atoms[1:]
    terms = (expression.operands()
             if isinstance(expression, Expression)
             and expression.operator() is add_vararg
             else (expression,))
    groups = {}
    for term in terms:
        power, coefficient = _mathilda_cre_split_term(term, atom)
        groups.setdefault(power, []).append(coefficient)
    powers = sorted(groups, reverse=True)
    built = {}
    for power in powers:
        coefficients = groups[power]
        coefficient = coefficients[0]
        for other in coefficients[1:]:
            coefficient = coefficient + other
        built[power] = _mathilda_cre_poly(coefficient, rest)

    if len(powers) > 1:
        numeric = [_mathilda_cre_numeric_part(built[p]) for p in powers]
        if all(n is not None for n in numeric):
            first = numeric[0]
            try:
                QQ(first)
            except (TypeError, ValueError):
                ratios = []
                for n in numeric:
                    try:
                        ratios.append(QQ(n / first))
                    except (TypeError, ValueError):
                        ratios = None
                        break
                if ratios is not None:
                    denominator = 1
                    for ratio in ratios:
                        denominator = math.lcm(denominator,
                                               int(ratio.denominator()))
                    integers = [int(ratio * denominator) for ratio in ratios]
                    divisor = 1
                    for integer in integers:
                        divisor = math.gcd(divisor, abs(integer))
                    scale = QQ(denominator) / QQ(divisor)
                    result = None
                    for power in powers:
                        coefficient = built[power] * scale / first
                        term = (coefficient * atom**power if power
                                else coefficient)
                        result = term if result is None else result + term
                    return first / scale * result

    result = None
    for power in powers:
        coefficient = built[power]
        term = coefficient * atom**power if power else coefficient
        result = term if result is None else result + term
    return result


def _mathilda_rat_shape(expression):
    r"""
    Rewrite ``expression`` in the layout Maxima's ``ratsimp`` prints.

    Rational expressions are split into numerator and denominator, both
    are expanded, and their terms are grouped by the atoms in Maxima's
    variable ordering.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _mathilda_rat_shape
        sage: x, y, a = var('x, y, a')
        sage: _mathilda_rat_shape(a*x^2 + a*y^2 + a + x^2 + y^2)
        (a + 1)*x^2 + (a + 1)*y^2 + a
    """
    from operator import pow as _pow
    from sage.functions.other import abs_symbolic
    from sage.rings.rational import Rational
    from sage.symbolic.expression import Expression
    if not isinstance(expression, Expression):
        return expression
    if expression.is_relational():
        return expression

    one_half = Rational((1, 2))

    def shape_special(e):
        if not isinstance(e, Expression):
            return e
        try:
            operands = e.operands()
        except AttributeError:
            return e
        if not operands:
            return e
        operator = e.operator()
        if operator is _pow and len(operands) == 2:
            base, exponent = operands
            if (isinstance(exponent, Expression)
                    and exponent.is_numeric()
                    and exponent in (one_half, -one_half)
                    and isinstance(base, Expression) and base.variables()):
                return _mathilda_rat_shape(base)**exponent
        if operator is abs_symbolic and len(operands) == 1:
            argument = operands[0]
            if isinstance(argument, Expression) and argument.variables():
                return abs_symbolic(_mathilda_rat_shape(argument))
        new_operands = tuple(shape_special(op) for op in operands)
        if not _same_tuple(new_operands, operands):
            try:
                return operator(*new_operands)
            except Exception:
                return e
        return e

    def layout(polynomial):
        if isinstance(polynomial, Expression):
            polynomial = _safe_expand(polynomial)
            polynomial = shape_special(polynomial)
            atoms = _mathilda_cre_atoms(polynomial)
            atoms.sort(key=_mathilda_cre_atom_key, reverse=True)
            return _mathilda_cre_poly(polynomial, atoms)
        return polynomial

    numerator = layout(expression.numerator())
    denominator = layout(expression.denominator())
    if _is_one(denominator):
        return numerator
    return numerator / denominator


def _mathilda_command(expression, command):
    r"""
    Run the Mathilda ``command`` on ``expression`` and convert the result.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _mathilda_command
        sage: x, y = var('x, y')
        sage: _mathilda_command(x^2 - y^2, "Factor[%s]")                             # needs sage.libs.mathilda
        (x + y)*(x - y)
    """
    code = command % expression._mathilda_init_()
    result = mathilda("Quiet[%s]" % code)
    bound = {str(v): v for v in expression.variables()}
    bound.update(mathilda_bound_functions(expression))
    return expression.parent()(result.sage(locals=bound))


def _safe_expand(expression):
    r"""
    Expand products of sums in ``expression`` without touching the
    arguments of symbolic functions or square roots.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import _safe_expand
        sage: x, y = var('x, y')
        sage: _safe_expand((x + 1)*(sin(x*y) + 1))
        x*sin(x*y) + x + sin(x*y) + 1
        sage: _safe_expand(sin((x^2 + y^2)/(x^2 + y^2 + 1)))
        sin((x^2 + y^2)/(x^2 + y^2 + 1))
    """
    from sage.functions.other import abs_symbolic
    from sage.symbolic.expression import Expression
    from sage.symbolic.function import Function
    from sage.symbolic.ring import SR
    from sage.symbolic.function import Function

    if not isinstance(expression, Expression):
        return expression
    if expression.is_relational():
        return expression
    atoms = []

    def collect(e):
        if not isinstance(e, Expression) or e.is_numeric():
            return
        try:
            operands = e.operands()
        except AttributeError:
            return
        if not operands:
            return
        operator = e.operator()
        if (isinstance(operator, Function)
                or hasattr(operator, 'function')
                or operator is abs_symbolic):
            atoms.append(e)
            return
        if _mathilda_is_power(e) and len(operands) == 2:
            base, exponent = operands
            if not isinstance(exponent, Expression) or not exponent.is_integer():
                atoms.append(e)
                return
        for operand in operands:
            collect(operand)

    collect(expression)
    unique = []
    for atom in atoms:
        if all(not _same_expression(atom, other) for other in unique):
            unique.append(atom)
    replacements = [(atom, SR.symbol('_safe_expand_%d' % index))
                    for index, atom in enumerate(unique)]
    expanded = _replace_exact(expression, replacements).expand()
    return _replace_exact(expanded, [(symbol, atom)
                                      for atom, symbol in replacements])



def mathilda_radcan(expression):
    r"""
    Return the canonical radical form of ``expression`` computed by Mathilda.

    This implements the same canonicalization as Maxima's ``radcan`` for
    rational powers, products and quotients of radicals, logarithms and
    exponentials: radicands are factored, rational powers are combined by a
    common exponent, logarithms are expanded and rational representations are
    cancelled.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda_radcan
        sage: x, y = var('x, y')
        sage: mathilda_radcan(log(x*y))
        log(x) + log(y)
        sage: mathilda_radcan(sqrt(x^2 - 2*x + 1))
        x - 1
        sage: mathilda_radcan(x^(1/2)*x^(1/3))
        x^(5/6)
        sage: mathilda_radcan((e^x - 1)/(1 + e^(x/2)))
        e^(1/2*x) - 1
        sage: mathilda_radcan(sqrt(x^4 + 2*x^2*y^2 + y^4))
        x^2 + y^2
        sage: mathilda_radcan(sin(x)/cos(x))
        sin(x)/cos(x)
        sage: a, b = var('a b', domain='real')
        sage: mathilda_radcan(abs(a + I*b)^2)
        a^2 + b^2
    """
    from sage.rings.rational_field import QQ
    from sage.symbolic.expression import Expression
    from sage.symbolic.operators import mul_vararg
    from sage.symbolic.ring import SR

    if not isinstance(expression, Expression) or expression.is_relational():
        return expression

    expression, holders, w = _mathilda_hide_trig(expression)

    def run(e, command):
        init = e._mathilda_init_()
        code = command % ((init,) * command.count('%s'))
        result = mathilda("Quiet[%s]" % code)
        bound = {str(v): v for v in e.variables()}
        bound.update(mathilda_bound_functions(e))
        return e.parent()(result.sage(locals=bound))

    def same(a, b):
        if a is b:
            return True
        if isinstance(a, Expression) and isinstance(b, Expression):
            return bool(a.is_trivially_equal(b))
        return a == b

    def same_tuple(a, b):
        return (len(a) == len(b)
                and all(same(first, second)
                        for first, second in zip(a, b)))

    def is_power(e):
        return getattr(e.operator(), '__name__', '') == 'pow'

    def is_half(e):
        return (isinstance(e, Expression) and e.is_numeric()
                and bool(e.is_trivially_equal(SR(QQ(1)/2))))

    def rationalize_denominator(e):
        numerator = e.numerator()
        denominator = e.denominator()
        if not isinstance(denominator, Expression):
            return e
        factors = (denominator.operands()
                   if denominator.operator() is mul_vararg
                   else (denominator,))
        square_roots = []
        for factor in factors:
            if (isinstance(factor, Expression) and is_power(factor)
                    and len(factor.operands()) == 2):
                base, exponent = factor.operands()
                if (is_half(exponent) and isinstance(base, Expression)
                        and base.variables()):
                    square_roots.append((factor, base))
        if len(square_roots) == 1:
            atom, base = square_roots[0]
            numerator = numerator * atom
            denominator = denominator.subs({atom: base}).expand()
            return numerator / denominator
        return e

    def rewrite(e):
        if not isinstance(e, Expression):
            return e
        try:
            operands = e.operands()
        except AttributeError:
            return e
        if not operands:
            return e
        operator = e.operator()
        if is_power(e) and len(operands) == 2:
            base, exponent = operands
            if (isinstance(exponent, Expression) and exponent.is_numeric()
                    and not exponent.is_integer()
                    and isinstance(base, Expression)
                    and base.variables() and base.operands()):
                base = run(base, "Factor[Together[%s]]")
            return base**exponent
        new_operands = tuple(rewrite(op) for op in operands)
        if not same_tuple(new_operands, operands):
            try:
                return operator(*new_operands)
            except Exception:
                return e
        return e

    expression = rewrite(expression)
    expression = run(expression, "ReplaceAll[%s, Log[mRadcanArg_] :> "
                                "Log[Factor[Together[mRadcanArg]]]]")
    expression = run(expression, "ReplaceAll[%s, Log[mRadcanArg_] :> "
                                "PowerExpand[Log[mRadcanArg]]]")
    expression = run(expression, "PowerExpand[%s]")
    expression = run(expression, "ReplaceAll[%s, Abs[mRadcanArg_]^2 :> "
                                "ComplexExpand[Abs[mRadcanArg]^2]]")
    expression = rationalize_denominator(expression)
    expression = run(expression, "Together[Cancel[%s]]")
    return _mathilda_restore_trig(expression, holders, w)


def mathilda_simplify_rational(expression, algorithm='full', map=False):
    r"""
    Simplify the rational expression ``expression`` with Mathilda.

    INPUT:

    - ``expression`` -- a Sage symbolic expression

    - ``algorithm`` -- (default: ``'full'``) the rational simplification
      strategy, one of ``'full'``, ``'simple'`` and ``'noexpand'``, matching
      Maxima's ``fullratsimp``, ``ratsimp`` and ``xthru``

    - ``map`` -- (default: ``False``); if ``True``, simplify the operands of
      the top-level expression separately instead of combining them

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda_simplify_rational
        sage: x, y = var('x, y')
        sage: mathilda_simplify_rational(sin(x/(x^2 + x)))
        sin(1/(x + 1))
        sage: f = 1/(x + 1) + x/(x + 2)^2
        sage: mathilda_simplify_rational(f)
        (2*x^2 + 5*x + 4)/(x^3 + 5*x^2 + 8*x + 4)
        sage: mathilda_simplify_rational(f, algorithm='noexpand')
        ((x + 2)^2 + (x + 1)*x)/((x + 2)^2*(x + 1))
        sage: mathilda_simplify_rational(f, map=True)
        x/(x^2 + 4*x + 4) + 1/(x + 1)
        sage: g = ((x - 1)^(3/2) - (x + 1)*sqrt(x - 1))/sqrt((x - 1)*(x + 1))
        sage: mathilda_simplify_rational(g)
        -2*sqrt(x - 1)/sqrt(x^2 - 1)
        sage: mathilda_simplify_rational((x^(y/2) + 1)^2*(x^(y/2) - 1)^2/(x^y - 1))
        x^y - 1
    """
    from sage.symbolic.expression import Expression
    from sage.symbolic.operators import add_vararg, mul_vararg
    from sage.symbolic.ring import SR

    if algorithm not in ('full', 'simple', 'noexpand'):
        raise NotImplementedError(
            "unknown algorithm, see the help for available algorithms")
    if not isinstance(expression, Expression) or expression.is_relational():
        return expression

    expression, holders, w = _mathilda_hide_trig(expression)

    def run(e, command):
        init = e._mathilda_init_()
        code = command % ((init,) * command.count('%s'))
        result = mathilda("Quiet[%s]" % code)
        bound = {str(v): v for v in e.variables()}
        bound.update(mathilda_bound_functions(e))
        return e.parent()(result.sage(locals=bound))

    def same(a, b):
        if a is b:
            return True
        if isinstance(a, Expression) and isinstance(b, Expression):
            return bool(a.is_trivially_equal(b))
        return a == b

    def same_tuple(a, b):
        return (len(a) == len(b)
                and all(same(first, second)
                        for first, second in zip(a, b)))

    def is_pow(e):
        return getattr(e.operator(), '__name__', '') == 'pow'

    def is_one(e):
        if isinstance(e, Expression):
            return bool(e.is_trivially_equal(SR.one()))
        return e == 1

    def split_factors(e):
        r"""
        Return the numerator and denominator of ``e`` as products.
        """
        if not isinstance(e, Expression) or e.is_relational():
            return e, SR.one()
        operator = e.operator()
        if operator is mul_vararg:
            numerators = []
            denominators = []
            for factor in e.operands():
                num, den = split_factors(factor)
                numerators.append(num)
                denominators.append(den)
            numerator = None
            for num in numerators:
                if not is_one(num):
                    numerator = num if numerator is None else numerator * num
            denominator = None
            for den in denominators:
                if not is_one(den):
                    denominator = den if denominator is None else denominator * den
            return (numerator if numerator is not None else SR.one(),
                    denominator if denominator is not None else SR.one())
        if is_pow(e) and len(e.operands()) == 2:
            base, exponent = e.operands()
            if (isinstance(exponent, Expression) and exponent.is_numeric()
                    and exponent.is_integer() and int(exponent) < 0):
                num, den = split_factors(base)
                k = -int(exponent)
                return den**k, num**k
        return e, SR.one()

    def top_quotient_split(e):
        r"""
        Split a top-level product with negative integer powers.
        """
        if not isinstance(e, Expression) or e.operator() is not mul_vararg:
            return None
        numerators = []
        denominators = []
        for factor in e.operands():
            if is_pow(factor) and len(factor.operands()) == 2:
                base, exponent = factor.operands()
                if (isinstance(exponent, Expression) and exponent.is_numeric()
                        and exponent.is_integer() and int(exponent) < 0):
                    denominators.append(base**(-int(exponent)))
                    continue
            numerators.append(factor)
        if not denominators:
            return None
        numerator = None
        for factor in numerators:
            numerator = factor if numerator is None else numerator * factor
        denominator = None
        for factor in denominators:
            denominator = factor if denominator is None else denominator * factor
        return numerator, denominator

    def xthru_step(e):
        if not isinstance(e, Expression) or e.is_relational():
            return e
        if getattr(e.operator(), '__name__', '') != 'add_vararg':
            return e
        data = [split_factors(term) for term in e.operands()]
        common = SR.one()
        for _, den in data:
            if not is_one(den):
                try:
                    g = common.gcd(den)
                except Exception:
                    g = SR.one()
                common = common * den if is_one(g) else common * den / g
        numerator = None
        for num, den in data:
            factor = common / den if not is_one(den) else common
            term = num * factor
            numerator = term if numerator is None else numerator + term
        if is_one(common):
            return numerator
        return numerator / common

    def xthru_rec(e):
        if not isinstance(e, Expression) or e.is_relational():
            return e
        operands = e.operands()
        if not operands:
            return e
        new_operands = tuple(xthru_rec(op) for op in operands)
        if not same_tuple(new_operands, operands):
            try:
                e = e.operator()(*new_operands)
            except Exception:
                pass
        return xthru_step(e)

    def rat_step(e, algorithm):
        command = ("Expand[Factor[Numerator[Together[%s]]]]"
                   "/Expand[Denominator[Together[%s]]]")
        result = run(e, command)
        if algorithm == 'full':
            for _ in range(4):
                new_result = run(result, command)
                if same(new_result, result):
                    break
                result = new_result
        return result

    def rat_rec(e, algorithm):
        if not isinstance(e, Expression) or e.is_relational():
            return e
        operands = e.operands()
        if not operands:
            return e
        operator = e.operator()
        descend = operator is not add_vararg and operator is not mul_vararg
        if descend and is_pow(e) and len(operands) == 2:
            _, exponent = operands
            if (isinstance(exponent, Expression) and exponent.is_numeric()
                    and exponent.is_integer()):
                descend = False
        if descend:
            new_operands = tuple(rat_rec(op, algorithm) for op in operands)
            if not same_tuple(new_operands, operands):
                try:
                    e = operator(*new_operands)
                except Exception:
                    pass
        return rat_step(e, algorithm)

    if algorithm == 'noexpand':
        if map and isinstance(expression, Expression) and expression.operator() is add_vararg:
            result = expression.operator()(*tuple(
                xthru_rec(op) for op in expression.operands()))
        else:
            result = xthru_rec(expression)
        return _mathilda_restore_trig(result, holders, w)

    def finish(e):
        return _mathilda_rat_shape(e)

    if map:
        if isinstance(expression, Expression) and expression.operator() is add_vararg:
            result = expression.operator()(*tuple(
                finish(rat_rec(op, algorithm)) for op in expression.operands()))
        else:
            quotient = top_quotient_split(expression)
            if quotient is not None:
                num, den = quotient
                result = (finish(rat_rec(num, algorithm))
                          / finish(rat_rec(den, algorithm)))
            else:
                operands = expression.operands()
                if not operands:
                    result = expression
                else:
                    result = expression.operator()(*tuple(
                        finish(rat_rec(op, algorithm)) for op in operands))
    else:
        result = finish(rat_rec(expression, algorithm))
    return _mathilda_restore_trig(result, holders, w)


def mathilda_simplify(expression, command='Simplify', expand=False,
                      together=False, rewrite_tan=False):
    r"""
    Return ``expression`` simplified by Mathilda's ``command``.

    Sage's assumptions on the variables of ``expression`` are passed to
    Mathilda, and the variables and symbolic functions of the expression are
    bound when converting Mathilda's answer back to Sage.

    INPUT:

    - ``expression`` -- a Sage symbolic expression

    - ``command`` -- (default: ``'Simplify'``) the Mathilda simplifier to use,
      :mathilda:`Simplify <simplification/Simplify>` or ``'FullSimplify'``

    - ``expand`` -- (default: ``False``); if ``True``, apply
      :mathilda:`Expand <algebra/Expand>` to the simplified expression

    - ``together`` -- (default: ``False``); if ``True``, combine a rational
      expression with :mathilda:`Together <algebra/Together>` after expanding

    - ``rewrite_tan`` -- (default: ``False``); if ``True``, rewrite tangent,
      cotangent, secant, cosecant and hyperbolic tangent in terms of sine and
      cosine, as Maxima's simplification does

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda_simplify
        sage: x = var('x')
        sage: mathilda_simplify((x^2 - 1)/(x - 1))
        x + 1

    Custom symbolic functions survive the round trip::

        sage: G = function('G')
        sage: x, y = var('x, y')
        sage: mathilda_simplify(G(x, y) + G(x, y))
        2*G(x, y)

    Derivatives of generic functions also survive the round trip::

        sage: H = function('H')
        sage: mathilda_simplify(H(x, y).diff(y) + x)
        x + diff(H(x, y), y)

    Expansion and recombination::

        sage: x, y = var('x, y')
        sage: mathilda_simplify((x + y)^3, expand=True)
        x^3 + 3*x^2*y + 3*x*y^2 + y^3
        sage: mathilda_simplify((x + y)/(x^2 + y^2 + 1), expand=True, together=True)
        (x + y)/(x^2 + y^2 + 1)
    """
    from sage.interfaces.mathilda import mathilda_assumptions
    import re
    for variable in expression.variables():
        if not re.match(r'^[A-Za-z$][A-Za-z0-9$]*$', str(variable)):
            # Mathilda reads ``_`` as a pattern blank, so Sage symbols such
            # as ``_an_element`` cannot be passed as they are.
            return expression
    assumptions, assumption_variables = mathilda_assumptions(expression)
    if assumptions:
        assumptions = ", " + assumptions
    code = "%s[%s%s]" % (command, expression._mathilda_init_(), assumptions)
    if expand:
        code = "Expand[%s]" % code
    if together:
        code = "Together[%s]" % code
    result = mathilda("Quiet[%s]" % code)
    bound = {str(v): v for v in expression.variables() + assumption_variables}
    bound.update(mathilda_bound_functions(expression))
    simplified = expression.parent()(result.sage(locals=bound))
    if rewrite_tan:
        from sage.functions.hyperbolic import cosh, sinh, tanh
        from sage.functions.trig import cos, cot, csc, sec, sin, tan
        from sage.symbolic.ring import SR
        w = SR.wild()
        for lhs, rhs in ((tan(w), sin(w)/cos(w)),
                         (cot(w), cos(w)/sin(w)),
                         (sec(w), 1/cos(w)),
                         (csc(w), 1/sin(w)),
                         (tanh(w), sinh(w)/cosh(w))):
            simplified = simplified.subs({lhs: rhs})
    return simplified


def mathilda_assumptions(expr):
    r"""
    Translate the assumptions Sage holds on the variables of ``expr`` into
    Mathilda's notation.

    Mathilda takes the facts it may use as the second argument of
    :mathilda:`Simplify <simplification/Simplify>`,
    so the global assumption database (see
    :func:`sage.symbolic.assumptions.assume`) can be passed along with an
    expression.  Assumptions are sent for the variables that occur in
    ``expr``; an assumption on a variable of its own is left out.

    Relations are sent as they are, and the features of
    :class:`~sage.symbolic.assumptions.GenericDeclaration` that name a domain
    become an :mathilda:`Element <simplification/Element>` statement.
    Features with no Mathilda counterpart (``analytic``, ``increasing``, ...)
    are dropped.

    INPUT:

    - ``expr`` -- a symbolic expression

    OUTPUT: a pair ``(assumptions, variables)``: the assumption text, empty
    when there is nothing to pass, and the variables it mentions, so that a
    caller can bind them when reading Mathilda's answer back.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda_assumptions
        sage: x, y = var('x, y')
        sage: forget()
        sage: mathilda_assumptions(sqrt(x^2))
        ('', ())
        sage: assume(x > 0)
        sage: mathilda_assumptions(sqrt(x^2))
        ('x > 0', (x,))
        sage: assume(y, 'integer')
        sage: mathilda_assumptions(x^2 + y^2)
        ('x > 0 && Element[y, Integers]', (x, y))
        sage: mathilda_assumptions(y^2)
        ('Element[y, Integers]', (y,))
        sage: forget()

    Assumptions on variables ``expr`` does not contain do not travel with it,
    and a feature that is not a domain is dropped::

        sage: forget()
        sage: assume(x, 'increasing')
        sage: mathilda_assumptions(x^2)
        ('', ())
        sage: assume(y > 0)
        sage: mathilda_assumptions(x^2 + y^2)
        ('y > 0', (y,))
        sage: forget()
    """
    from sage.symbolic.assumptions import GenericDeclaration, assumptions

    variables = expr.variables()
    if not variables:
        return '', ()
    facts = []
    mentioned = {}
    for statement in assumptions(*variables):
        if isinstance(statement, GenericDeclaration):
            domain = _ASSUMPTION_DOMAINS.get(statement._assumption)
            if domain is None:
                continue
            fact = 'Element[%s, %s]' % (statement._var._mathilda_init_(),
                                        domain)
            fact_variables = statement._var.variables()
        else:
            fact = statement._mathilda_init_()
            fact_variables = statement.variables()
        if fact in facts:
            continue
        facts.append(fact)
        # Under an equation such as ``x == y``, Sage evaluates ``y == x`` to
        # True, so comparing expressions to find duplicates is not reliable.
        for v in fact_variables:
            mentioned.setdefault(str(v), v)
    return ' && '.join(facts), tuple(mentioned.values())


class Mathilda(ExtraTabCompletion, Interface):
    r"""
    Interface to the Mathilda computer algebra system.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda
        sage: mathilda
        Mathilda
        sage: mathilda('Sin[0.5]')
        0.479426
    """

    def __init__(self, seed=None):
        r"""
        Initialize ``self``.

        TESTS::

            sage: from sage.interfaces.mathilda import Mathilda
            sage: Mathilda()
            Mathilda
        """
        Interface.__init__(self, "mathilda")
        self._seed = seed

    def __reduce__(self):
        r"""
        Return the data needed to pickle ``self``, which is nothing.

        TESTS::

            sage: from sage.interfaces.mathilda import mathilda
            sage: loads(dumps(mathilda)) is mathilda
            True
        """
        return reduce_load_Mathilda, ()

    def _kernel(self):
        r"""
        Return the FFI handle this interface talks to.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._kernel().version() == mathilda.version()
            True
        """
        from sage.libs.mathilda import mathilda as kernel
        return kernel()

    def version(self):
        r"""
        Return the version of the linked Mathilda kernel.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.version().startswith('0.')
            True
        """
        return self._kernel().version()

    def _eval(self, code):
        r"""
        Evaluate ``code`` and return Mathilda's output text.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._eval('2 + 3')
            '5'
        """
        return self._kernel().eval(str(code))

    def eval(self, code, strip=True, **kwds):
        r"""
        Evaluate ``code`` in the kernel and return the output as a string.

        INPUT:

        - ``code`` -- string; Mathilda input
        - ``strip`` -- boolean (default: ``True``); strip surrounding whitespace

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.eval('1/2 + 1/3')
            '5/6'
            sage: mathilda.eval('  Factor[x^2 - 1]  ')
            '(-1 + x) (1 + x)'
        """
        out = self._eval(code)
        return out.strip() if strip else out

    def is_complete(self, code):
        r"""
        Return whether ``code`` is a complete expression.

        This is the test an interactive front end needs to decide whether to
        offer continuation of a line.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.is_complete('Sin[x')
            False
            sage: mathilda.is_complete('Sin[x]')
            True
        """
        return self._kernel().is_complete(str(code))

    def set(self, var, value):
        r"""
        Assign ``value`` to the Mathilda symbol ``var``.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.set('w', '3*y - 1')
            sage: mathilda.get('w')
            '-1 + 3 y'
        """
        self._eval('%s = %s' % (var, value))

    def get(self, var):
        r"""
        Return the value of the Mathilda symbol ``var`` as a string.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.set('w', '3*y - 1')
            sage: mathilda.get('w')
            '-1 + 3 y'
        """
        return self.eval(var)

    def clear(self, var):
        r"""
        Clear the symbol ``var`` and return its name to the pool.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.set('t', '5')
            sage: mathilda.clear('t')
            sage: mathilda.get('t')
            't'
        """
        self._eval('Clear[%s]' % var)
        self._available_vars.append(var)

    def _object_class(self):
        r"""
        Return the class of the elements of this interface.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._object_class()
            <class 'sage.interfaces.mathilda.MathildaElement'>
        """
        return MathildaElement

    def _function_class(self):
        r"""
        Return the class of the functions of this interface.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._function_class()
            <class 'sage.interfaces.mathilda.MathildaFunction'>
        """
        return MathildaFunction

    def _function_element_class(self):
        r"""
        Return the class of the bound functions of an element.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._function_element_class()
            <class 'sage.interfaces.mathilda.MathildaFunctionElement'>
        """
        return MathildaFunctionElement

    def _function_call_string(self, function, args, kwds):
        r"""
        Return the text of a function call.

        Mathilda uses brackets for application and commas to separate
        arguments, exactly as Mathematica does.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._function_call_string('Sin', ['x'], [])
            'Sin[x]'
            sage: mathilda._function_call_string('Integrate', ['x^2', 'x'], [])
            'Integrate[x^2, x]'
        """
        return '%s[%s]' % (function, ', '.join(list(args) + list(kwds)))

    def _left_list_delim(self):
        r"""
        Return the opening delimiter for lists.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._left_list_delim()
            '{'
        """
        return '{'

    def _right_list_delim(self):
        r"""
        Return the closing delimiter for lists.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._right_list_delim()
            '}'
        """
        return '}'

    def _left_func_delim(self):
        r"""
        Return the opening delimiter for function application.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._left_func_delim()
            '['
        """
        return '['

    def _right_func_delim(self):
        r"""
        Return the closing delimiter for function application.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._right_func_delim()
            ']'
        """
        return ']'

    def _assign_symbol(self):
        r"""
        Return the assignment symbol.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._assign_symbol()
            '='
        """
        return '='

    def _equality_symbol(self):
        r"""
        Return the equality symbol.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._equality_symbol()
            '=='
        """
        return '=='

    def _true_symbol(self):
        r"""
        Return the symbol Mathilda prints for true.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._true_symbol()
            'True'
        """
        return 'True'

    def _false_symbol(self):
        r"""
        Return the symbol Mathilda prints for false.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._false_symbol()
            'False'
        """
        return 'False'

    def _exponent_symbol(self):
        r"""
        Return the symbol Mathilda uses for the exponent of a float.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda._exponent_symbol()
            '*^'
        """
        return '*^'

    def _tab_completion(self):
        r"""
        Return the names the kernel knows, for tab completion.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: 'Sin' in mathilda._tab_completion()
            True
            sage: 'Integrate' in dir(mathilda)
            True
        """
        return self._kernel().complete('')

    def help(self, topic, pager=True):
        r"""
        Return Mathilda's usage message for ``topic``.

        Mathilda emits a ``usage`` record for ``?name``; this returns that
        text, or a message saying the name is unknown.

        INPUT:

        - ``topic`` -- string; the name to ask about
        - ``pager`` -- boolean (default: ``True``); ignored, kept for
          compatibility with the other interfaces

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.help('Sin').startswith('Sin[z]')
            True
            sage: 'gives the sine of z' in mathilda.help('Sin')
            True
            sage: mathilda.help('NoSuchSymbolOfOurs')
            'No information available for symbol "NoSuchSymbolOfOurs".'
        """
        for record in self._kernel().call('?%s' % topic):
            if record.get('type') == 'usage':
                return record['payload']
        return 'No help available for %s' % topic

    def console(self):
        r"""
        Run the Mathilda command-line session.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.console()        # not tested
        """
        mathilda_console()


class MathildaFunction(InterfaceFunction):
    r"""
    A Mathilda function, such as :mathilda:`Sin <elementary-functions/Sin>`.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda
        sage: mathilda.Sin
        Sin
        sage: mathilda.Sin('Pi/2')
        1
    """

    def _instancedoc_(self):
        r"""
        Return the usage message Mathilda has for this function.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda.Sin._instancedoc_().startswith('Sin[z]')
            True
        """
        return self._parent.help(self._name)


class MathildaFunctionElement(InterfaceFunctionElement):
    r"""
    A function evaluated on a particular element, such as ``f.Derivative``.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda
        sage: f = mathilda('x^3')
        sage: f.D('x')
        3 x^2
        sage: f.Integrate('x')
        1/4 x^4
    """
    pass


class MathildaElement(ExtraTabCompletion, InterfaceElement):
    r"""
    An element of the Mathilda interface.

    The element stores the input that produced it, and every operation is sent
    back to the kernel, so it stays consistent with later assignments.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda
        sage: a = mathilda('2^100')
        sage: a
        1267650600228229401496703205376
        sage: a.sage()
        1267650600228229401496703205376
    """

    def _repr_(self):
        r"""
        Return Mathilda's output for this element.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda('D[Sin[x] Exp[x], x]')
            E^x Cos[x] + E^x Sin[x]
        """
        return self.parent().get(self._name)

    def _latex_(self):
        r"""
        Return the LaTeX form of this element, from the kernel.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: latex(mathilda('Integrate[x^2, x]'))
            \frac{1}{3}\,x^{3}
        """
        return self.parent()._kernel().latex(self._name)

    def __getitem__(self, i):
        r"""
        Return the ``i``-th part of this element, 1-based.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: L = mathilda('FactorInteger[100]')
            sage: L[1]
            {2, 2}
            sage: L[2]
            {5, 2}
        """
        return self.parent().new('%s[[%s]]' % (self._name, i))

    def __len__(self):
        r"""
        Return the number of elements Mathilda reports for this object.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: len(mathilda('{a, b, c}'))
            3
        """
        return int(self.parent().eval('Length[%s]' % self._name))

    def n(self, *args, **kwargs):
        r"""
        Return the numerical value of this element.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda('Sqrt[2]').n()
            1.41421
        """
        return self.parent()('N[%s]' % self._name)

    def _tab_completion(self):
        r"""
        Return an empty list: an element has no completable members.

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda('2')._tab_completion()
            []
        """
        return []

    def _sage_(self, locals={}):
        r"""
        Convert this element into a Sage object, as far as the simple forms go.

        Numbers, rationals, lists and arithmetic translate; a general symbol
        name or an untranslated function call raises a :exc:`TypeError` rather
        than returning something that only looks right.

        INPUT:

        - ``locals`` -- dictionary (default: ``{}``); symbols to bind while
          evaluating the translated expression

        EXAMPLES::

            sage: from sage.interfaces.mathilda import mathilda
            sage: mathilda('FactorInteger[360]').sage()
            [[2, 3], [3, 2], [5, 1]]
            sage: mathilda('1/2 + 1/3').sage()
            5/6
            sage: x = var('x')
            sage: mathilda('Expand[(x + 1)^2]').sage()
            x^2 + 2*x + 1

        Names registered with :func:`~sage.symbolic.expression.register_symbol`
        are recognised::

            sage: from sage.symbolic.expression import register_symbol
            sage: foo = lambda t: t^2 + 1
            sage: _ = register_symbol(foo, dict(mathilda='Foo'))
            sage: mathilda('Foo[x]').sage()
            x^2 + 1

        Without a binding, a free symbol cannot be converted::

            sage: mathilda('z^2 + 1').sage()
            Traceback (most recent call last):
            ...
            TypeError: cannot convert Mathilda output '1 + z^2' to a Sage object ...
        """
        text = str(self)
        bound = {'_mathilda_sum': _mathilda_sum,
                 '_mathilda_product': _mathilda_product,
                 '_mathilda_derivative': _mathilda_derivative}
        bound.update(_registered_function_names())
        bound.update(locals)
        try:
            return sage_eval(_to_sage(text), locals=bound)
        except Exception as error:
            raise TypeError('cannot convert Mathilda output %r to a Sage '
                            'object (%s); pass locals=... to bind symbols'
                            % (text, error))


def reduce_load_Mathilda():
    r"""
    Return the Mathilda interface, for unpickling.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import reduce_load_Mathilda
        sage: reduce_load_Mathilda()
        Mathilda
    """
    return mathilda


def mathilda_console():
    r"""
    Run the Mathilda command-line session.

    The interpreter is looked up as ``$SAGE_MATHILDA_CONSOLE``, falling back to
    ``Mathilda`` on the ``PATH``.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import mathilda_console
        sage: mathilda_console()        # not tested
    """
    from shutil import which
    executable = os.environ.get('SAGE_MATHILDA_CONSOLE') or which('Mathilda')
    if not executable:
        raise RuntimeError('no Mathilda executable found; a distribution '
                           'prefix has one in bin/Mathilda, or set '
                           '$SAGE_MATHILDA_CONSOLE')
    os.execv(executable, [executable])


mathilda = Mathilda()


def check_relation_mathilda(relation):
    r"""
    Return ``True`` if this (in)equality is definitely true according to
    Mathilda.  Return ``False`` if it is false or Mathilda cannot decide it.

    This is the fallback of :func:`check_relation_maxima` when Maxima is not
    available but Mathilda is.

    EXAMPLES::

        sage: from sage.interfaces.mathilda import check_relation_mathilda
        sage: k = var('k')
        sage: pol = 1/(k-1) - 1/k - 1/k/(k-1)
        sage: check_relation_mathilda(pol == 0)                                     # needs sage.libs.mathilda
        True
        sage: f = sin(x)^2 + cos(x)^2 - 1
        sage: check_relation_mathilda(f == 0)                                        # needs sage.libs.mathilda
        True
        sage: check_relation_mathilda(x == x)                                        # needs sage.libs.mathilda
        True
        sage: check_relation_mathilda(x != x)                                        # needs sage.libs.mathilda
        False
        sage: check_relation_mathilda(x > x)                                         # needs sage.libs.mathilda
        False
        sage: check_relation_mathilda(x + 2 > x)                                     # needs sage.libs.mathilda
        True
        sage: check_relation_mathilda(x - 2 > x)                                     # needs sage.libs.mathilda
        False

    Check with assumptions::

        sage: assume(x > 0, x < 1)
        sage: check_relation_mathilda(x > 0)                                         # needs sage.libs.mathilda
        True
        sage: check_relation_mathilda(x > 1)                                         # needs sage.libs.mathilda
        False
        sage: check_relation_mathilda(x == 0)                                        # needs sage.libs.mathilda
        False
        sage: forget()
    """
    import operator

    from sage.symbolic.expression import Expression

    if isinstance(relation, bool):
        return relation

    assumptions, _ = mathilda_assumptions(relation)
    option = ""
    if assumptions:
        option = ", Assumptions -> " + assumptions

    if relation.operator() == operator.eq:
        difference = relation.lhs() - relation.rhs()
        if not isinstance(difference, Expression):
            return bool(difference == 0)
        if difference.is_trivial_zero():
            return True
        init = difference._mathilda_init_()
        for command in ("Simplify", "FullSimplify"):
            result = str(mathilda("Quiet[%s[%s%s]]"
                                  % (command, init, option))).strip()
            if result == '0':
                return True
        result = str(mathilda("Quiet[PossibleZeroQ[%s%s]]"
                              % (init, option))).strip()
        return result == 'True'

    init = relation._mathilda_init_()
    if assumptions:
        assumptions = ", " + assumptions
    for command in ("Simplify", "FullSimplify"):
        result = str(mathilda("Quiet[%s[%s%s]]"
                              % (command, init, assumptions))).strip()
        if result == 'True':
            return True
        if result == 'False':
            return False

    variables = relation.variables()
    if variables:
        variables_text = "{%s}" % ", ".join(
            v._mathilda_init_() for v in variables)
        result = str(mathilda("Quiet[Reduce[%s, %s, Reals]]"
                              % (init, variables_text))).strip()
        if result == 'True':
            return True
        if result == 'False':
            return False
    return False
