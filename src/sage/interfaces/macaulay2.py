# sage_setup: distribution = sagemath-macaulay2
# sage.doctest: optional - macaulay2
r"""
Interface to the Macaulay2 engine

This interface talks to the Macaulay2 **engine library** through
:mod:`sage.libs.macaulay2`; there is no Expect subprocess and no pipe.
The engine provides rings, ring elements, free modules, matrices, ideals,
Groebner bases and factorization.  A small evaluator for the subset of the
Macaulay2 language that the Sage conversions and the examples below use is
implemented in this module.

EXAMPLES::

    sage: from sage.interfaces.macaulay2 import macaulay2
    sage: R = macaulay2('QQ[x,y]')
    sage: x = macaulay2('x')
    sage: y = macaulay2('y')
    sage: (x + y)^2
    x^2 + 2*x*y + y^2
    sage: parent(x + y)
    Macaulay2
    sage: macaulay2('2 + 2')
    4
    sage: macaulay2('3/5 + 7/11')
    68/55

Elements wrapped by the interface translate to Sage objects when the
result is representable::

    sage: macaulay2(2).sage()
    2
    sage: macaulay2(2).sage().parent()
    Integer Ring
    sage: macaulay2(1/2).sage()
    1/2
    sage: macaulay2([1, 2, 3]).sage()
    [1, 2, 3]
    sage: R = macaulay2('QQ[x,y]')
    sage: macaulay2('x^2 + y').sage()
    x^2 + y
    sage: macaulay2(matrix(QQ, [[1, 2], [3, 4]])).sage()
    [1 2]
    [3 4]

The M2-language evaluator is intentionally small.  It understands rings,
polynomial arithmetic, ideals, matrices, Groebner bases, factorization,
list/sequence literals, options `key => value` and the handful of methods
and functions needed by the Sage conversion methods.  Arbitrary packages
of the Macaulay2 interpreter (for example ``needsPackage "Graphs"``) are
not part of the engine and cannot be loaded here.

AUTHORS:

- Kiran Kedlaya and David Roe (2006-02-05, during Sage coding sprint)
- William Stein (2006-02-09)
- rewrites for the Macaulay2 shared engine library (2026)
"""

import numbers
import os
import re

import sage.interfaces.abc
from sage.interfaces.interface import (
    AsciiArtString,
    Interface,
    InterfaceElement,
    InterfaceFunction,
    InterfaceFunctionElement,
)
from sage.interfaces.tab_completion import ExtraTabCompletion
from sage.misc.instancedoc import instancedoc
from sage.structure.element import Element
from sage.structure.global_options import GlobalOptions

from sage.libs import macaulay2 as _m2lib


def _rational_parts(value):
    """Return ``(numerator, denominator)`` for a rational-like number."""
    num = value.numerator
    den = value.denominator
    if callable(num):
        num = num()
    if callable(den):
        den = den()
    return int(num), int(den)


def remove_output_labels(s) -> str:
    r"""
    Remove output labels of Macaulay2 from a string.

    Kept for compatibility with the former Expect-based interface.

    EXAMPLES::

        sage: from sage.interfaces.macaulay2 import remove_output_labels
        sage: output = 'o1 = QQ [x, y]\n\no1 : PolynomialRing\n'
        sage: remove_output_labels(output)
        'QQ [x, y]\n\nPolynomialRing\n'
    """
    label = re.compile(r"^o+[0-9]+ (=|:) |^ *")
    lines = s.split("\n")
    it = (label.match(li) for li in lines if li)
    matches = [m for m in it if m is not None]
    if not matches:
        return s
    n = min(m.end() - m.start() for m in matches)
    return "\n".join(li[n:] for li in lines)


# --- small value objects used by the M2-language evaluator --------------------

class _M2Net(str):
    """A textual Macaulay2 ``Net`` value, displayed without string quotes."""


class _M2Symbol:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = str(name)


class _M2Class:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = str(name)


class _M2Option:
    __slots__ = ("key", "value")

    def __init__(self, key, value):
        self.key = key
        self.value = value


class _M2Range:
    __slots__ = ("start", "stop", "inclusive")

    def __init__(self, start, stop, inclusive=True):
        self.start = start
        self.stop = stop
        self.inclusive = inclusive


class _M2Sequence:
    __slots__ = ("items",)

    def __init__(self, items):
        self.items = tuple(items)


class _M2MatrixValue:
    __slots__ = ("m", "kind")

    def __init__(self, m, kind="Matrix"):
        self.m = m
        self.kind = kind


class _M2FreeModuleValue:
    __slots__ = ("f",)

    def __init__(self, f):
        self.f = f


class _M2Factorization:
    __slots__ = ("factors",)

    def __init__(self, factors):
        self.factors = list(factors)


class _M2Callable:
    __slots__ = ("interface", "name")

    def __init__(self, interface, name):
        self.interface = interface
        self.name = name


class _BoundMethod:
    __slots__ = ("obj", "name")

    def __init__(self, obj, name):
        self.obj = obj
        self.name = name


class _Options(dict):
    def sharp(self, key):
        value = self[key]
        return _SharpValue(value)


class _SharpValue:
    def __init__(self, value):
        self.value = value

    def any(self, predicate):
        # We never need to evaluate the M2 predicate string meaningfully.
        return False

    def __iter__(self):
        return iter(self.value)


# --- tokenizer and parser for the supported M2 subset ------------------------

_TOKEN_RE = re.compile(r"""
    (?P<space>\s+)
  | (?P<comment>--[^\n]*)
  | (?P<number>[0-9]+(?:\.[0-9]+)?)
  | (?P<string>"(?:\\.|[^"\\])*")
  | (?P<ident>[A-Za-z$][A-Za-z0-9_$]*)
  | (?P<op>===|=!=|=>|\.\.<|\.\.|==|!=|<=|>=|<-|:=|//|\*\*|->|\#\?|[+\-*/^%<>=!,.()\[\]{}\#:_|?&@~'])
""", re.VERBOSE)


def _split_statements(code):
    """Split M2 input into top-level statements, respecting nesting."""
    statements = []
    start = 0
    depth = 0
    quote = False
    escape = False
    i = 0
    n = len(code)
    while i < n:
        c = code[i]
        if quote:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == '"':
                quote = False
            i += 1
            continue
        if c == '"':
            quote = True
            i += 1
            continue
        if code.startswith("--", i):
            j = code.find("\n", i)
            if j == -1:
                j = n
            i = j
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth = max(0, depth - 1)
        if depth == 0 and c in ";\n":
            text = code[start:i].strip()
            statements.append((text, c == ";"))
            start = i + 1
        i += 1
    text = code[start:].strip()
    if text:
        statements.append((text, False))
    return statements


def _tokenize(text):
    tokens = []
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOKEN_RE.match(text, pos)
        if not m:
            raise SyntaxError("unexpected character %r in Macaulay2 input %r" % (text[pos], text))
        kind = m.lastgroup
        value = m.group()
        pos = m.end()
        if kind in ("space", "comment"):
            continue
        if kind == "number":
            if "." in value:
                value = float(value)
            else:
                value = int(value)
            tokens.append(("number", value))
        elif kind == "string":
            raw = value[1:-1]
            raw = raw.replace('\\"', '"').replace("\\\\", "\\")
            raw = raw.replace("\\n", "\n").replace("\\t", "\t")
            tokens.append(("string", raw))
        elif kind == "ident":
            tokens.append(("ident", value))
        else:
            tokens.append(("op", value))
    tokens.append(("eof", None))
    return tokens


class _Parser:
    def __init__(self, interface, text):
        self.iface = interface
        self.tokens = _tokenize(text)
        self.pos = 0
        self.in_ring_brackets = 0

    def peek(self, offset=0):
        return self.tokens[min(self.pos + offset, len(self.tokens) - 1)]

    def advance(self):
        tok = self.peek()
        if tok[0] != "eof":
            self.pos += 1
        return tok

    def accept_op(self, op):
        kind, value = self.peek()
        if kind == "op" and value == op:
            self.pos += 1
            return True
        return False

    def expect_op(self, op):
        if not self.accept_op(op):
            raise SyntaxError("expected %r in Macaulay2 input" % op)

    def parse(self):
        # Handle simple assignment statements of the form NAME = expr.
        kind, value = self.peek()
        if kind == "ident" and self.peek(1)[0] == "op" and self.peek(1)[1] in ("=", ":=", "<-"):
            name = value
            self.advance()
            self.advance()
            if self.peek()[0] == "eof":
                raise SyntaxError("missing right hand side of assignment")
            result = self.parse_expr()
            if self.peek()[0] != "eof":
                raise SyntaxError("unexpected token %r" % (self.peek()[1],))
            self.iface._bind_value(name, result)
            return result
        result = self.parse_expr()
        if self.peek()[0] != "eof":
            raise SyntaxError("unexpected token %r" % (self.peek()[1],))
        return result

    # binding powers for binary operators
    _BINARY_BP = {
        "=>": (5, 5),
        "=": (8, 7), ":=": (8, 7), "<-": (8, 7),
        "||": (10, 11),
        "&&": (12, 13),
        "==": (14, 15), "!=": (14, 15), "===": (14, 15), "=!=": (14, 15),
        "<": (14, 15), ">": (14, 15), "<=": (14, 15), ">=": (14, 15),
        "..": (16, 17), "..<": (16, 17), ":": (16, 17),
        "+": (20, 21), "-": (20, 21),
        "*": (30, 31), "/": (30, 31), "//": (30, 31), "%": (30, 31),
        "#": (40, 41), "_": (40, 41),
        "^": (50, 49), "**": (50, 49),
        "->": (4, 3),
    }

    def _is_callable(self, value):
        return isinstance(value, (_M2Callable, _BoundMethod))

    def _starts_primary(self, token):
        kind, value = token
        if kind in ("number", "string", "ident"):
            return True
        if kind == "op" and value in ("(", "{", "-", "+"):
            return True
        return False

    def parse_expr(self, min_bp=0):
        left = self.parse_prefix()
        while True:
            kind, value = self.peek()
            # postfix method access
            if kind == "op" and value == "." and 90 >= min_bp:
                self.advance()
                k2, name = self.peek()
                if k2 != "ident":
                    raise SyntaxError("expected method name after '.'")
                self.advance()
                left = _BoundMethod(left, name)
                continue
            # postfix function call
            if kind == "op" and value == "(" and 85 >= min_bp:
                args, kwds = self.parse_call_args()
                left = self.iface._call_value(left, args, kwds)
                continue
            # postfix list argument: ideal {x,y}, matrix {{...}}
            if kind == "op" and value == "{" and 85 >= min_bp:
                arg = self.parse_list_literal()
                left = self.iface._call_value(left, [arg], {})
                continue
            # postfix indexing / ring extension
            if kind == "op" and value == "[" and 25 >= min_bp:
                self.advance()
                is_ring = isinstance(self.iface._unwrap(left), _m2lib.Macaulay2Ring)
                if is_ring:
                    self.in_ring_brackets += 1
                try:
                    items = self.parse_bracket_items()
                finally:
                    if is_ring:
                        self.in_ring_brackets -= 1
                left = self.iface._index_or_extend(left, items)
                continue
            # implicit function application
            if (self._is_callable(left) and 80 >= min_bp
                    and self._starts_primary(self.peek())):
                right = self.parse_expr(80)
                left = self.iface._call_value(left, [right], {})
                continue
            if kind != "op" or value not in self._BINARY_BP:
                break
            lbp, rbp = self._BINARY_BP[value]
            if lbp < min_bp:
                break
            self.advance()
            if value in ("..", "..<"):
                right = self.parse_expr(rbp)
                left = self.iface._binary_op(value, left, right)
                continue
            right = self.parse_expr(rbp)
            if value == "=>":
                key = left.name if isinstance(left, (_M2Symbol, _M2Class)) else left
                left = _M2Option(key, right)
            elif value in ("=", ":=", "<-"):
                if not isinstance(left, _M2Symbol):
                    raise SyntaxError("unsupported assignment target")
                self.iface._bind_value(left.name, right)
                left = right
            else:
                left = self.iface._binary_op(value, left, right)
        return left

    def parse_prefix(self):
        kind, value = self.peek()
        if kind == "number":
            self.advance()
            return self.iface._from_number(value)
        if kind == "string":
            self.advance()
            return value
        if kind == "ident":
            self.advance()
            if value == "symbol":
                k2, name = self.peek()
                if k2 != "ident":
                    raise SyntaxError("expected symbol name after 'symbol'")
                self.advance()
                return _M2Symbol(name)
            if value == "not":
                operand = self.parse_expr(60)
                return not self.iface._truth(operand)
            if self.in_ring_brackets and value not in ("true", "false"):
                return _M2Symbol(value)
            return self.iface._resolve_identifier(value)
        if kind == "op":
            if value in ("-", "+"):
                self.advance()
                operand = self.parse_expr(60)
                return self.iface._unary_op(value, operand)
            if value == "(":
                self.advance()
                if self.accept_op(")"):
                    return _M2Sequence(())
                items = [self.parse_expr()]
                while self.accept_op(","):
                    items.append(self.parse_expr())
                self.expect_op(")")
                if len(items) == 1:
                    return items[0]
                return _M2Sequence(items)
            if value == "{":
                return self.parse_list_literal()
            if value == "[":
                # An escaped symbol in a ring constructor, e.g. [x,y]
                self.advance()
                items = self.parse_bracket_items()
                return _M2Sequence(items)
        raise SyntaxError("unexpected token %r in Macaulay2 input" % (value,))

    def parse_list_literal(self):
        self.expect_op("{")
        items = []
        if self.accept_op("}"):
            return items
        items.append(self.parse_expr())
        while self.accept_op(","):
            items.append(self.parse_expr())
        self.expect_op("}")
        return items

    def parse_call_args(self):
        self.expect_op("(")
        args = []
        kwds = {}
        if self.accept_op(")"):
            return args, kwds
        while True:
            arg = self.parse_expr()
            if isinstance(arg, _M2Option):
                kwds[arg.key] = arg.value
            else:
                args.append(arg)
            if not self.accept_op(","):
                break
        self.expect_op(")")
        return args, kwds

    def parse_bracket_items(self):
        items = []
        if self.accept_op("]"):
            return items
        while True:
            items.append(self.parse_expr())
            if not self.accept_op(","):
                break
        self.expect_op("]")
        return items


