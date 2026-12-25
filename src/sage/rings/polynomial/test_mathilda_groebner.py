# sage_setup: distribution = sagemath-categories
# sage.doctest: needs sage.libs.mathilda
r"""
Tests for the Mathilda Gröbner basis backend.

These tests check the Mathilda result directly and do not use Singular for
Gröbner basis validation.

EXAMPLES::

    sage: from sage.rings.polynomial.polynomial_ring_constructor import PolynomialRing
    sage: from sage.rings.rational_field import QQ
    sage: for order in ('lex', 'deglex', 'degrevlex'):  # needs sage.libs.mathilda
    ....:     R = PolynomialRing(QQ, names=('x', 'y'), order=order)
    ....:     x, y = R.gens()
    ....:     proper = R.ideal(x + y - QQ(1)/2, x*y - QQ(1)/3)
    ....:     cases = ((R.ideal(0), [R.zero()]),
    ....:              (R.ideal(1), [R.one()]),
    ....:              (R.ideal(x, 1 - x*y), [R.one()]),
    ....:              (proper, [x + y - QQ(1)/2,
    ....:                        y**2 - QQ(1)/2*y + QQ(1)/3]))
    ....:     for ideal, expected in cases:
    ....:         basis = ideal.groebner_basis(algorithm='mathilda')
    ....:         assert set(basis) == set(expected)
    ....:         assert all(polynomial.parent() is R for polynomial in basis)
    sage: R = PolynomialRing(QQ, names=())
    sage: list(R.ideal(0).groebner_basis(algorithm='mathilda')) == [R.zero()]  # needs sage.libs.mathilda
    True
    sage: list(R.ideal(2).groebner_basis(algorithm='mathilda')) == [R.one()]  # needs sage.libs.mathilda
    True
"""