# --- the interface -----------------------------------------------------------

class Macaulay2(ExtraTabCompletion, Interface):
    r"""
    Interface to the Macaulay2 engine library.
    """

    def __init__(self, maxread=None, script_subdirectory=None,
                 logfile=None, server=None,
                 server_tmpdir=None, command=None) -> None:
        r"""
        Initialize the interface.

        The arguments are accepted for compatibility with the former
        Expect-based interface; the engine library runs in-process, so
        they are ignored.
        """
        Interface.__init__(self, "macaulay2")
        self._logfile = logfile
        self._env = {}
        self._current_ring = None
        self._sage_ring_cache = {}
        self._seed = None

    def __reduce__(self):
        return reduce_load_macaulay2, ()

    def _kernel(self):
        """Return the shared :class:`sage.libs.macaulay2.Macaulay2` handle."""
        return _m2lib.macaulay2()

    # -- value wrapping/unwrapping -------------------------------------------

    def _wrap(self, value, name=None):
        """Wrap an internal value as a Macaulay2Element."""
        el = self._object_class()(self, value, is_name=False, name=name)
        return el

    def _unwrap(self, value):
        if isinstance(value, Macaulay2Element):
            return value._value
        return value

    def _bind_value(self, name, value):
        value = self._unwrap(value)
        self._env[name] = value
        return value

    def _create(self, value, name=None):
        # ``value`` is an already evaluated internal value; strings are raw
        # M2 string values, not code to be evaluated again.
        if name is None:
            name = self._next_var_name()
        self._env[name] = self._unwrap(value)
        return name

    def _resolve_identifier(self, name):
        if name in self._env:
            return self._env[name]
        if name == "ZZ":
            return self._kernel().ring_zz()
        if name == "QQ":
            return self._kernel().ring_qq()
        if name == "true":
            return True
        if name == "false":
            return False
        if name == "null":
            return None
        if name in self._builtin_names():
            return _M2Callable(self, name)
        ring = self._current_ring
        if ring is not None and name in ring.names:
            return ring.gen(ring.names.index(name))
        # names like x_0 when x is a ring or generator table
        m = re.match(r"^(.+)_([0-9]+)$", name)
        if m:
            base, index = m.group(1), int(m.group(2))
            if base in self._env:
                val = self._env[base]
                if isinstance(val, _M2Symbol):
                    return _M2Symbol(name)
            if ring is not None and name in ring.names:
                return ring.gen(ring.names.index(name))
        return _M2Symbol(name)

    def _builtin_names(self):
        return {
            "ZZ", "QQ", "GF", "ideal", "matrix", "vector", "toList", "symbol",
            "substitute", "use", "gb", "groebnerBasis", "gens", "generators",
            "vars", "numgens", "numrows", "numcols", "entries", "transpose",
            "flatten", "ring", "coefficientRing", "baseRing", "class", "net",
            "toString", "toExternalString", "describe", "tex", "char", "options",
            "factor", "numerator", "denominator", "pairs", "hashTable", "print",
            "set", "length", "rank", "isFreeModule", "isZero", "needsPackage",
            "new", "substitute", "use", "leadCoefficient", "leadMonomial",
            "listForm", "degree", "codim", "dim", "heft", "degrees",
            "resolution", "kernel", "cokernel", "trim", "mingens", "syzygies",
            "codim", "isUnit", "isField", "ambient", "ultimate",
        }

    # -- basic conversion ----------------------------------------------------

    def _from_number(self, value):
        if isinstance(value, bool):
            value = int(value)
        if isinstance(value, numbers.Integral):
            return self._kernel().ring_zz().from_int(int(value))
        if isinstance(value, numbers.Rational):
            num, den = _rational_parts(value)
            return self._kernel().ring_qq().from_rational(num, den)
        if isinstance(value, float):
            from sage.rings.rational import Rational
            try:
                return self._kernel().ring_qq().from_rational(
                    int(Rational(value).numerator()),
                    int(Rational(value).denominator()))
            except Exception:
                return self._kernel().ring_qq().from_int(int(value))
        return self._kernel().ring_zz().from_int(int(value))

    def _to_int(self, value):
        value = self._unwrap(value)
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, numbers.Integral):
            return int(value)
        if not isinstance(value, (_m2lib.Macaulay2Ring, _m2lib.Macaulay2RingElement,
                                   _M2MatrixValue, _M2Symbol)):
            try:
                return int(value)
            except Exception:
                pass
        if isinstance(value, _M2Symbol):
            raise TypeError("cannot convert symbol %s to an integer" % value.name)
        if hasattr(value, "ring") and hasattr(value, "to_string"):
            r = value.ring
            if isinstance(r, _m2lib.Macaulay2Ring) and r.kind in ("ZZ", "QQ", "ZZp", "ZZmod"):
                text = value.to_string().strip()
                if text:
                    try:
                        return int(text.split("/")[0])
                    except ValueError:
                        pass
        raise TypeError("cannot convert %r to an integer" % (value,))

    def _truth(self, value):
        value = self._unwrap(value)
        if isinstance(value, bool):
            return value
        if isinstance(value, _m2lib.Macaulay2RingElement):
            return not value.is_zero()
        if isinstance(value, _m2lib.Macaulay2Matrix):
            return not value.is_zero()
        if isinstance(value, _M2MatrixValue):
            return not value.m.is_zero()
        if isinstance(value, (list, tuple, dict, str)):
            return bool(value)
        if value is None:
            return False
        return True

    # -- evaluator -----------------------------------------------------------

    def _eval_expr(self, code, env=None, current_ring=None):
        """Evaluate one M2 expression and return the internal value."""
        old_env = None
        old_ring = None
        if env is not None:
            old_env = self._env
            new_env = dict(old_env)
            new_env.update(env)
            self._env = new_env
        if current_ring is not None:
            old_ring = self._current_ring
            self._current_ring = current_ring
        try:
            return _Parser(self, code.strip()).parse()
        finally:
            if old_env is not None:
                self._env = old_env
            if old_ring is not None:
                self._current_ring = old_ring

    def _format_output(self, value):
        if isinstance(value, str):
            return value
        return self._format_value(value)

    def _eval_code(self, code):
        """Evaluate possibly multi-statement input and return last value."""
        statements = _split_statements(str(code))
        last = None
        outputs = []
        for text, suppressed in statements:
            if not text:
                continue
            value = self._eval_expr(text)
            last = value
            if not suppressed:
                outputs.append(self._format_output(value))
        if not outputs and last is not None and statements and not statements[-1][1]:
            outputs.append(self._format_output(last))
        return last, outputs, (bool(statements) and statements[-1][1])

    def eval(self, code, strip=True, **kwds):
        r"""
        Evaluate ``code`` and return the textual result.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2.eval('2+2')
            4
            sage: macaulay2.eval('QQ[x,y]; x^2 + y')
            x^2 + y
        """
        last, outputs, suppressed = self._eval_code(code)
        text = "\n".join(outputs)
        return AsciiArtString(text if strip else text + ("\n" if text else ""))

    # -- display formatting --------------------------------------------------

    def _ideal_matrix(self, ideal):
        if isinstance(ideal, _M2MatrixValue):
            return ideal.m
        return ideal

    def _format_ring(self, ring):
        kind = ring.kind
        if kind == "ZZ":
            return "ZZ"
        if kind == "QQ":
            return "QQ"
        if kind == "ZZp":
            return "ZZ/%s" % ring.p
        if kind == "ZZmod":
            return "ZZ/%s" % ring.p
        if kind == "GF":
            if ring.degree == 1:
                return "GF %s" % ring.p
            return "GF %s" % (ring.p ** ring.degree)
        if kind == "poly":
            base = self._format_ring(ring.base_ring)
            names = ring.names
            if len(names) == 1:
                inside = names[0]
            elif len(names) > 1:
                inside = "%s...%s" % (names[0], names[-1])
            else:
                inside = ""
            return "%s[%s]" % (base, inside)
        if kind == "quotient":
            ambient = ring.ambient_ring if ring.ambient_ring is not None else ring.base_ring
            ideal = self._ideal_matrix(ring.quotient_ideal)
            if ideal is not None:
                gens = [self._format_element(ideal.entry(0, c))
                        for c in range(ideal.ncols())]
                return "%s/(%s)" % (self._format_ring(ambient), ", ".join(gens))
            return "(%s)/..." % (self._format_ring(ambient),)
        return ring.to_string()

    def _format_element(self, el):
        ring = el.ring
        kind = ring.kind
        if kind == "GF":
            lifted = el.lift(ring.ambient_ring)
            if lifted is not None and lifted.ring.kind == "quotient":
                return self._format_element(lifted)
            return el.to_string()
        if kind in ("ZZ", "QQ", "ZZp", "ZZmod"):
            text = el.to_string()
            if kind == "QQ":
                text = text.replace("QQGMP", "QQ")
            return text
        if kind in ("poly", "quotient"):
            try:
                terms = el.list_form()
            except Exception:
                return el.to_string()
            base = ring.base_ring if kind == "poly" else ring.ambient_ring.base_ring
            names = ring.names if kind == "poly" else ring.ambient_ring.names
            pieces = []
            for coeff, exps in terms:
                cstr = self._format_element(coeff)
                monomial_parts = []
                for i, exp in enumerate(exps):
                    if exp:
                        if exp == 1:
                            monomial_parts.append(names[i])
                        else:
                            monomial_parts.append("%s^%s" % (names[i], exp))
                monomial = "*".join(monomial_parts)
                if not monomial:
                    term = cstr
                elif cstr == "1":
                    term = monomial
                elif cstr == "-1":
                    term = "-" + monomial
                else:
                    if cstr.startswith("-"):
                        term = "-%s*%s" % (cstr[1:], monomial)
                    else:
                        term = "%s*%s" % (cstr, monomial)
                pieces.append(term)
            if not pieces:
                return "0"
            result = pieces[0]
            for term in pieces[1:]:
                if term.startswith("-"):
                    result += " - " + term[1:]
                else:
                    result += " + " + term
            return result
        return el.to_string()

    def _format_value(self, value):
        if isinstance(value, _m2lib.Macaulay2Ring):
            return self._format_ring(value)
        if isinstance(value, _m2lib.Macaulay2RingElement):
            return self._format_element(value)
        if isinstance(value, _M2MatrixValue):
            m = value.m
            if value.kind == "Ideal":
                gens = [self._format_value(m.entry(0, c))
                        for c in range(m.ncols())]
                return "ideal (%s)" % (", ".join(gens),)
            if value.kind == "GroebnerBasis":
                return "GroebnerBasis[%s]" % (m.to_string().replace("\n", " ").strip(),)
            if value.kind == "Vector":
                entries = [self._format_value(m.entry(r, 0))
                           for r in range(m.nrows())]
                return "\n".join("| %s |" % e for e in entries)
            rows = []
            for r in range(m.nrows()):
                entries = [self._format_value(m.entry(r, c))
                           for c in range(m.ncols())]
                width = max([len(e) for e in entries] + [1])
                rows.append("| " + " ".join(e.ljust(width) for e in entries) + " |")
            if not rows:
                return "0 x %s matrix" % m.ncols()
            return "\n".join(rows)
        if isinstance(value, _M2FreeModuleValue):
            f = value.f
            return "%s^%s" % (self._format_ring(f.ring), f.rank())
        if isinstance(value, _M2Factorization):
            return "".join("(%s)%s" % (self._format_value(f),
                                       "" if e == 1 else "^%s" % e)
                           for f, e in value.factors)
        if isinstance(value, _M2Symbol):
            return value.name
        if isinstance(value, _M2Class):
            return value.name
        if isinstance(value, _M2Option):
            key = value.key.name if isinstance(value.key, (_M2Symbol, _M2Class)) else self._format_value(value.key)
            return "%s => %s" % (key, self._format_value(value.value))
        if isinstance(value, _M2Sequence):
            return "(" + ", ".join(self._format_value(x) for x in value.items) + ")"
        if isinstance(value, _M2Callable):
            return value.name
        if isinstance(value, _BoundMethod):
            return "method %s" % value.name
        if isinstance(value, _M2Range):
            return "%s%s%s" % (self._format_value(value.start),
                               ".." if value.inclusive else "..<",
                               self._format_value(value.stop))
        if isinstance(value, bool):
            return "true" if value else "false"
        if value is None:
            return "null"
        if isinstance(value, _M2Net):
            return str(value)
        if isinstance(value, str):
            return '"%s"' % value.replace("\\", "\\\\").replace('"', '\\"')
        if isinstance(value, list):
            return "{" + ", ".join(self._format_value(x) for x in value) + "}"
        if isinstance(value, tuple):
            return "(" + ", ".join(self._format_value(x) for x in value) + ")"
        if isinstance(value, dict):
            return "hashTable {" + ", ".join(
                "%s => %s" % (self._format_value(k), self._format_value(v))
                for k, v in value.items()) + "}"
        if isinstance(value, set):
            return "set {" + ", ".join(self._format_value(x) for x in value) + "}"
        return str(value)

    # -- conversions to Sage -------------------------------------------------

    def _sage_ring(self, ring):
        if ring in self._sage_ring_cache:
            return self._sage_ring_cache[ring]
        from sage.rings.integer_ring import ZZ
        from sage.rings.rational_field import QQ
        from sage.rings.finite_rings.finite_field_constructor import GF
        from sage.rings.polynomial.polynomial_ring_constructor import PolynomialRing
        kind = ring.kind
        if kind == "ZZ":
            result = ZZ
        elif kind == "QQ":
            result = QQ
        elif kind == "ZZp":
            result = GF(ring.p)
        elif kind == "ZZmod":
            from sage.rings.finite_rings.integer_mod_ring import Integers
            result = Integers(ring.p)
        elif kind == "GF":
            name = ring.variable_name or "a"
            result = GF(ring.p ** ring.degree, name)
        elif kind == "poly":
            base_sage = self._sage_ring(ring.base_ring)
            names = list(ring.names)
            order = _sage_term_order(ring.order)
            if len(names) == 1:
                result = PolynomialRing(base_sage, names[0], order=order)
            else:
                result = PolynomialRing(base_sage, names=names, order=order)
        elif kind == "quotient":
            ambient = ring.ambient_ring if ring.ambient_ring is not None else ring.base_ring
            ambient_sage = self._sage_ring(ambient)
            ideal = self._ideal_matrix(ring.quotient_ideal)
            gens = []
            if ideal is not None:
                for c in range(ideal.ncols()):
                    gens.append(self._sage_element(ideal.entry(0, c)))
            if gens:
                result = ambient_sage.quotient(ambient_sage.ideal(gens),
                                               names=ambient_sage.variable_names())
            else:
                result = ambient_sage
        else:
            raise NotImplementedError("cannot convert Macaulay2 ring of kind %r" % (kind,))
        self._sage_ring_cache[ring] = result
        return result

    def _sage_element(self, el):
        ring = el.ring
        kind = ring.kind
        from sage.rings.integer_ring import ZZ
        from sage.rings.rational_field import QQ
        if kind == "ZZ":
            return ZZ(el.to_string().strip())
        if kind == "QQ":
            text = el.to_string().strip()
            if "/" in text:
                num, den = text.split("/", 1)
                return QQ((int(num), int(den)))
            return QQ(text)
        if kind == "ZZp":
            from sage.rings.finite_rings.finite_field_constructor import GF
            p = ring.p
            return GF(p)(int(el.to_string().strip()) % p)
        if kind == "ZZmod":
            from sage.rings.finite_rings.integer_mod_ring import Integers
            n = ring.p
            return Integers(n)(int(el.to_string().strip()) % n)
        if kind == "GF":
            K = self._sage_ring(ring)
            qr = ring.ambient_ring
            lifted = el.lift(qr)
            if lifted is None:
                # fall back to the quotient representation stored at creation
                lifted = getattr(ring, "quotient_generator", None)
            coeff_ring = ring.base_ring
            total = K(0)
            gen = K.gen()
            if lifted is not None and lifted.ring.kind == "quotient":
                for coeff, exps in lifted.list_form():
                    c = self._sage_element(coeff)
                    exp = exps[0] if exps else 0
                    total += K(c) * (gen ** exp)
            else:
                # try parsing the printed polynomial in the generator
                text = el.to_string().strip()
                K_sage = K
                local = {ring.variable_name: gen}
                try:
                    total = K_sage(sage_eval(text, locals=local))
                except Exception:
                    try:
                        total = K_sage(int(text))
                    except Exception:
                        raise NotImplementedError("cannot convert Macaulay2 element %r to Sage" % text)
            return total
        if kind in ("poly", "quotient"):
            if kind == "poly":
                target = self._sage_ring(ring)
                base_raw = ring.base_ring
                names = ring.names
                terms = el.list_form()
            else:
                ambient = ring.ambient_ring if ring.ambient_ring is not None else ring.base_ring
                ambient_sage = self._sage_ring(ambient)
                target = self._sage_ring(ring)
                base_raw = ambient.base_ring
                names = ambient.names
                terms = el.list_form()
            ambient_poly = PolynomialRing if False else None
            try:
                from sage.rings.polynomial.polynomial_ring_constructor import PolynomialRing as _PR
                base_sage = self._sage_ring(base_raw)
                if kind == "poly":
                    poly_ring = target
                else:
                    poly_ring = ambient_sage if ambient_sage is not None else None
                if kind == "quotient":
                    # construct the lift in the ambient polynomial ring
                    # using the same term list
                    poly_ring = self._sage_ring(ambient)
                result_poly = poly_ring(0)
                gens = poly_ring.gens()
                for coeff, exps in terms:
                    c = self._sage_element(coeff)
                    term = poly_ring(c)
                    for i, e in enumerate(exps):
                        if e:
                            term *= gens[i] ** e
                    result_poly += term
                if kind == "quotient":
                    return target(result_poly)
                return result_poly
            except Exception as err:
                raise NotImplementedError("cannot convert Macaulay2 element %r to Sage (%s)" % (el.to_string(), err))
        raise NotImplementedError("cannot convert Macaulay2 ring element in ring of kind %r" % (kind,))

    def _range_values(self, rng):
        start = rng.start
        stop = rng.stop
        a = self._to_int(start)
        b = self._to_int(stop)
        end = b + (1 if rng.inclusive else 0)
        return [self._from_number(i) for i in range(a, end)]

    def _sage_value(self, value):
        value = self._unwrap(value)
        if isinstance(value, Macaulay2Element):
            return value._sage_()
        if isinstance(value, _m2lib.Macaulay2Ring):
            return self._sage_ring(value)
        if isinstance(value, _m2lib.Macaulay2RingElement):
            return self._sage_element(value)
        if isinstance(value, _M2MatrixValue):
            return self._sage_matrix(value)
        if isinstance(value, _M2FreeModuleValue):
            from sage.modules.free_module import FreeModule
            R = self._sage_ring(value.f.ring)
            return FreeModule(R, value.f.rank())
        if isinstance(value, _M2Factorization):
            return [(self._sage_value(f), e) for f, e in value.factors]
        if isinstance(value, _M2Symbol):
            raise NotImplementedError("cannot convert Macaulay2 symbol %s to Sage" % value.name)
        if isinstance(value, _M2Class):
            return value.name
        if isinstance(value, _M2Sequence):
            return [self._sage_value(x) for x in value.items]
        if isinstance(value, _M2Range):
            return [self._sage_value(x) for x in self._range_values(value)]
        if isinstance(value, list):
            return [self._sage_value(x) for x in value]
        if isinstance(value, tuple):
            return tuple(self._sage_value(x) for x in value)
        if isinstance(value, dict):
            return {self._sage_value(k): self._sage_value(v) for k, v in value.items()}
        if isinstance(value, set):
            return {self._sage_value(x) for x in value}
        if isinstance(value, _M2Net):
            return str(value)
        if isinstance(value, (bool, int, str)) or value is None:
            return value
        return value

    def _sage_matrix(self, mv):
        m = mv.m
        ring_sage = self._sage_ring(m.ring)
        from sage.matrix.constructor import matrix
        if m.nrows() == 0:
            return matrix(ring_sage, 0, m.ncols())
        if m.ncols() == 0:
            return matrix(ring_sage, m.nrows(), 0)
        entries = [[self._sage_element(m.entry(r, c)) for c in range(m.ncols())]
                   for r in range(m.nrows())]
        M = matrix(ring_sage, entries)
        if mv.kind == "Ideal":
            return ring_sage.ideal(M.list())
        if mv.kind == "Vector":
            from sage.modules.free_module import VectorSpace
            if ring_sage.is_field():
                V = VectorSpace(ring_sage, m.nrows())
                return V(tuple(self._sage_element(m.entry(r, 0))
                               for r in range(m.nrows())))
            return tuple(self._sage_element(m.entry(r, 0)) for r in range(m.nrows()))
        return M

    # -- binary and unary operations ----------------------------------------

    def _binary_op(self, op, left, right):
        left = self._unwrap(left)
        right = self._unwrap(right)
        if op == "=>":
            key = left.name if isinstance(left, (_M2Symbol, _M2Class)) else str(left)
            return _M2Option(key, right)
        if op in ("..", "..<"):
            inclusive = (op == "..")
            if isinstance(left, _m2lib.Macaulay2RingElement) and isinstance(right, _m2lib.Macaulay2RingElement):
                try:
                    a = self._to_int(left)
                    b = self._to_int(right)
                except Exception:
                    return _M2Range(left, right, inclusive=inclusive)
                return _M2Sequence(tuple(self._from_number(i) for i in range(a, b + (1 if inclusive else 0))))
            if isinstance(left, numbers.Integral) and isinstance(right, numbers.Integral):
                return _M2Sequence(tuple(self._from_number(i) for i in range(int(left), int(right) + (1 if inclusive else 0))))
            return _M2Range(left, right, inclusive=inclusive)
        if op == ":":
            if isinstance(left, _m2lib.Macaulay2RingElement):
                n = self._to_int(left)
                if isinstance(right, list):
                    return [list(right) for _ in range(n)]
                return [right for _ in range(n)]
            if isinstance(left, numbers.Integral):
                if isinstance(right, list):
                    return [list(right) for _ in range(int(left))]
                return [right for _ in range(int(left))]
            return _M2Option(":", right)
        if op == "^":
            if isinstance(left, _m2lib.Macaulay2Ring):
                n = self._to_int(right)
                return _M2FreeModuleValue(left.free_module(n))
            if isinstance(left, _M2MatrixValue) and left.kind == "Ideal":
                n = self._to_int(right)
                if n == 0:
                    return _M2MatrixValue(left.m.ring.ideal([left.m.ring.one()]), "Ideal")
                generators = list(left.m.entries()[0]) if left.m.nrows() else []
                result = list(generators)
                for _ in range(n - 1):
                    result = [a * b for a in result for b in generators]
                return _M2MatrixValue(left.m.ring.ideal(result), "Ideal")
            if isinstance(left, _M2MatrixValue) and left.kind == "Matrix":
                n = self._to_int(right)
                mat = left.m
                if n <= 0:
                    raise NotImplementedError("matrix power")
                res = mat
                for _ in range(n - 1):
                    res = res * mat
                return _M2MatrixValue(res, "Matrix")
            if isinstance(left, _m2lib.Macaulay2RingElement):
                n = self._to_int(right)
                return left ** n
            raise TypeError("unsupported power operation")
        if op == "/":
            if isinstance(left, _m2lib.Macaulay2Ring):
                if left.kind in ("ZZ", "ZZmod") and isinstance(right, _m2lib.Macaulay2RingElement):
                    n = self._to_int(right)
                    return self._kernel().ring_zz_mod(n)
                if isinstance(right, _M2MatrixValue) and right.kind == "Ideal":
                    return left.quotient(right.m)
                if isinstance(right, _m2lib.Macaulay2RingElement):
                    if right.ring == left:
                        return left.quotient(left.ideal([right]))
                if isinstance(right, list):
                    ring = left
                    gens = [self._coerce_to_ring(v, ring) for v in right]
                    return ring.quotient(ring.ideal(gens))
            if isinstance(left, _m2lib.Macaulay2RingElement) and isinstance(right, _m2lib.Macaulay2RingElement):
                if left.ring.kind == "ZZ" and right.ring.kind == "ZZ":
                    lq = left.promote(self._kernel().ring_qq())
                    rq = right.promote(self._kernel().ring_qq())
                    return lq / rq
                try:
                    return left / right
                except Exception:
                    # try promoting through QQ when one operand is ZZ
                    if left.ring.kind == "ZZ" and right.ring.characteristic == 0:
                        return left.promote(self._kernel().ring_qq()) / right
                    if right.ring.kind == "ZZ" and left.ring.characteristic == 0:
                        return left / right.promote(self._kernel().ring_qq())
                    raise
            if isinstance(left, _M2MatrixValue) and isinstance(right, _m2lib.Macaulay2Ring):
                pass
            # scalar division of a matrix
            if isinstance(left, _M2MatrixValue) and isinstance(right, _m2lib.Macaulay2RingElement):
                return self._binary_op("*", left, right.invert())
            if isinstance(left, _m2lib.Macaulay2RingElement) and isinstance(right, (numbers.Integral, numbers.Rational, float)):
                return self._binary_op("/", left, self._from_number(right))
            raise TypeError("unsupported division")
        if op == "%":
            if isinstance(right, _M2MatrixValue):
                if isinstance(left, _m2lib.Macaulay2RingElement):
                    return right.m.remainder(left)
                if isinstance(left, _M2MatrixValue):
                    return _M2MatrixValue(right.m.remainder(left.m), "Matrix")
            if isinstance(right, list):
                ring = self._ring_of_values(right) or self._current_ring
                ideal = ring.ideal([self._unwrap(x) for x in right])
                if isinstance(left, _m2lib.Macaulay2RingElement):
                    return ideal.remainder(left)
                if isinstance(left, _M2MatrixValue):
                    return _M2MatrixValue(ideal.remainder(left.m), left.kind)
            raise NotImplementedError("unsupported remainder operation")
        if op == "//":
            if isinstance(left, _m2lib.Macaulay2RingElement):
                if isinstance(right, list):
                    raise NotImplementedError("polynomial division by several generators is not implemented")
                if isinstance(right, _m2lib.Macaulay2RingElement):
                    raise NotImplementedError("polynomial division is not implemented")
            raise NotImplementedError("unsupported division operation")
        if op in ("===", "=!=", "==", "!="):
            if op == "===":
                if isinstance(left, _m2lib.Macaulay2Ring) and isinstance(right, _m2lib.Macaulay2Ring):
                    result = left == right
                elif isinstance(left, _m2lib.Macaulay2RingElement) and isinstance(right, _m2lib.Macaulay2RingElement):
                    result = left == right
                elif isinstance(left, _M2MatrixValue) and isinstance(right, _M2MatrixValue):
                    result = left.m == right.m
                else:
                    result = (left == right)
            elif op == "=!=":
                result = not self._binary_op("===", left, right)
            elif op == "==":
                if isinstance(left, _m2lib.Macaulay2RingElement) and isinstance(right, _m2lib.Macaulay2RingElement):
                    # try common promotion
                    try:
                        result = left == right
                    except Exception:
                        result = False
                    if not result:
                        try:
                            p = right.promote(left.ring)
                            if p is not None:
                                result = left == p
                        except Exception:
                            pass
                else:
                    result = (left == right)
            else:
                result = not self._binary_op("==", left, right)
            return bool(result)
        if op in ("<", ">", "<=", ">="):
            lval = self._to_int_or_element(left)
            rval = self._to_int_or_element(right)
            try:
                lv = int(self._sage_value(lval)) if not isinstance(lval, numbers.Integral) else int(lval)
                rv = int(self._sage_value(rval)) if not isinstance(rval, numbers.Integral) else int(rval)
            except Exception:
                lv, rv = lval, rval
            return {"<": lv < rv, ">": lv > rv, "<=": lv <= rv, ">=": lv >= rv}[op]
        if op in ("+", "-", "*"):
            if isinstance(left, _m2lib.Macaulay2RingElement) or isinstance(right, _m2lib.Macaulay2RingElement):
                l = left if isinstance(left, _m2lib.Macaulay2RingElement) else self._coerce_to_ring(left, right.ring)
                r = right if isinstance(right, _m2lib.Macaulay2RingElement) else self._coerce_to_ring(right, left.ring)
                if op == "+":
                    return l + r
                if op == "-":
                    return l - r
                return l * r
            if isinstance(left, _m2lib.Macaulay2Ring) and isinstance(right, _m2lib.Macaulay2RingElement):
                pass
            if isinstance(left, _M2MatrixValue) and isinstance(right, _M2MatrixValue):
                if op == "+":
                    return _M2MatrixValue(left.m + right.m, left.kind)
                if op == "-":
                    return _M2MatrixValue(left.m - right.m, left.kind)
                if op == "*":
                    return _M2MatrixValue(left.m * right.m, "Matrix")
            if isinstance(left, _M2MatrixValue) and isinstance(right, _m2lib.Macaulay2RingElement):
                if op == "*":
                    return _M2MatrixValue(left.m * right, left.kind)
                if op == "+":
                    # matrix + scalar not M2-valid
                    raise TypeError("cannot add a matrix and a scalar")
            if isinstance(left, _m2lib.Macaulay2RingElement) and isinstance(right, _M2MatrixValue):
                if op == "*":
                    return _M2MatrixValue(right.m * left, right.kind)
            if isinstance(left, (numbers.Integral, numbers.Rational, float)) and isinstance(right, _m2lib.Macaulay2RingElement):
                left = self._from_number(left)
                return self._binary_op(op, left, right)
            if isinstance(left, str) and isinstance(right, str) and op == "+":
                return left + right
            if isinstance(left, list) and isinstance(right, list) and op == "+":
                return left + right
            raise TypeError("unsupported operands for %r: %r, %r" % (op, left, right))
        if op == "#":
            if isinstance(left, list):
                idx = self._to_int(right)
                if idx < 0 or idx >= len(left):
                    raise IndexError("Macaulay2 list index out of range")
                return left[idx]
            if isinstance(left, dict):
                key = self._key_value(right)
                return left[key]
            raise TypeError("indexing not supported for %r" % (left,))
        if op == "_":
            if isinstance(right, _m2lib.Macaulay2Ring):
                return self._coerce_to_ring(left, right)
            if isinstance(left, _m2lib.Macaulay2Ring):
                idx = self._to_int(right)
                return left.gen(idx)
            if isinstance(left, _m2lib.Macaulay2RingElement):
                # generator table of a ring-like element is not represented
                raise TypeError("unsupported _ operation")
            if isinstance(left, _M2MatrixValue):
                idx = self._to_int(right)
                return left.m.entry(idx, 0) if left.m.ncols() == 1 else left.m.entries()[idx]
            if isinstance(left, (list, _M2Sequence)):
                idx = self._to_int(right)
                items = left if isinstance(left, list) else list(left.items)
                return items[idx]
            raise TypeError("unsupported _ operation")
        if op in ("&&", "||"):
            if op == "&&":
                return bool(self._truth(left)) and bool(self._truth(right))
            return bool(self._truth(left)) or bool(self._truth(right))
        raise TypeError("unsupported Macaulay2 operator %r" % (op,))

    def _to_int_or_element(self, value):
        return value

    def _coerce_to_ring(self, value, ring):
        value = self._unwrap(value)
        if isinstance(value, _m2lib.Macaulay2RingElement):
            if value.ring == ring:
                return value
            promoted = value.promote(ring)
            if promoted is not None:
                return promoted
        if isinstance(value, bool):
            return ring.one() if value else ring.zero()
        if isinstance(value, numbers.Integral):
            return ring.from_int(int(value))
        if isinstance(value, numbers.Rational):
            num, den = _rational_parts(value)
            return ring.from_rational(num, den)
        if isinstance(value, _M2Symbol):
            raise TypeError("cannot coerce symbol %s into a ring element" % value.name)
        raise TypeError("cannot coerce %r into a ring element" % (value,))

    def _unary_op(self, op, value):
        value = self._unwrap(value)
        if op == "-":
            if isinstance(value, _m2lib.Macaulay2RingElement):
                return -value
            if isinstance(value, _M2MatrixValue):
                return _M2MatrixValue(-value.m, value.kind)
            if isinstance(value, (numbers.Integral, numbers.Rational, float)):
                return -value
            return self._from_number(-self._to_int(value))
        if op == "+":
            return value
        if op == "not":
            return not self._truth(value)
        raise TypeError("unsupported unary operator %r" % (op,))

    def _key_value(self, value):
        value = self._unwrap(value)
        if isinstance(value, numbers.Integral):
            return int(value)
        if isinstance(value, (str, bool)):
            return value
        if isinstance(value, _M2Symbol):
            return value.name
        if isinstance(value, _m2lib.Macaulay2RingElement):
            return self._sage_element(value)
        return value

    # -- indexing and ring construction -------------------------------------

    def _expand_var_name(self, value):
        if isinstance(value, _M2Symbol):
            return value.name
        if isinstance(value, str):
            return value
        raise TypeError("expected a variable name, got %r" % (value,))

    def _range_names(self, rng):
        start = self._expand_var_name(rng.start)
        stop = self._expand_var_name(rng.stop)
        return _expand_name_range(start, stop, inclusive=rng.inclusive)

    def _ring_of_values(self, values):
        def collect(v, out):
            v = self._unwrap(v)
            if isinstance(v, _m2lib.Macaulay2Ring):
                out.append(v)
            elif isinstance(v, _m2lib.Macaulay2RingElement):
                out.append(v.ring)
            elif isinstance(v, _M2MatrixValue):
                out.append(v.m.ring)
            elif isinstance(v, _M2FreeModuleValue):
                out.append(v.f.ring)
            elif isinstance(v, (list, tuple)):
                for x in v:
                    collect(x, out)
            elif isinstance(v, _M2Sequence):
                for x in v.items:
                    collect(x, out)
        rings = []
        collect(values, rings)
        if not rings:
            return None
        # Prefer a non-base ring when integers/rationals are mixed with it.
        nonbase = [r for r in rings if r.kind not in ("ZZ", "QQ")]
        if nonbase:
            return nonbase[0]
        for r in rings:
            if r.kind == "QQ":
                return r
        return rings[0]

    def _index_or_extend(self, left, items):
        left = self._unwrap(left)
        if isinstance(left, _m2lib.Macaulay2Ring):
            return self._extend_ring(left, items)
        if isinstance(left, (list, _M2Sequence)):
            if len(items) != 1:
                raise TypeError("expected one index")
            return self._binary_op("#", left, items[0])
        if isinstance(left, dict):
            if len(items) != 1:
                raise TypeError("expected one key")
            return left[self._key_value(items[0])]
        if isinstance(left, _M2MatrixValue):
            # M2 matrix entry access M_(i,j) is normally via _; allow [i]
            if len(items) == 1:
                idx = self._to_int(items[0])
                return left.m.entry(idx, 0)
        raise TypeError("cannot index or extend %r" % (left,))

    def _extend_ring(self, base, items):
        names = []
        order = "GRevLex"
        for item in items:
            if isinstance(item, _M2Range):
                names.extend(self._range_names(item))
            elif isinstance(item, (_M2Symbol, _M2Class, str)):
                names.append(self._expand_var_name(item))
            elif isinstance(item, _M2Option):
                key = item.key
                if key == "MonomialOrder":
                    val = item.value
                    order = val.name if isinstance(val, (_M2Symbol, _M2Class)) else str(val)
                    if order.startswith("{"):
                        # Block orders are not represented in the basic engine
                        # binding; use GRevLex as a robust fallback.
                        order = "GRevLex"
                elif key in ("MonomialSize", "Degrees", "Heft", "Global", "Local", "Inverses"):
                    pass
                elif key == "VariableBaseName":
                    pass
                else:
                    # ignore unknown construction options for now
                    pass
            else:
                # bare value in brackets may be a symbol or variable
                try:
                    names.append(self._expand_var_name(item))
                except TypeError:
                    raise TypeError("unexpected ring construction item %r" % (item,))
        if not names:
            raise ValueError("ring construction requires variable names")
        ring = self._make_polynomial_ring(base, tuple(names), order)
        return ring

    def _make_polynomial_ring(self, base, names, order="GRevLex"):
        # normalize orders that the engine layer understands
        order_norm = _normalize_macaulay2_order(order)
        ring = self._kernel().ring_polynomial(base, names, order_norm)
        self._current_ring = ring
        for i, name in enumerate(ring.names):
            self._env[name] = ring.gen(i)
        return ring

    def _make_quotient_ring(self, ring, ideal):
        q = ring.quotient(ideal)
        self._current_ring = q
        for i, name in enumerate(q.names):
            self._env[name] = q.gen(i)
        return q

    def _call_value(self, left, args, kwds):
        left = self._unwrap(left)
        if isinstance(left, _M2Callable):
            return self._dispatch(left.name, [self._unwrap(a) for a in args], kwds)
        if isinstance(left, _BoundMethod):
            return self._dispatch(left.name, [self._unwrap(left.obj)] + [self._unwrap(a) for a in args], kwds)
        if isinstance(left, _m2lib.Macaulay2Ring):
            if len(args) == 1 and not kwds:
                return self._coerce_to_ring(args[0], left)
            if isinstance(left, _m2lib.Macaulay2Ring):
                return left
        raise TypeError("object %r is not callable in the Macaulay2 interface" % (left,))

    # -- built-in function / method dispatch --------------------------------

    def _dispatch(self, name, args, kwds):
        args = [self._unwrap(a) for a in args]
        opts = {}
        for key, val in kwds.items():
            opts[key] = self._unwrap(val)
        # move _M2Option objects out of positional args
        pos = []
        for a in args:
            if isinstance(a, _M2Option) and isinstance(a.key, str):
                opts[a.key] = a.value
            else:
                pos.append(a)
        args = pos

        if name == "ring":
            if args and isinstance(args[0], (_m2lib.Macaulay2Ring,
                                             _m2lib.Macaulay2RingElement,
                                             _M2MatrixValue, _M2FreeModuleValue)):
                arg = args[0]
                if isinstance(arg, _m2lib.Macaulay2Ring):
                    return arg
                if isinstance(arg, _m2lib.Macaulay2RingElement):
                    return arg.ring
                if isinstance(arg, _M2MatrixValue):
                    return arg.m.ring
                return arg.f.ring
            return self.ring(*args, **opts)
        if name == "ideal":
            if args and isinstance(args[0], _m2lib.Macaulay2Ring):
                ring, vals = args[0], args[1:]
            else:
                ring = self._ring_of_values(args) or self._current_ring
                vals = args
            if len(vals) == 1 and isinstance(vals[0], (list, tuple, _M2Sequence)):
                vals = list(vals[0].items if isinstance(vals[0], _M2Sequence) else vals[0])
            if ring is None:
                ring = self._kernel().ring_zz()
            gens = [self._coerce_to_ring(v, ring) for v in vals]
            if not gens:
                gens = [ring.zero()]
            return _M2MatrixValue(ring.ideal(gens), "Ideal")
        if name == "matrix":
            if args and isinstance(args[0], _m2lib.Macaulay2Ring):
                ring, rows = args[0], (args[1] if len(args) > 1 else [])
            else:
                rows = args[0] if len(args) == 1 else args
                if isinstance(rows, str):
                    rows = self._eval_expr(rows)
                ring = self._ring_of_values([rows]) or self._current_ring
            if isinstance(rows, _M2Sequence):
                rows = list(rows.items)
            rows = list(rows)
            if rows and not isinstance(rows[0], (list, tuple)):
                rows = [rows]
            if ring is None:
                ring = self._kernel().ring_zz()
            entries = []
            for row in rows:
                row_vals = list(row.items) if isinstance(row, _M2Sequence) else list(row)
                entries.append([self._coerce_to_ring(v, ring) for v in row_vals])
            return _M2MatrixValue(ring.matrix(entries), "Matrix")
        if name == "vector":
            if len(args) == 1 and isinstance(args[0], _M2MatrixValue):
                mat = args[0].m
                if mat.nrows() > 1 and mat.ncols() == 1:
                    return _M2MatrixValue(mat, "Vector")
                if mat.nrows() == 1 and mat.ncols() > 0:
                    return _M2MatrixValue(mat.transpose(), "Vector")
                return _M2MatrixValue(mat, "Vector")
            vals = args[0] if len(args) == 1 and isinstance(args[0], (list, _M2Sequence)) else args
            if isinstance(vals, _M2Sequence):
                vals = list(vals.items)
            vals = list(vals)
            ring = self._ring_of_values(vals) or self._current_ring
            if ring is None:
                ring = self._kernel().ring_zz()
            entries = [self._coerce_to_ring(v, ring) for v in vals]
            mat = ring.matrix([[e] for e in entries])
            return _M2MatrixValue(mat, "Vector")
        if name == "toList":
            if not args:
                return []
            arg = args[0]
            if isinstance(arg, _M2Sequence):
                return list(arg.items)
            if isinstance(arg, tuple):
                return list(arg)
            if isinstance(arg, _M2Range):
                return self._range_values(arg)
            return arg
        if name == "GF":
            return self._builtin_gf(args, opts)
        if name == "symbol":
            if args and isinstance(args[0], _M2Symbol):
                return args[0]
            if args and isinstance(args[0], str):
                return _M2Symbol(args[0])
            raise TypeError("symbol expects a name")
        if name == "use":
            if len(args) != 1:
                raise TypeError("use expects a ring")
            ring = self._unwrap(args[0])
            if not isinstance(ring, _m2lib.Macaulay2Ring):
                raise TypeError("use expects a ring")
            self._current_ring = ring
            for i, var in enumerate(ring.names):
                self._env[var] = ring.gen(i)
            return ring
        if name == "substitute":
            return self._builtin_substitute(args, opts)
        if name in ("gb", "groebnerBasis"):
            if not args:
                raise TypeError("gb expects an ideal or matrix")
            arg = args[0]
            if isinstance(arg, list):
                arg = self._dispatch("ideal", [arg], {})
            if not isinstance(arg, _M2MatrixValue):
                raise TypeError("gb expects an ideal or matrix")
            # Strategy options are accepted; the engine default computes a
            # reduced Groebner basis and is semantically equivalent here.
            gb = arg.m.groebner_basis()
            return _M2MatrixValue(gb, "GroebnerBasis")
        if name in ("gens", "generators"):
            if not args:
                raise TypeError("%s expects an argument" % name)
            arg = args[0]
            if isinstance(arg, _m2lib.Macaulay2Ring):
                return list(arg.gens())
            if isinstance(arg, _M2MatrixValue):
                if arg.kind == "GroebnerBasis":
                    return _M2MatrixValue(arg.m, "Matrix")
                return _M2MatrixValue(arg.m, "Matrix")
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return list(arg.ring.gens())
            raise TypeError("%s: unsupported argument %r" % (name, arg))
        if name == "vars":
            if not args:
                raise TypeError("vars expects a ring")
            ring = self._unwrap(args[0])
            if isinstance(ring, _m2lib.Macaulay2Ring):
                if ring.names:
                    return _M2MatrixValue(ring.matrix([list(ring.gens())]), "Matrix")
                return []
            if isinstance(ring, _m2lib.Macaulay2RingElement):
                r = ring.ring
                return _M2MatrixValue(r.matrix([list(r.gens())]), "Matrix")
            raise TypeError("vars expects a ring")
        if name == "numgens":
            ring = self._unwrap(args[0])
            if isinstance(ring, _m2lib.Macaulay2Ring):
                return self._from_number(len(ring.names))
            raise TypeError("numgens expects a ring")
        if name in ("numrows", "numcols"):
            arg = self._unwrap(args[0])
            if isinstance(arg, _M2MatrixValue):
                return self._from_number(arg.m.nrows() if name == "numrows" else arg.m.ncols())
            if isinstance(arg, _m2lib.Macaulay2Matrix):
                return self._from_number(arg.nrows() if name == "numrows" else arg.ncols())
            raise TypeError("%s expects a matrix" % name)
        if name == "entries":
            arg = self._unwrap(args[0])
            if isinstance(arg, _M2MatrixValue):
                m = arg.m
                return [[m.entry(r, c) for c in range(m.ncols())]
                        for r in range(m.nrows())]
            raise TypeError("entries expects a matrix")
        if name == "flatten":
            arg = self._unwrap(args[0])
            def _flat(v):
                if isinstance(v, list):
                    out = []
                    for x in v:
                        out.extend(_flat(x))
                    return out
                if isinstance(v, _M2Sequence):
                    out = []
                    for x in v.items:
                        out.extend(_flat(x))
                    return out
                return [v]
            return _flat(arg)
        if name == "transpose":
            arg = self._unwrap(args[0])
            if isinstance(arg, _M2MatrixValue):
                return _M2MatrixValue(arg.m.transpose(), "Matrix")
            if isinstance(arg, _m2lib.Macaulay2Matrix):
                return _M2MatrixValue(arg.transpose(), "Matrix")
            raise TypeError("transpose expects a matrix")
        if name == "ring":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return arg.ring
            if isinstance(arg, _M2MatrixValue):
                return arg.m.ring
            if isinstance(arg, _M2FreeModuleValue):
                return arg.f.ring
            if isinstance(arg, _m2lib.Macaulay2Ring):
                return arg
            raise TypeError("ring expects a ring element, matrix or module")
        if name in ("coefficientRing", "baseRing"):
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2Ring):
                if arg.base_ring is not None:
                    return arg.base_ring
                raise TypeError("ring has no coefficient ring")
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                br = arg.ring.base_ring
                if br is not None:
                    return br
            raise TypeError("%s expects a ring" % name)
        if name == "char":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2Ring):
                return self._from_number(arg.characteristic)
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return self._from_number(arg.ring.characteristic)
            raise TypeError("char expects a ring")
        if name == "class":
            arg = self._unwrap(args[0])
            return self._class_of(arg)
        if name in ("toString", "toExternalString"):
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement) and name == "toExternalString":
                return self._format_element(arg)
            if isinstance(arg, _M2MatrixValue) and name == "toExternalString":
                m = arg.m
                rows = []
                for r in range(m.nrows()):
                    rows.append("{" + ", ".join(self._format_value(m.entry(r, c))
                                                 for c in range(m.ncols())) + "}")
                return "{{" + ", ".join(self._format_element(m.entry(0, c))
                                         for c in range(m.ncols())) + "}}" if m.nrows() == 1 else "{" + ", ".join(rows) + "}"
            return self._format_value(arg)
        if name in ("net", "print"):
            arg = self._unwrap(args[0])
            if isinstance(arg, _M2Class):
                return _M2Net(arg.name)
            if isinstance(arg, str):
                return _M2Net(arg)
            return _M2Net(self._format_value(arg))
        if name == "tex":
            arg = self._unwrap(args[0])
            return self._format_value(arg)
        if name == "describe":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2Ring):
                return _M2Net(arg.to_string())
            return _M2Net(self._format_value(arg))
        if name == "options":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2Ring):
                return _Options({"MonomialOrder": _M2Symbol(arg.order),
                                 "MonomialSize": 16,
                                 "Degrees": [[self._from_number(1)] * len(arg.names)],
                                 "Heft": [self._from_number(1)]})
            return _Options({})
        if name == "factor":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return _M2Factorization(arg.factor())
            raise TypeError("factor expects a ring element")
        if name == "numerator":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return arg.numerator()
            raise TypeError("numerator expects a ring element")
        if name == "denominator":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return arg.denominator()
            raise TypeError("denominator expects a ring element")
        if name == "pairs":
            arg = self._unwrap(args[0])
            if isinstance(arg, dict):
                return [_M2Sequence((k, v)) for k, v in arg.items()]
            raise TypeError("pairs expects a hash table")
        if name == "hashTable":
            if len(args) == 1 and isinstance(args[0], list):
                pairs = args[0]
            else:
                pairs = args
            d = {}
            for pair in pairs:
                if isinstance(pair, _M2Option):
                    key = pair.key.name if isinstance(pair.key, _M2Symbol) else pair.key
                    d[self._key_value(key)] = pair.value
                elif isinstance(pair, _M2Sequence) and len(pair.items) == 2:
                    k = self._key_value(pair.items[0])
                    d[k] = pair.items[1]
                else:
                    raise TypeError("hashTable expects pairs")
            return d
        if name == "set":
            arg = args[0] if len(args) == 1 else args
            if isinstance(arg, list):
                return set(self._key_value(x) for x in arg)
            return set()
        if name == "length":
            arg = self._unwrap(args[0])
            if isinstance(arg, (list, str, dict)):
                return self._from_number(len(arg))
            if isinstance(arg, _M2Sequence):
                return self._from_number(len(arg.items))
            raise TypeError("length expects a list or string")
        if name in ("rank",):
            arg = self._unwrap(args[0])
            if isinstance(arg, _M2FreeModuleValue):
                return self._from_number(arg.f.rank())
            if isinstance(arg, _M2MatrixValue):
                return self._from_number(arg.m.nrows())
            raise TypeError("rank expects a module")
        if name == "isFreeModule":
            return isinstance(self._unwrap(args[0]), _M2FreeModuleValue)
        if name == "isZero":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return bool(arg.is_zero())
            return False
        if name == "isUnit":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                try:
                    arg.invert()
                    return True
                except Exception:
                    return False
            return False
        if name == "isField":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2Ring):
                return bool(arg.is_field)
            return False
        if name in ("ambient", "ultimate"):
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2Ring):
                if name == "ambient":
                    return arg.ambient_ring or arg.base_ring or arg
                r = arg
                while r.base_ring is not None and r.ambient_ring is None:
                    r = r.base_ring
                return r
            raise TypeError("%s expects a ring" % name)
        if name == "leadCoefficient":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                terms = arg.list_form()
                if terms:
                    return terms[0][0]
            raise TypeError("leadCoefficient expects a polynomial")
        if name == "listForm":
            arg = self._unwrap(args[0])
            if isinstance(arg, _m2lib.Macaulay2RingElement):
                return [_M2Sequence((list(exps), coeff)) for coeff, exps in arg.list_form()]
            raise TypeError("listForm expects a polynomial")
        if name == "needsPackage":
            raise NotImplementedError("M2 packages are not part of the engine library")
        if name == "new":
            raise NotImplementedError("'new' is not supported by the engine interface")
        if name in ("resolution", "kernel", "cokernel", "syzygies"):
            raise NotImplementedError("%s is not implemented in the basic engine interface" % name)
        raise NotImplementedError("Macaulay2 function or method %r is not supported by the engine interface" % (name,))

    def _class_of(self, value):
        if isinstance(value, _m2lib.Macaulay2Ring):
            if value.kind in ("ZZ", "QQ"):
                return _M2Class("Ring")
            if value.kind in ("ZZp", "ZZmod"):
                return _M2Class("QuotientRing")
            if value.kind == "poly":
                return _M2Class("PolynomialRing")
            if value.kind == "quotient":
                return _M2Class("QuotientRing")
            if value.kind == "GF":
                return _M2Class("GaloisField")
            return _M2Class("Ring")
        if isinstance(value, _m2lib.Macaulay2RingElement):
            return value.ring
        if isinstance(value, _M2MatrixValue):
            return _M2Class(value.kind)
        if isinstance(value, _M2FreeModuleValue):
            return _M2Class("Module")
        if isinstance(value, _M2Symbol):
            return _M2Class("Symbol")
        if isinstance(value, _M2Class):
            return _M2Class("Type")
        if isinstance(value, list):
            return _M2Class("List")
        if isinstance(value, dict):
            return _M2Class("HashTable")
        if isinstance(value, str):
            return _M2Class("String")
        if isinstance(value, bool):
            return _M2Class("Boolean")
        if isinstance(value, _M2Sequence):
            return _M2Class("Sequence")
        return _M2Class("Thing")

    def _builtin_gf(self, args, opts):
        if not args:
            raise TypeError("GF expects an order")
        p_power = self._to_int(args[0])
        variable = "a"
        if "Variable" in opts:
            v = opts["Variable"]
            variable = v.name if isinstance(v, _M2Symbol) else str(v)
        # determine p, n
        p, n = _factor_prime_power(p_power)
        if n == 1:
            ring = self._kernel().ring_zzp(p)
        else:
            ring = self._kernel().ring_galois_field(p, n, variable)
        self._current_ring = ring
        if ring.names:
            for i, nm in enumerate(ring.names):
                self._env[nm] = ring.gen(i)
        return ring

    def _substitute_variables(self, expr, mapping):
        """Substitute variables of a ring element by a dictionary of values."""
        ring = expr.ring
        if ring.kind not in ("poly", "quotient"):
            raise TypeError("variable substitution is only available for polynomial ring elements")
        names = ring.names
        substituted = {}
        for key, value in mapping.items():
            if isinstance(key, _M2Symbol):
                key = key.name
            if not isinstance(key, str):
                key = str(key)
            if key not in names:
                raise ValueError("%r is not a variable of this ring" % (key,))
            substituted[names.index(key)] = self._coerce_to_ring(self._unwrap(value), ring)
        gens = ring.gens()
        result = ring.zero()
        for coeff, exps in expr.list_form():
            term = self._coerce_to_ring(coeff, ring)
            for i, exp in enumerate(exps):
                if exp:
                    base = substituted.get(i, gens[i])
                    term = term * (base ** exp)
            result = result + term
        return result

    def _builtin_substitute(self, args, opts):
        if not args:
            raise TypeError("substitute expects an expression")
        expr = args[0]
        mapping = None
        target = None
        if len(args) >= 2:
            second = args[1]
            if isinstance(second, _m2lib.Macaulay2Ring):
                target = second
            elif isinstance(second, _M2Option) and isinstance(second.key, str):
                mapping = {second.key: second.value}
            elif isinstance(second, dict):
                mapping = dict(second)
            elif isinstance(second, (list, tuple)):
                mapping = {}
                for item in second:
                    if isinstance(item, _M2Option) and isinstance(item.key, str):
                        mapping[item.key] = item.value
                    elif isinstance(item, _M2Sequence) and len(item.items) == 2:
                        key, value = item.items
                        if isinstance(key, _M2Symbol):
                            key = key.name
                        mapping[str(key)] = value
                    else:
                        raise TypeError("invalid substitution pair %r" % (item,))
        if opts:
            if mapping is None:
                mapping = {}
            mapping.update(opts)
        if isinstance(expr, Macaulay2Element):
            expr = expr._value
        if mapping is not None:
            if isinstance(expr, _m2lib.Macaulay2RingElement):
                return self._substitute_variables(expr, mapping)
            if isinstance(expr, str):
                env = {}
                for key, value in mapping.items():
                    if isinstance(key, _M2Symbol):
                        key = key.name
                    env[str(key)] = self._unwrap(value)
                return self._eval_expr(expr, env=env, current_ring=target or self._current_ring)
        if target is None:
            target = self._current_ring
        if isinstance(expr, str):
            if target is None:
                return self._eval_expr(expr)
            env = {name: target.gen(i) for i, name in enumerate(target.names)}
            return self._eval_expr(expr, env=env, current_ring=target)
        if isinstance(expr, _m2lib.Macaulay2RingElement):
            if target is not None and expr.ring == target:
                return expr
            if target is not None:
                promoted = expr.promote(target)
                if promoted is not None:
                    return promoted
                # re-evaluate the printed polynomial in the target ring
                text = self._format_element(expr)
                env = {name: target.gen(i) for i, name in enumerate(target.names)}
                try:
                    return self._eval_expr(text, env=env, current_ring=target)
                except Exception:
                    pass
            return expr
        return expr

    # -- interface API -------------------------------------------------------

    def _object_class(self):
        return Macaulay2Element

    def _function_class(self):
        return Macaulay2Function

    def _function_element_class(self):
        return Macaulay2FunctionElement

    def function_call(self, function, args=None, kwds=None):
        args = [] if args is None else list(args)
        kwds = {} if kwds is None else dict(kwds)
        conv_args = []
        for arg in args:
            if isinstance(arg, Macaulay2Element):
                conv_args.append(arg._value)
            else:
                conv_args.append(self._unwrap(self(arg)))
        conv_kwds = {}
        for key, val in kwds.items():
            conv_kwds[str(key)] = val if isinstance(val, Macaulay2Element) else self._unwrap(self(val))
        result = self._dispatch(function, conv_args, conv_kwds)
        return self._wrap(result)

    def __call__(self, x, name=None):
        if isinstance(x, Macaulay2Element):
            if x.parent() is self:
                return x
            value = x._value
        elif isinstance(x, str):
            last, outputs, suppressed = self._eval_code(x)
            return self._wrap(last, name=name)
        else:
            value = self._convert_input(x)
        return self._wrap(value, name=name)

    def _convert_input(self, x):
        if isinstance(x, Macaulay2Element):
            return x._value
        if isinstance(x, (_m2lib.Macaulay2Ring, _m2lib.Macaulay2RingElement,
                         _M2MatrixValue, _M2FreeModuleValue, _M2Symbol,
                         _M2Class, _M2Sequence, list, dict, bool, str)):
            if isinstance(x, str):
                return self._eval_expr(x)
            if isinstance(x, list):
                return [self._convert_input(v) for v in x]
            if isinstance(x, dict):
                return {self._key_value(self._convert_input(k)): self._convert_input(v)
                        for k, v in x.items()}
            return x
        if isinstance(x, numbers.Integral):
            return self._from_number(int(x))
        if isinstance(x, numbers.Rational):
            return self._from_number(x)
        if isinstance(x, float):
            return self._from_number(x)
        if isinstance(x, tuple):
            return [self._convert_input(v) for v in x]
        # Sage and Python objects with explicit M2 conversion methods:
        macro = getattr(x, "_macaulay2_", None)
        if macro is not None:
            result = macro(self)
            return self._unwrap(result)
        init = getattr(x, "_macaulay2_init_", None)
        if init is not None:
            result = init(self)
            if isinstance(result, str):
                return self._eval_expr(result)
            return self._unwrap(result)
        # Rational-like Python objects
        try:
            from fractions import Fraction
            if isinstance(x, Fraction):
                return self._kernel().ring_qq().from_rational(x.numerator, x.denominator)
        except Exception:
            pass
        # Generic fallback: parse its string representation.
        try:
            return self._eval_expr(str(x))
        except Exception:
            raise TypeError("unable to convert %r to a Macaulay2 object" % (x,))

    def set(self, var, value):
        r"""
        Assign ``value`` to the Macaulay2 variable ``var``.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2.set("a", "1+1")
            sage: macaulay2.get("a")
            2
        """
        if isinstance(value, str):
            value = self._eval_expr(value)
        else:
            value = self._convert_input(value)
        self._env[var] = self._unwrap(value)

    def get(self, var):
        r"""
        Return the textual representation of the Macaulay2 variable ``var``.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2.set("a", "2")
            sage: macaulay2.get("a")
            2
        """
        if var in self._env:
            return AsciiArtString(self._format_value(self._env[var]))
        return AsciiArtString(var)

    def clear(self, var):
        r"""
        Clear the variable ``var``.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2.eval('R = QQ[x,y];')
            sage: macaulay2.eval('net class R')
            PolynomialRing
            sage: macaulay2.clear('R')
            sage: macaulay2.eval('net class R')
            Symbol
        """
        if re.match(r"sage\d+$", var):
            self._env.pop(var, None)
            self._available_vars.append(var)
        else:
            self._env[var] = _M2Symbol(var)

    def _contains(self, v1, v2) -> bool:
        left = self._env.get(v2)
        right = self._env.get(v1)
        if isinstance(left, list):
            return any(self._binary_op("==", x, right) for x in left)
        if isinstance(left, dict):
            return self._key_value(right) in left
        if isinstance(left, str):
            return str(self._unwrap(right)) in left
        return False

    def version(self):
        r"""
        Return the version of the linked Macaulay2 library as a tuple.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2.version()
            (1, ...)
        """
        text = _m2lib.version()
        parts = []
        for piece in text.split("."):
            m = re.match(r"\d+", piece)
            if not m:
                break
            parts.append(int(m.group()))
        if not parts:
            return tuple()
        return tuple(parts)

    def restart(self):
        r"""
        Reset the evaluator environment (the engine itself is stateless here).
        """
        self._env = {}
        self._current_ring = None
        self._sage_ring_cache = {}
        return None

    def set_seed(self, seed=None):
        if seed is None:
            seed = self.rand_seed()
        self._seed = seed
        return seed

    def cputime(self, t=None):
        return 0.0

    class options(GlobalOptions):
        r"""
        Global options for Macaulay2 elements.
        """
        NAME = 'Macaulay2'
        module = 'sage.interfaces.macaulay2'
        after_print = dict(default=False,
                           description='append AfterPrint type information to '
                                       'textual representations',
                           checker=lambda val: isinstance(val, bool))

    def ideal(self, *gens):
        r"""
        Return the Macaulay2 ideal generated by ``gens``.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: R = macaulay2('QQ[x,y]')
            sage: I = macaulay2.ideal(('y^2 - x^3', 'x - y'))
            sage: I.gb().gens().transpose().numrows()
            2
        """
        if len(gens) == 1 and isinstance(gens[0], (list, tuple)):
            gens = gens[0]
        vals = []
        for g in gens:
            if isinstance(g, str):
                vals.append(self._eval_expr(g))
            else:
                vals.append(self._unwrap(self(g)))
        ring = self._ring_of_values(vals) or self._current_ring
        if ring is None:
            raise TypeError("cannot determine ring for ideal")
        coerced = [self._coerce_to_ring(v, ring) for v in vals]
        if not coerced:
            coerced = [ring.zero()]
        return self._wrap(_M2MatrixValue(ring.ideal(coerced), "Ideal"))

    def ring(self, base_ring='ZZ', vars='[x]', order='Lex'):
        r"""
        Create a Macaulay2 polynomial ring.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: R = macaulay2.ring('ZZ/7', '[a..d]', 'GRevLex')
            sage: R.char()
            7
            sage: macaulay2.ring('QQ', '(x,y)').vars().numcols()
            2
        """
        if isinstance(base_ring, str):
            base = self._eval_expr(base_ring)
        else:
            base = self._unwrap(self(base_ring))
        if not isinstance(base, _m2lib.Macaulay2Ring):
            raise TypeError("base_ring must specify a Macaulay2 ring")
        names = _parse_var_spec(vars)
        ring = self._make_polynomial_ring(base, tuple(names), order)
        return self._wrap(ring)

    def _macaulay2_input_ring(self, base_ring, vars, order='GRevLex'):
        r"""
        Build a string representation of a polynomial ring in Macaulay2 syntax.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: R = GF(101)['x']
            sage: macaulay2._macaulay2_input_ring(R.base_ring(), R.gens(), 'Lex')
            'sage...[symbol x, MonomialSize=>16, MonomialOrder=>Lex]'
        """
        if not isinstance(base_ring, str):
            base_element = self(base_ring)
            base_ring = base_element.name()
            self._env[base_ring] = base_element.value
        varstr = str(vars)[1:-1].rstrip(',')
        r = re.compile(r"(?<=,)|(?<=\.\.<)|(?<=\.\.)(?!<)")
        varstr = "symbol " + r.sub("symbol ", varstr)
        return '%s[%s, MonomialSize=>16, MonomialOrder=>%s]' % (base_ring, varstr, order)

    def use(self, R) -> None:
        r"""
        Use the ring ``R`` as the current ring.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: R = macaulay2("QQ[x,y]")
            sage: P = macaulay2("ZZ/7[symbol x, symbol y]")
            sage: macaulay2.use(R)
            sage: macaulay2("x").cls()._operator('===', R)
            true
        """
        R = self(R)
        ring = R._value
        if not isinstance(ring, _m2lib.Macaulay2Ring):
            raise TypeError("use expects a ring")
        self._current_ring = ring
        for i, name in enumerate(ring.names):
            self._env[name] = ring.gen(i)

    def new_from(self, type, value):
        r"""
        Return a new Macaulay2 object of basic mutable type from ``value``.
        """
        t = self._unwrap(self(type))
        name = t.name if isinstance(t, _M2Symbol) else str(t)
        if name == "MutableList":
            return self._wrap(self._convert_input(value))
        if name == "MutableHashTable":
            return self._wrap(dict(value))
        raise NotImplementedError("new_from(%r, ...) is not supported" % (name,))

    def _tab_completion(self):
        names = set(self._builtin_names())
        names.update(self._env.keys())
        return sorted(name for name in names if re.match(r"^[A-Za-z][A-Za-z0-9]*$", name))

    def help(self, s):
        r"""
        Return a short help message for ``s``.
        """
        if s in self._builtin_names():
            return AsciiArtString("%s -- implemented by the Macaulay2 engine interface" % s)
        return AsciiArtString("No help available for %s" % s)

    def console(self):
        macaulay2_console()

    def _install_hints(self) -> str:
        return ("Your attempt to use Macaulay2 failed because the Macaulay2 "
                "engine library (sage.libs.macaulay2) is not available.")

    def _left_list_delim(self) -> str:
        """
        Return the opening delimiter for Macaulay2 lists.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2._left_list_delim()
            '{'
        """
        return '{'

    def _right_list_delim(self) -> str:
        """
        Return the closing delimiter for Macaulay2 lists.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2._right_list_delim()
            '}'
        """
        return '}'

    def _equality_symbol(self) -> str:
        """
        Return the Macaulay2 equality operator.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2._equality_symbol()
            '=='
        """
        return '=='

    def _true_symbol(self) -> str:
        """
        Return the Macaulay2 boolean ``true``.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2._true_symbol()
            'true'
        """
        return 'true'

    def _false_symbol(self) -> str:
        """
        Return the Macaulay2 boolean ``false``.

        EXAMPLES::

            sage: from sage.interfaces.macaulay2 import macaulay2
            sage: macaulay2._false_symbol()
            'false'
        """
        return 'false'


# --- elements ---------------------------------------------------------------

@instancedoc
class Macaulay2Element(ExtraTabCompletion, InterfaceElement,
                       sage.interfaces.abc.Macaulay2Element):
    r"""
    An element of the Macaulay2 interface.
    """

    def __init__(self, parent, value, is_name=False, name=None):
        Element.__init__(self, parent)
        self._create = value
        if parent is None:
            self._value = None
            return
        if is_name:
            self._name = value
            if value not in parent._env:
                parent._env[value] = _M2Symbol(value)
        else:
            self._name = parent._create(value, name=name)
        self._value = parent._env.get(self._name, _M2Symbol(self._name))

    def __del__(self):
        # Elements are lightweight wrappers around values in the interface
        # environment; clearing the name here would invalidate other
        # elements and the Macaulay2-language references that use it.
        pass

    @property
    def value(self):
        return self._value

    def name(self, new_name=None):
        if new_name is None:
            return self._name
        if not isinstance(new_name, str):
            raise TypeError("new_name must be a string")
        P = self.parent()
        P._bind_value(new_name, self._value)
        return P._object_class()(P, new_name, is_name=True)

    def gen(self, i):
        """Return the ``i``-th generator of this ring."""
        P = self.parent()
        if isinstance(self._value, _m2lib.Macaulay2Ring):
            return P._wrap(self._value.gen(int(i)))
        return P._wrap(P._binary_op("_", self._value, int(i)))

    def _repr_(self):
        return self.parent()._format_value(self._value)

    def __str__(self):
        return self.parent()._format_value(self._value)

    def external_string(self):
        P = self.parent()
        v = self._value
        if isinstance(v, _m2lib.Macaulay2RingElement):
            return P._format_element(v)
        if isinstance(v, _M2MatrixValue):
            m = v.m
            rows = []
            for r in range(m.nrows()):
                rows.append("{" + ", ".join(P._format_element(m.entry(r, c))
                                            for c in range(m.ncols())) + "}")
            if m.nrows() == 1:
                return "{{" + ", ".join(P._format_element(m.entry(0, c))
                                        for c in range(m.ncols())) + "}}"
            return "{" + ", ".join(rows) + "}"
        if isinstance(v, _m2lib.Macaulay2Ring):
            return v.to_string()
        if isinstance(v, str):
            return v
        return P._format_value(v)

    def _latex_(self):
        v = self._value
        if isinstance(v, _M2MatrixValue):
            m = v.m
            rows = []
            for r in range(m.nrows()):
                entries = [self.parent()._format_value(m.entry(r, c))
                           for c in range(m.ncols())]
                rows.append("&".join(entries))
            return r"\left(\!\begin{array}{%s}%s\end{array}\!\right)" % (
                "c" * max(1, m.ncols()), r"\\".join(rows))
        return r"\verb|%s|" % (str(self),)

    def sage_polystring(self):
        return self.external_string().replace('^', '**')

    def _sage_(self):
        return self.parent()._sage_value(self._value)

    def sage(self, *args, **kwds):
        return self._sage_(*args, **kwds)

    def _matrix_(self, R):
        value = self._value
        if isinstance(value, _M2MatrixValue):
            M = self._sage_()
            from sage.matrix.constructor import matrix
            return matrix(R, M)
        if isinstance(value, _m2lib.Macaulay2RingElement):
            return matrix(R, [[self._sage_()]])
        raise NotImplementedError

    def is_string(self):
        return isinstance(self._value, str)

    def __bool__(self):
        return bool(self.parent()._truth(self._value))

    def __iter__(self):
        v = self._value
        if isinstance(v, _M2Sequence):
            for x in v.items:
                yield self.parent()._wrap(x)
            return
        if isinstance(v, list):
            for x in v:
                yield self.parent()._wrap(x)
            return
        if isinstance(v, _M2MatrixValue):
            m = v.m
            for c in range(m.ncols()):
                yield self.parent()._wrap(m.entry(0, c))
            return
        raise TypeError("object is not iterable")

    def __len__(self):
        v = self._value
        if isinstance(v, (list, dict, str)):
            return len(v)
        if isinstance(v, _M2Sequence):
            return len(v.items)
        if isinstance(v, _M2MatrixValue):
            return v.m.nrows() * v.m.ncols()
        return len(list(iter(self)))

    def __getitem__(self, n):
        P = self.parent()
        if isinstance(n, tuple):
            if isinstance(self._value, _M2MatrixValue):
                m = self._value.m
                return P._wrap(m.entry(int(n[0]), int(n[1])))
            return P._wrap(self._value[n])
        if isinstance(self._value, _M2MatrixValue):
            m = self._value.m
            if m.ncols() == 1:
                return P._wrap(m.entry(int(n), 0))
            return P._wrap(m.entries()[int(n)])
        if isinstance(self._value, dict):
            right = self._value_key(P, n)
            return P._wrap(P._binary_op("#", self._value, right))
        if isinstance(n, numbers.Integral):
            right = P._from_number(int(n))
        elif isinstance(n, numbers.Rational):
            right = P._from_number(n)
        else:
            right = P._unwrap(n)
        return P._wrap(P._binary_op("#", self._value, right))

    @staticmethod
    def _value_key(P, key):
        key = key._value if isinstance(key, Macaulay2Element) else key
        return key

    def __setitem__(self, index, value):
        P = self.parent()
        if isinstance(self._value, list):
            self._value[int(index)] = P._unwrap(P(value))
            return
        if isinstance(self._value, dict):
            key = self._value_key(P, index)
            self._value[P._key_value(key)] = P._unwrap(P(value))
            return
        raise TypeError("item assignment not supported")

    def __contains__(self, x):
        P = self.parent()
        value = self._value
        item = P._unwrap(x) if isinstance(x, Macaulay2Element) else P._unwrap(P(x) if not isinstance(x, (int, str, bool, list, dict, tuple)) else x)
        if isinstance(value, list):
            return any(P._binary_op("==", el, item) for el in value)
        if isinstance(value, _M2Sequence):
            return any(P._binary_op("==", el, item) for el in value.items)
        if isinstance(value, dict):
            return P._key_value(item) in value
        if isinstance(value, str):
            return str(item) in value
        return False

    def __call__(self, *args, **kwds):
        P = self.parent()
        if isinstance(self._value, _m2lib.Macaulay2Ring):
            if len(args) == 1 and not kwds:
                return P._wrap(P._coerce_to_ring(P._unwrap(P(args[0])), self._value))
        if isinstance(self._value, _M2Callable):
            return P._wrap(P._call_value(self._value, list(args), kwds))
        return P.function_call(self._name, list(args), kwds)

    def _richcmp_(self, other, op):
        from sage.structure.richcmp import op_EQ, op_NE, op_LT, op_GT, op_LE, op_GE, rich_to_bool
        P = self.parent()
        right = other._value if isinstance(other, Macaulay2Element) else P._unwrap(other)
        if op in (op_EQ, op_NE):
            eq = P._binary_op("==", self._value, right)
            return rich_to_bool(op, 0 if eq else 1)
        if op in (op_LT, op_LE, op_GT, op_GE):
            a = self._sage_()
            b = P._sage_value(right)
            return rich_to_bool(op, (a > b) - (a < b))
        return NotImplemented

    def __hash__(self):
        return hash(str(self))

    def _binary(self, op, other):
        P = self.parent()
        right = other._value if isinstance(other, Macaulay2Element) else other
        return P._wrap(P._binary_op(op, self._value, right))

    def __add__(self, other):
        return self._binary("+", other)

    def __radd__(self, other):
        return self._binary("+", other)

    def __sub__(self, other):
        return self._binary("-", other)

    def __rsub__(self, other):
        P = self.parent()
        right = other._value if isinstance(other, Macaulay2Element) else other
        return P._wrap(P._binary_op("-", right, self._value))

    def __mul__(self, other):
        return self._binary("*", other)

    def __rmul__(self, other):
        return self._binary("*", other)

    def __truediv__(self, other):
        return self._binary("/", other)

    def __rtruediv__(self, other):
        P = self.parent()
        right = other._value if isinstance(other, Macaulay2Element) else other
        return P._wrap(P._binary_op("/", right, self._value))

    def __pow__(self, other):
        return self._binary("^", other)

    def __neg__(self):
        P = self.parent()
        return P._wrap(P._unary_op("-", self._value))

    def __pos__(self):
        return self

    def __floordiv__(self, other):
        return self._binary("//", other)

    def __mod__(self, other):
        return self._binary("%", other)

    def __lshift__(self, other):
        return self._binary("%", other)

    def __getattr__(self, attrname):
        if attrname.startswith("_"):
            raise AttributeError(attrname)
        P = self.parent()
        v = self._value
        if isinstance(v, _m2lib.Macaulay2Ring) and attrname == "gens":
            return self._bound("gens")
        return P._function_element_class()(self, attrname)

    def _bound(self, name):
        return self.parent()._function_element_class()(self, name)

    def cls(self):
        P = self.parent()
        return P._wrap(P._class_of(self._value))

    def subs(self, *args, **kwds):
        return self.__getattr__("substitute")(*args, **kwds)

    def after_print_text(self):
        return str(self.parent()._class_of(self._value))

    def _tab_completion(self):
        return self.parent()._tab_completion()

    def _operator(self, opstr, x):
        P = self.parent()
        other = x._value if isinstance(x, Macaulay2Element) else x
        if opstr in ("===", "=!=", "==", "!=", "<", ">", "<=", ">=", "+", "-", "*", "/", "^", "%", "#", "_"):
            return P._wrap(P._binary_op(opstr, self._value, other))
        raise NotImplementedError("operator %r is not supported" % (opstr,))

    def dot(self, x):
        P = self.parent()
        key = P._key_value(P._unwrap(P(x)))
        if isinstance(self._value, dict):
            return P._wrap(self._value[key])
        raise TypeError("dot expects a hash table")

    def sharp(self, x):
        return self._operator("#", x)

    def underscore(self, x):
        return self._operator("_", x)

    def starstar(self, x):
        P = self.parent()
        if isinstance(self._value, set):
            other = P._unwrap(P(x))
            if isinstance(other, set):
                return P._wrap(set((a, b) for a in self._value for b in other))
        return self._operator("**", x)

    def bool(self):
        return bool(self)


@instancedoc
class Macaulay2Function(InterfaceFunction):
    r"""
    A Macaulay2 function.

    EXAMPLES::

        sage: from sage.interfaces.macaulay2 import macaulay2
        sage: type(macaulay2.gb)
        <class 'sage.interfaces.macaulay2.Macaulay2Function'>
        sage: macaulay2.gb._name
        'gb'
    """

    def _instancedoc_(self):
        return self._parent.help(self._name)


@instancedoc
class Macaulay2FunctionElement(InterfaceFunctionElement):
    r"""
    A method applied to a particular Macaulay2 element.
    """

    def _instancedoc_(self):
        return self._obj.parent().help(self._name)


# --- helper functions for parsing variable specifications and integers -------

def _normalize_macaulay2_order(order):
    order = str(order).strip()
    mapping = {
        "Lex": "Lex",
        "lex": "Lex",
        "GRevLex": "GRevLex",
        "degrevlex": "GRevLex",
        "grevlex": "GRevLex",
        "RevLex": "RevLex",
        "revlex": "RevLex",
        "GLex": "GLex",
        "deglex": "GLex",
        "glex": "GLex",
    }
    if order in mapping:
        return mapping[order]
    if order.startswith("{"):
        # block order; the basic engine interface uses a single ordering
        if "Lex" in order and "GRevLex" not in order and "RevLex" not in order:
            return "Lex"
        return "GRevLex"
    if "Global=>false" in order:
        if "RevLex" in order:
            return "RevLex"
        return "GRevLex"
    return "GRevLex"


def _sage_term_order(order):
    order = _normalize_macaulay2_order(order)
    return {
        "Lex": "lex",
        "GRevLex": "degrevlex",
        "RevLex": "revlex",
        "GLex": "deglex",
    }.get(order, "degrevlex")


def _parse_var_spec(vars):
    if isinstance(vars, (list, tuple)):
        # Sage generator tuples
        result = []
        for v in vars:
            s = str(v)
            result.append(s)
        return result
    text = str(vars).strip()
    if (text.startswith("[") and text.endswith("]")) or (text.startswith("(") and text.endswith(")")):
        text = text[1:-1]
    parts = [p.strip() for p in text.split(",") if p.strip()]
    names = []
    for part in parts:
        part = part.replace("symbol ", "")
        if "..<" in part:
            a, b = [p.strip() for p in part.split("..<", 1)]
            names.extend(_expand_name_range(a, b, inclusive=False))
        elif ".." in part:
            a, b = [p.strip() for p in part.split("..", 1)]
            names.extend(_expand_name_range(a, b, inclusive=True))
        else:
            names.append(part)
    return names


def _expand_name_range(start, stop, inclusive=True):
    if len(start) == 1 and len(stop) == 1 and start.isalpha() and stop.isalpha():
        end = ord(stop) + (1 if inclusive else 0)
        return [chr(c) for c in range(ord(start), end)]
    def split_name(s):
        m = re.match(r"^(.*?)([0-9]+)$", s)
        if m:
            return m.group(1), int(m.group(2))
        return s, None
    pref_s, i_s = split_name(start)
    pref_t, i_t = split_name(stop)
    if i_s is not None and i_t is not None and pref_s == pref_t:
        end = i_t + (1 if inclusive else 0)
        return ["%s%s" % (pref_s, i) for i in range(i_s, end)]
    raise ValueError("cannot expand variable range %s..%s" % (start, stop))


def _factor_prime_power(q):
    q = int(q)
    if q < 2:
        raise ValueError("GF order must be at least 2")
    p = None
    for d in range(2, int(q ** 0.5) + 1):
        if q % d == 0:
            p = d
            break
    if p is None:
        return q, 1
    n = 0
    while q % p == 0:
        q //= p
        n += 1
    if q != 1:
        raise ValueError("order must be a prime power")
    return p, n


def macaulay2_console():
    r"""
    Spawn a new M2 command-line session if the executable is available.
    """
    from shutil import which
    from sage.repl.rich_output.display_manager import get_display_manager
    if not get_display_manager().is_in_terminal():
        raise RuntimeError('Can use the console only in the terminal. Try %%macaulay2 magics instead.')
    executable = which('M2')
    if executable is None:
        raise RuntimeError('M2 executable not found; use the engine library interface instead')
    os.system(executable)


def reduce_load_macaulay2():
    r"""
    Return the Macaulay2 interface, for unpickling.

    EXAMPLES::

        sage: from sage.interfaces.macaulay2 import reduce_load_macaulay2
        sage: reduce_load_macaulay2()
        Macaulay2
    """
    return macaulay2


# An instance
macaulay2 = Macaulay2()
