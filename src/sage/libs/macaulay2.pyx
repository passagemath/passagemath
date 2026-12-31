# sage_setup: distribution = sagemath-macaulay2
# distutils: libraries = MACAULAY2_LIBRARIES
# distutils: extra_compile_args = MACAULAY2_CFLAGS
# distutils: include_dirs = MACAULAY2_INCDIR
# distutils: library_dirs = MACAULAY2_LIBDIR
# distutils: extra_link_args = MACAULAY2_LIBEXTRA
# distutils: language = c++
# cython: language_level=3
"""
Library interface to the Macaulay2 engine

This module links the Macaulay2 **engine** shared library
(``libM2-engine.so``, built by the passagemath ``macaulay2`` SPKG from the
shared-library pull request) directly into the Python process.  There is no
subprocess and no Expect pipe.

The Macaulay2 engine is a C++ library, not the Macaulay2-language interpreter:
it provides rings, ring elements, free modules, matrices, Groebner bases,
factorization and related operations, but it has no parser for the Macaulay2
language.  This module therefore exposes the engine objects as Python classes
and leaves the small amount of Macaulay2 syntax that :mod:`sage.interfaces.macaulay2`
understands to that module.

The engine is shared process-wide state and is not reentrant; every call is
serialised by a module-wide recursive lock.

EXAMPLES::

    sage: from sage.libs.macaulay2 import Macaulay2
    sage: M = Macaulay2()
    sage: R = M.ring_polynomial(M.ring_qq(), ('x', 'y'))
    sage: x, y = R.gens()
    sage: f = (x + y) ** 2
    sage: f
    x2+2xy+y2
    sage: f.ring is R
    True
    sage: R.gen(0) ** 2 == x * x
    True
    sage: x.is_zero()
    False
    sage: (x - x).is_zero()
    True

Matrices and ideals are represented by :class:`Macaulay2Matrix`::

    sage: I = R.ideal([x ** 2 - y, x + y])
    sage: I.nrows(), I.ncols()
    (1, 2)
    sage: G = I.groebner_basis()
    sage: G.nrows(), G.ncols()
    (1, 2)
    sage: I.remainder(x ** 2 - y).is_zero()
    True
    sage: Q = R.quotient(I)
    sage: Q.gen(0) ** 2 == Q.gen(1)
    True

Finite fields and factorization::

    sage: K = M.ring_galois_field(7, 2)
    sage: a = K.gen(0)
    sage: a ** 48 == K.one()
    True
    sage: Rz = M.ring_polynomial(M.ring_zz(), ('x', 'y'))
    sage: xz, yz = Rz.gens()
    sage: sorted((str(f), e) for f, e in ((xz^3 - 2*xz*yz) * (xz - yz)).factor())
    [('x', 1), ('x-y', 1), ('x2-2y', 1)]
"""

import numbers
import threading

from libc.stdlib cimport malloc, free
cimport cython

__all__ = [
    "Macaulay2Error", "Macaulay2", "Macaulay2Ring", "Macaulay2RingElement",
    "Macaulay2FreeModule", "Macaulay2Matrix", "macaulay2", "init", "version",
]


class Macaulay2Error(RuntimeError):
    """
    Raised when the Macaulay2 engine reports an error.
    """


# --- declarations copied from Macaulay2's engine C interface -----------------

cdef extern from *:
    """
    #include <gmp.h>
    #include <cstdlib>
    #include <cstring>
    #include <exception>
    #include <string>
    #include <vector>

    class MonomialOrdering;
    class Monoid;
    class Ring;
    class RingElement;
    class FreeModule;
    class Matrix;
    class Computation;
    class EngineMonomial;

    typedef struct M2_string_struct { int len; signed char array[]; } *M2_string;
    typedef struct M2_arrayint_struct { int len; int array[]; } *M2_arrayint;
    typedef struct M2_ArrayString_struct { int len; M2_string array[]; } *M2_ArrayString;

    struct engine_RawMonomialOrderingArray_struct {
      int len;
      const MonomialOrdering *array[];
    };
    typedef engine_RawMonomialOrderingArray_struct *engine_RawMonomialOrderingArray;

    struct engine_RawMonomialArray_struct {
      int len;
      const EngineMonomial *array[];
    };
    typedef engine_RawMonomialArray_struct *engine_RawMonomialArray;

    struct engine_RawRingElementArray_struct {
      int len;
      const RingElement *array[];
    };
    typedef engine_RawRingElementArray_struct *engine_RawRingElementArray;

    struct engine_RawArrayPair_struct {
      engine_RawMonomialArray monoms;
      engine_RawRingElementArray coeffs;
    };
    typedef engine_RawArrayPair_struct *engine_RawArrayPair;

    extern "C" {
      void GC_init(void);
      void GC_add_roots(void *low, void *high);
      void GC_remove_roots(void *low, void *high);
      void ERROR(const char *, ...);
      int M2_error(void);
      const char *error_message(void);
      void IM2_initialize(void);
      void TS_Add_ThreadLocal(int *refno, const char *name);
      M2_string M2_tostring(const char *s);
      void *M2_makearrayint(int n);

      const Ring *IM2_Ring_ZZ(void);
      const Ring *IM2_Ring_QQ(void);
      const Ring *IM2_Ring_trivial_polyring(void);
      const Ring *IM2_Ring_ZZp(int p);
      const Ring *rawARingZZpFlint(unsigned long p);
      const Ring *IM2_Ring_polyring(const Ring *K, const Monoid *M);
      const Ring *IM2_Ring_quotient(const Ring *R, const Matrix *I);
      const Ring *rawARingGaloisFieldFlintZech(const RingElement *f);
      const Ring *rawARingGaloisFieldFlintBig(const RingElement *f);
      M2_string IM2_Ring_to_string(const Ring *R);
      long rawRingCharacteristic(const Ring *R);
      char IM2_Ring_is_field(const Ring *R);
      M2_arrayint rawConwayPolynomial(long charac, long deg, char use_random);

      const MonomialOrdering *rawLexMonomialOrdering(int nvars, int packing);
      const MonomialOrdering *rawGRevLexMonomialOrdering(M2_arrayint degrees, int packing);
      const MonomialOrdering *rawRevLexMonomialOrdering(int nvars);
      const MonomialOrdering *rawWeightsMonomialOrdering(M2_arrayint wts);
      const MonomialOrdering *rawGroupLexMonomialOrdering(int nvars);
      const MonomialOrdering *rawPositionMonomialOrdering(char up);
      MonomialOrdering *rawJoinMonomialOrdering(engine_RawMonomialOrderingArray mo);
      const Monoid *rawMonoid(const MonomialOrdering *mo, const Ring *deg_ring,
                               M2_ArrayString names, M2_arrayint degrees,
                               M2_arrayint heftvec);

      const RingElement *IM2_RingElement_from_Integer(const Ring *R, mpz_srcptr d);
      const RingElement *IM2_RingElement_from_rational(const Ring *R, mpq_srcptr r);
      const RingElement *IM2_RingElement_make_var(const Ring *R, int v);
      const Ring *IM2_RingElement_ring(const RingElement *f);
      M2_string IM2_RingElement_to_string(const RingElement *f);
      char IM2_RingElement_is_zero(const RingElement *f);
      char IM2_RingElement_is_equal(const RingElement *a, const RingElement *b);
      const RingElement *IM2_RingElement_promote(const Ring *S, const RingElement *f);
      const RingElement *IM2_RingElement_lift(int *success, const Ring *S,
                                               const RingElement *f);
      const RingElement *IM2_RingElement_numerator(const RingElement *a);
      const RingElement *IM2_RingElement_denominator(const RingElement *a);
      const RingElement *IM2_RingElement_fraction(const Ring *R,
                                                    const RingElement *a,
                                                    const RingElement *b);
      engine_RawArrayPair IM2_RingElement_list_form(const Ring *coeffRing,
                                                     const RingElement *f);
      M2_arrayint IM2_RingElement_monomial_to_arrayint(const EngineMonomial *m);
      const RingElement *rawGCDRingElement(const RingElement *f,
                                            const RingElement *g,
                                            const RingElement *mipo,
                                            char inExtension);
      void rawFactor(const RingElement *f,
                     engine_RawRingElementArray *result_factors,
                     M2_arrayint *result_powers);

      const FreeModule *IM2_FreeModule_make(const Ring *R, int rank);
      int IM2_FreeModule_rank(const FreeModule *F);
      const Ring *IM2_FreeModule_ring(const FreeModule *F);
      M2_string IM2_FreeModule_to_string(const FreeModule *F);

      const Matrix *IM2_Matrix_make1(const FreeModule *target, int ncols,
                                      engine_RawRingElementArray M, int preference);
      const FreeModule *IM2_Matrix_get_target(const Matrix *M);
      int IM2_Matrix_n_rows(const Matrix *M);
      int IM2_Matrix_n_cols(const Matrix *M);
      const RingElement *IM2_Matrix_get_entry(const Matrix *M, int r, int c);
      const Matrix *IM2_Matrix_transpose(const Matrix *M);
      char IM2_Matrix_is_zero(const Matrix *M);
      int IM2_Matrix_is_equal(const Matrix *M, const Matrix *N);
      M2_string IM2_Matrix_to_string(const Matrix *M);

      Computation *IM2_GB_make(const Matrix *m, char collect_syz, int n_rows_to_keep,
                               M2_arrayint gb_weights, char use_max_degree,
                               int max_degree, int algorithm, int strategy,
                               int max_reduction_count);
      Computation *rawStartComputation(Computation *C);
      const Matrix *rawGBGetMatrix(Computation *C);
      const Matrix *rawGBMatrixRemainder(Computation *C, const Matrix *m);
      int IM2_GB_contains(Computation *C, const Matrix *m);
    }

    class RingElement {
    public:
      RingElement *operator-() const;
      RingElement *operator+(const RingElement &) const;
      RingElement *operator-(const RingElement &) const;
      RingElement *operator*(const RingElement &) const;
      RingElement *operator/(const RingElement &) const;
      RingElement *power(int) const;
      RingElement *power(mpz_srcptr) const;
      RingElement *invert() const;
      RingElement *numerator() const;
      RingElement *denominator() const;
      RingElement *fraction(const Ring *, const RingElement *) const;
    };

    class Matrix {
    public:
      Matrix *operator+(const Matrix &) const;
      Matrix *operator-(const Matrix &) const;
      Matrix *operator-() const;
      Matrix *mult(const Matrix *, bool) const;
    };

    static int m2_is_initialized = 0;

    static void m2_initialize_impl() {
      if (m2_is_initialized) return;
      m2_is_initialized = 1;
      GC_init();
      IM2_initialize();
      static int dummy_thread_local = 0;
      TS_Add_ThreadLocal(&dummy_thread_local, "sage.macaulay2");
    }

    static void m2_register_root(void *addr, size_t size) {
      GC_add_roots(addr, reinterpret_cast<char *>(addr) + size);
    }
    static void m2_unregister_root(void *addr, size_t size) {
      GC_remove_roots(addr, reinterpret_cast<char *>(addr) + size);
    }
    static int m2_error_flag() { return M2_error(); }
    static const char *m2_take_error_message() { return error_message(); }

    static int m2_string_len(void *p) {
      return p ? reinterpret_cast<M2_string>(p)->len : 0;
    }
    static const char *m2_string_data(void *p) {
      return p ? reinterpret_cast<const char *>(reinterpret_cast<M2_string>(p)->array) : "";
    }
    static int m2_arrayint_len(void *p) {
      return p ? reinterpret_cast<M2_arrayint>(p)->len : 0;
    }
    static int m2_arrayint_at(void *p, int i) {
      return reinterpret_cast<M2_arrayint>(p)->array[i];
    }
    static int m2_ring_element_array_len(void *p) {
      return p ? reinterpret_cast<engine_RawRingElementArray>(p)->len : 0;
    }
    static void *m2_ring_element_array_at(void *p, int i) {
      return const_cast<void *>(reinterpret_cast<const void *>(
          reinterpret_cast<engine_RawRingElementArray>(p)->array[i]));
    }

    static M2_arrayint m2_make_intarray(const int *vals, int n) {
      M2_arrayint r = static_cast<M2_arrayint>(std::malloc(sizeof(int) + n * sizeof(int)));
      r->len = n;
      for (int i = 0; i < n; i++) r->array[i] = vals[i];
      return r;
    }
    static M2_ArrayString m2_make_strarray(const char *const *vals, int n) {
      M2_ArrayString r = static_cast<M2_ArrayString>(
          std::malloc(sizeof(int) + n * sizeof(M2_string)));
      r->len = n;
      for (int i = 0; i < n; i++) r->array[i] = M2_tostring(vals[i]);
      return r;
    }
    static const MonomialOrdering *m2_join_orderings(
        const MonomialOrdering *a, const MonomialOrdering *b) {
      engine_RawMonomialOrderingArray arr = static_cast<engine_RawMonomialOrderingArray>(
          std::malloc(sizeof(int) + 2 * sizeof(const MonomialOrdering *)));
      arr->len = 2;
      arr->array[0] = a;
      arr->array[1] = b;
      MonomialOrdering *r = rawJoinMonomialOrdering(arr);
      std::free(arr);
      return r;
    }
    static const MonomialOrdering *m2_join3_orderings(
        const MonomialOrdering *a, const MonomialOrdering *b,
        const MonomialOrdering *c) {
      engine_RawMonomialOrderingArray arr = static_cast<engine_RawMonomialOrderingArray>(
          std::malloc(sizeof(int) + 3 * sizeof(const MonomialOrdering *)));
      arr->len = 3;
      arr->array[0] = a;
      arr->array[1] = b;
      arr->array[2] = c;
      MonomialOrdering *r = rawJoinMonomialOrdering(arr);
      std::free(arr);
      return r;
    }

    static const Ring *m2_degree_ring = nullptr;
    static const Ring *m2_get_degree_ring() {
      if (m2_degree_ring == nullptr) {
        int wts[1] = {-1};
        M2_arrayint awts = m2_make_intarray(wts, 1);
        const MonomialOrdering *degmo = m2_join3_orderings(
            rawWeightsMonomialOrdering(awts),
            rawGroupLexMonomialOrdering(1),
            rawPositionMonomialOrdering(1));
        std::free(awts);
        const char *names[1] = {"T"};
        M2_ArrayString anames = m2_make_strarray(names, 1);
        M2_arrayint empty_d = m2_make_intarray(nullptr, 0);
        M2_arrayint empty_h = m2_make_intarray(nullptr, 0);
        const Monoid *dm = rawMonoid(degmo, IM2_Ring_trivial_polyring(), anames,
                                     empty_d, empty_h);
        std::free(anames);
        std::free(empty_d);
        std::free(empty_h);
        if (dm == nullptr) return nullptr;
        m2_degree_ring = IM2_Ring_polyring(IM2_Ring_ZZ(), dm);
      }
      return m2_degree_ring;
    }

    static const RingElement *m2_ring_from_integer_impl(const Ring *R, const char *s) {
      mpz_t z;
      mpz_init(z);
      if (mpz_set_str(z, s, 10) != 0) {
        mpz_clear(z);
        ERROR("invalid integer literal");
        return nullptr;
      }
      const RingElement *r = IM2_RingElement_from_Integer(R, z);
      mpz_clear(z);
      return r;
    }
    static const RingElement *m2_ring_from_rational_impl(
        const Ring *R, const char *num, const char *den) {
      mpq_t q;
      mpq_init(q);
      if (mpq_set_str(q, num, 10) != 0) {
        mpq_clear(q);
        ERROR("invalid rational numerator");
        return nullptr;
      }
      mpq_t dq;
      mpq_init(dq);
      if (mpq_set_str(dq, den, 10) != 0) {
        mpq_clear(q);
        mpq_clear(dq);
        ERROR("invalid rational denominator");
        return nullptr;
      }
      mpq_canonicalize(q);
      mpq_canonicalize(dq);
      if (mpq_sgn(dq) == 0) {
        mpq_clear(q);
        mpq_clear(dq);
        ERROR("division by zero");
        return nullptr;
      }
      mpq_div(q, q, dq);
      mpq_canonicalize(q);
      mpq_clear(dq);
      const RingElement *r = IM2_RingElement_from_rational(R, q);
      mpq_clear(q);
      return r;
    }

    static void *m2_ring_zz() { return const_cast<Ring *>(IM2_Ring_ZZ()); }
    static void *m2_ring_qq() { return const_cast<Ring *>(IM2_Ring_QQ()); }
    static void *m2_ring_trivial_polyring() {
      return const_cast<Ring *>(IM2_Ring_trivial_polyring());
    }
    static void *m2_ring_zzp_impl(unsigned long p) {
      if (p >= 2 && p <= 32749)
        return const_cast<Ring *>(IM2_Ring_ZZp(static_cast<int>(p)));
      return const_cast<Ring *>(rawARingZZpFlint(p));
    }
    static void *m2_ring_zz_mod_impl(unsigned long n) {
      const Ring *T0 = IM2_Ring_trivial_polyring();
      char buf[64];
      std::snprintf(buf, sizeof(buf), "%lu", n);
      const RingElement *val = m2_ring_from_integer_impl(T0, buf);
      if (val == nullptr) return nullptr;
      const FreeModule *F = IM2_FreeModule_make(T0, 1);
      if (F == nullptr) return nullptr;
      engine_RawRingElementArray entries = static_cast<engine_RawRingElementArray>(
          std::malloc(sizeof(int) + sizeof(const RingElement *)));
      entries->len = 1;
      entries->array[0] = val;
      const Matrix *I = IM2_Matrix_make1(F, 1, entries, 0);
      std::free(entries);
      if (I == nullptr) return nullptr;
      M2_arrayint empty = m2_make_intarray(nullptr, 0);
      Computation *C = IM2_GB_make(I, 0, 0, empty, 0, 0, 0, 0, 10);
      std::free(empty);
      if (C == nullptr) return nullptr;
      if (rawStartComputation(C) == nullptr) return nullptr;
      const Matrix *G = rawGBGetMatrix(C);
      if (G == nullptr) return nullptr;
      return const_cast<Ring *>(IM2_Ring_quotient(T0, G));
    }
    static void *m2_ring_polyring_impl(
        const void *base_ptr, int nvars, const char *const *names,
        const char *order, const int *degrees, int ndegrees,
        const int *hefts, int nhefts) {
      const Ring *base = static_cast<const Ring *>(base_ptr);
      const Ring *degring = m2_get_degree_ring();
      if (degring == nullptr) return nullptr;
      M2_arrayint gdegs = m2_make_intarray(degrees, ndegrees);
      const MonomialOrdering *mo = nullptr;
      if (std::strcmp(order, "Lex") == 0) {
        mo = m2_join_orderings(rawLexMonomialOrdering(nvars, 1),
                               rawPositionMonomialOrdering(1));
      } else if (std::strcmp(order, "RevLex") == 0 ||
                 std::strcmp(order, "RevLex, Global=>false") == 0) {
        mo = m2_join_orderings(rawRevLexMonomialOrdering(nvars),
                               rawPositionMonomialOrdering(1));
      } else if (std::strcmp(order, "GLex") == 0) {
        std::vector<int> ones(nvars, 1);
        M2_arrayint aw = m2_make_intarray(ones.data(), nvars);
        const MonomialOrdering *w = rawWeightsMonomialOrdering(aw);
        std::free(aw);
        mo = m2_join3_orderings(w, rawLexMonomialOrdering(nvars, 1),
                                rawPositionMonomialOrdering(1));
      } else {
        // GRevLex (the default in Macaulay2)
        if (ndegrees != nvars) {
          std::vector<int> ones(nvars, 1);
          std::free(gdegs);
          gdegs = m2_make_intarray(ones.data(), nvars);
        }
        mo = m2_join_orderings(rawGRevLexMonomialOrdering(gdegs, 1),
                               rawPositionMonomialOrdering(1));
      }
      std::free(gdegs);
      if (mo == nullptr) return nullptr;
      M2_ArrayString anames = m2_make_strarray(names, nvars);
      M2_arrayint monog_degs = m2_make_intarray(degrees, ndegrees);
      M2_arrayint monog_hefts = m2_make_intarray(hefts, nhefts);
      const Monoid *M = rawMonoid(mo, degring, anames, monog_degs, monog_hefts);
      std::free(anames);
      std::free(monog_degs);
      std::free(monog_hefts);
      if (M == nullptr) return nullptr;
      return const_cast<Ring *>(IM2_Ring_polyring(base, M));
    }
    static void *m2_ring_quotient_impl(const void *R_ptr, const void *ideal_ptr) {
      const Ring *R = static_cast<const Ring *>(R_ptr);
      const Matrix *I = static_cast<const Matrix *>(ideal_ptr);
      M2_arrayint empty = m2_make_intarray(nullptr, 0);
      Computation *C = IM2_GB_make(I, 0, 0, empty, 0, 0, 0, 0, 10);
      std::free(empty);
      if (C == nullptr) return nullptr;
      if (rawStartComputation(C) == nullptr) return nullptr;
      const Matrix *G = rawGBGetMatrix(C);
      if (G == nullptr) return nullptr;
      return const_cast<Ring *>(IM2_Ring_quotient(R, G));
    }
    static void *m2_ring_from_galois_quotient(const void *elem_ptr) {
      const RingElement *e = static_cast<const RingElement *>(elem_ptr);
      const Ring *R = rawARingGaloisFieldFlintZech(e);
      if (R == nullptr) {
        (void)error_message();
        R = rawARingGaloisFieldFlintBig(e);
      }
      if (R == nullptr) {
        (void)error_message();
        R = rawARingGaloisFieldFlintZech(e);
      }
      return const_cast<Ring *>(R);
    }
    static long m2_ring_characteristic(const void *R) {
      return rawRingCharacteristic(static_cast<const Ring *>(R));
    }
    static int m2_ring_is_field(const void *R) {
      return IM2_Ring_is_field(static_cast<const Ring *>(R)) ? 1 : 0;
    }
    static void *m2_ring_to_string(const void *R) {
      return static_cast<void *>(IM2_Ring_to_string(static_cast<const Ring *>(R)));
    }
    static void *m2_ring_gen_impl(const void *R, int i) {
      return const_cast<RingElement *>(
          IM2_RingElement_make_var(static_cast<const Ring *>(R), i));
    }
    static void *m2_ring_one_impl(const void *R) {
      return const_cast<RingElement *>(
          m2_ring_from_integer_impl(static_cast<const Ring *>(R), "1"));
    }
    static void *m2_ring_zero_impl(const void *R) {
      return const_cast<RingElement *>(
          m2_ring_from_integer_impl(static_cast<const Ring *>(R), "0"));
    }
    static void *m2_ring_from_int_impl(const void *R, const char *s) {
      return const_cast<RingElement *>(
          m2_ring_from_integer_impl(static_cast<const Ring *>(R), s));
    }
    static void *m2_ring_from_rational_str_impl(const void *R, const char *num,
                                                  const char *den) {
      return const_cast<RingElement *>(
          m2_ring_from_rational_impl(static_cast<const Ring *>(R), num, den));
    }
    static void *m2_conway_polynomial_impl(long p, int n, int use_random) {
      return static_cast<void *>(rawConwayPolynomial(p, n, use_random ? 1 : 0));
    }

    static void *m2_ring_element_promote_impl(const void *target, const void *f) {
      return const_cast<RingElement *>(IM2_RingElement_promote(
          static_cast<const Ring *>(target), static_cast<const RingElement *>(f)));
    }
    static void *m2_ring_element_lift_impl(const void *target, const void *f,
                                             int *success) {
      const RingElement *r = IM2_RingElement_lift(
          success, static_cast<const Ring *>(target), static_cast<const RingElement *>(f));
      return const_cast<RingElement *>(r);
    }
    static void *m2_re_add_impl(const void *a, const void *b) {
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *y = static_cast<const RingElement *>(b);
      try { return const_cast<RingElement *>((*x) + (*y)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in addition"); return nullptr; }
    }
    static void *m2_re_sub_impl(const void *a, const void *b) {
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *y = static_cast<const RingElement *>(b);
      try { return const_cast<RingElement *>((*x) - (*y)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in subtraction"); return nullptr; }
    }
    static void *m2_re_mul_impl(const void *a, const void *b) {
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *y = static_cast<const RingElement *>(b);
      try { return const_cast<RingElement *>((*x) * (*y)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in multiplication"); return nullptr; }
    }
    static void *m2_re_div_impl(const void *a, const void *b) {
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *y = static_cast<const RingElement *>(b);
      try { return const_cast<RingElement *>((*x) / (*y)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in division"); return nullptr; }
    }
    static void *m2_re_neg_impl(const void *a) {
      const RingElement *x = static_cast<const RingElement *>(a);
      try { return const_cast<RingElement *>(-(*x)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in negation"); return nullptr; }
    }
    static void *m2_re_pow_int_impl(const void *a, int n) {
      const RingElement *x = static_cast<const RingElement *>(a);
      try { return const_cast<RingElement *>((*x).power(n)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in power"); return nullptr; }
    }
    static void *m2_re_pow_big_impl(const void *a, const char *s) {
      mpz_t z;
      mpz_init(z);
      if (mpz_set_str(z, s, 10) != 0) {
        mpz_clear(z);
        ERROR("invalid exponent");
        return nullptr;
      }
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *r = nullptr;
      try { r = (*x).power(z); }
      catch (const std::exception &e) { ERROR("%s", e.what()); }
      catch (...) { ERROR("unknown exception in power"); }
      mpz_clear(z);
      return const_cast<RingElement *>(r);
    }
    static void *m2_re_invert_impl(const void *a) {
      const RingElement *x = static_cast<const RingElement *>(a);
      try { return const_cast<RingElement *>((*x).invert()); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in inverse"); return nullptr; }
    }
    static void *m2_re_numerator_impl(const void *a) {
      const RingElement *x = static_cast<const RingElement *>(a);
      try { return const_cast<RingElement *>((*x).numerator()); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in numerator"); return nullptr; }
    }
    static void *m2_re_denominator_impl(const void *a) {
      const RingElement *x = static_cast<const RingElement *>(a);
      try { return const_cast<RingElement *>((*x).denominator()); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in denominator"); return nullptr; }
    }
    static void *m2_re_fraction_impl(const void *R, const void *a, const void *b) {
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *y = static_cast<const RingElement *>(b);
      try {
        return const_cast<RingElement *>(
            (*x).fraction(static_cast<const Ring *>(R), y));
      }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in fraction"); return nullptr; }
    }
    static int m2_re_is_zero(const void *a) {
      return IM2_RingElement_is_zero(static_cast<const RingElement *>(a)) ? 1 : 0;
    }
    static int m2_re_is_equal(const void *a, const void *b) {
      if (M2_error()) (void)error_message();
      int r = IM2_RingElement_is_equal(static_cast<const RingElement *>(a),
                                       static_cast<const RingElement *>(b)) ? 1 : 0;
      if (M2_error()) { (void)error_message(); return 0; }
      return r;
    }
    static void *m2_re_ring(const void *a) {
      return const_cast<Ring *>(IM2_RingElement_ring(static_cast<const RingElement *>(a)));
    }
    static void *m2_re_to_string(const void *a) {
      return static_cast<void *>(
          IM2_RingElement_to_string(static_cast<const RingElement *>(a)));
    }
    static void *m2_re_list_form(const void *coeffRing, const void *f) {
      return static_cast<void *>(IM2_RingElement_list_form(
          static_cast<const Ring *>(coeffRing), static_cast<const RingElement *>(f)));
    }
    static int m2_pair_len(void *pair) {
      return pair ? reinterpret_cast<engine_RawArrayPair>(pair)->monoms->len : 0;
    }
    static void *m2_pair_monomial(void *pair, int i) {
      return const_cast<void *>(reinterpret_cast<const void *>(
          reinterpret_cast<engine_RawArrayPair>(pair)->monoms->array[i]));
    }
    static void *m2_pair_coeff(void *pair, int i) {
      return const_cast<void *>(reinterpret_cast<const void *>(
          reinterpret_cast<engine_RawArrayPair>(pair)->coeffs->array[i]));
    }
    static void *m2_monomial_to_arrayint(const void *m) {
      return static_cast<void *>(
          IM2_RingElement_monomial_to_arrayint(
              static_cast<const EngineMonomial *>(m)));
    }
    static void *m2_re_gcd_impl(const void *a, const void *b) {
      const RingElement *x = static_cast<const RingElement *>(a);
      const RingElement *y = static_cast<const RingElement *>(b);
      try {
        return const_cast<RingElement *>(
            rawGCDRingElement(x, y, nullptr, 0));
      } catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in gcd"); return nullptr; }
    }
    static int m2_re_factor_impl(const void *f, void **factors, void **powers) {
      engine_RawRingElementArray fac = nullptr;
      M2_arrayint pw = nullptr;
      try {
        rawFactor(static_cast<const RingElement *>(f), &fac, &pw);
      } catch (const std::exception &e) { ERROR("%s", e.what()); return 1; }
      catch (...) { ERROR("unknown exception in factorization"); return 1; }
      if (fac == nullptr || pw == nullptr) return 1;
      *factors = static_cast<void *>(fac);
      *powers = static_cast<void *>(pw);
      return 0;
    }

    static void *m2_free_module_impl(const void *R, int rank) {
      return const_cast<FreeModule *>(
          IM2_FreeModule_make(static_cast<const Ring *>(R), rank));
    }
    static int m2_fm_rank(const void *F) {
      return IM2_FreeModule_rank(static_cast<const FreeModule *>(F));
    }
    static void *m2_fm_ring(const void *F) {
      return const_cast<Ring *>(
          IM2_FreeModule_ring(static_cast<const FreeModule *>(F)));
    }
    static void *m2_fm_to_string(const void *F) {
      return static_cast<void *>(
          IM2_FreeModule_to_string(static_cast<const FreeModule *>(F)));
    }

    static void *m2_matrix_make_impl(const void *R, int nrows, int ncols,
                                       const void *const *entries) {
      const FreeModule *F = IM2_FreeModule_make(static_cast<const Ring *>(R), nrows);
      if (F == nullptr) return nullptr;
      int n = nrows * ncols;
      engine_RawRingElementArray arr = nullptr;
      if (n > 0) {
        arr = static_cast<engine_RawRingElementArray>(
            std::malloc(sizeof(int) + n * sizeof(const RingElement *)));
        arr->len = n;
        for (int i = 0; i < n; i++)
          arr->array[i] = static_cast<const RingElement *>(entries[i]);
      }
      const Matrix *M = IM2_Matrix_make1(F, ncols, arr, 0);
      if (arr != nullptr) std::free(arr);
      return const_cast<Matrix *>(M);
    }
    static int m2_matrix_nrows(const void *M) {
      return IM2_Matrix_n_rows(static_cast<const Matrix *>(M));
    }
    static int m2_matrix_ncols(const void *M) {
      return IM2_Matrix_n_cols(static_cast<const Matrix *>(M));
    }
    static void *m2_matrix_entry(const void *M, int r, int c) {
      return const_cast<RingElement *>(
          IM2_Matrix_get_entry(static_cast<const Matrix *>(M), r, c));
    }
    static void *m2_matrix_transpose_impl(const void *M) {
      return const_cast<Matrix *>(
          IM2_Matrix_transpose(static_cast<const Matrix *>(M)));
    }
    static int m2_matrix_is_zero(const void *M) {
      return IM2_Matrix_is_zero(static_cast<const Matrix *>(M)) ? 1 : 0;
    }
    static int m2_matrix_is_equal(const void *M, const void *N) {
      return IM2_Matrix_is_equal(static_cast<const Matrix *>(M),
                                 static_cast<const Matrix *>(N));
    }
    static void *m2_matrix_ring(const void *M) {
      return const_cast<Ring *>(
          IM2_FreeModule_ring(IM2_Matrix_get_target(static_cast<const Matrix *>(M))));
    }
    static void *m2_matrix_to_string(const void *M) {
      return static_cast<void *>(
          IM2_Matrix_to_string(static_cast<const Matrix *>(M)));
    }
    static void *m2_matrix_add_impl(const void *M, const void *N) {
      const Matrix *A = static_cast<const Matrix *>(M);
      const Matrix *B = static_cast<const Matrix *>(N);
      try { return const_cast<Matrix *>((*A) + (*B)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in matrix addition"); return nullptr; }
    }
    static void *m2_matrix_sub_impl(const void *M, const void *N) {
      const Matrix *A = static_cast<const Matrix *>(M);
      const Matrix *B = static_cast<const Matrix *>(N);
      try { return const_cast<Matrix *>((*A) - (*B)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in matrix subtraction"); return nullptr; }
    }
    static void *m2_matrix_neg_impl(const void *M) {
      const Matrix *A = static_cast<const Matrix *>(M);
      try { return const_cast<Matrix *>(-(*A)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in matrix negation"); return nullptr; }
    }
    static void *m2_matrix_mul_impl(const void *M, const void *N) {
      const Matrix *A = static_cast<const Matrix *>(M);
      const Matrix *B = static_cast<const Matrix *>(N);
      try { return const_cast<Matrix *>((*A).mult(B, false)); }
      catch (const std::exception &e) { ERROR("%s", e.what()); return nullptr; }
      catch (...) { ERROR("unknown exception in matrix multiplication"); return nullptr; }
    }
    static void *m2_matrix_gb_impl(const void *M, int collect_syz,
                                     int algorithm, int strategy) {
      const Matrix *m = static_cast<const Matrix *>(M);
      M2_arrayint empty = m2_make_intarray(nullptr, 0);
      Computation *C = IM2_GB_make(
          m, collect_syz ? 1 : 0, 0, empty, 0, 0, algorithm, strategy, 10);
      std::free(empty);
      if (C == nullptr) return nullptr;
      if (rawStartComputation(C) == nullptr) return nullptr;
      const Matrix *G = rawGBGetMatrix(C);
      if (G == nullptr) return nullptr;
      return const_cast<Matrix *>(G);
    }
    static void *m2_matrix_remainder_impl(const void *M, const void *N,
                                           int algorithm, int strategy) {
      const Matrix *m = static_cast<const Matrix *>(M);
      const Matrix *n = static_cast<const Matrix *>(N);
      M2_arrayint empty = m2_make_intarray(nullptr, 0);
      Computation *C = IM2_GB_make(
          n, 0, 0, empty, 0, 0, algorithm, strategy, 10);
      std::free(empty);
      if (C == nullptr) return nullptr;
      if (rawStartComputation(C) == nullptr) return nullptr;
      return const_cast<Matrix *>(rawGBMatrixRemainder(C, m));
    }
    static int m2_matrix_contains_impl(const void *M, const void *N,
                                         int algorithm, int strategy) {
      const Matrix *m = static_cast<const Matrix *>(M);
      const Matrix *n = static_cast<const Matrix *>(N);
      M2_arrayint empty = m2_make_intarray(nullptr, 0);
      Computation *C = IM2_GB_make(
          n, 0, 0, empty, 0, 0, algorithm, strategy, 10);
      std::free(empty);
      if (C == nullptr) return -2;
      if (rawStartComputation(C) == nullptr) return -2;
      return IM2_GB_contains(C, m);
    }

    #ifdef M2_LIBRARY_VERSION
    #define M2_STRINGIFY_HELPER(x) #x
    #define M2_STRINGIFY(x) M2_STRINGIFY_HELPER(x)
    #endif
    static const char *m2_library_version_impl() {
    #ifdef M2_LIBRARY_VERSION
      return M2_STRINGIFY(M2_LIBRARY_VERSION);
    #else
      return "unknown";
    #endif
    }
    """
    void m2_initialize_impl()
    void m2_register_root(void *, size_t)
    void m2_unregister_root(void *, size_t)
    int m2_error_flag()
    const char *m2_take_error_message()
    int m2_string_len(void *)
    const char *m2_string_data(void *)
    int m2_arrayint_len(void *)
    int m2_arrayint_at(void *, int)
    int m2_ring_element_array_len(void *)
    void *m2_ring_element_array_at(void *, int)

    void *m2_ring_zz()
    void *m2_ring_qq()
    void *m2_ring_trivial_polyring()
    void *m2_ring_zzp_impl(unsigned long)
    void *m2_ring_zz_mod_impl(unsigned long)
    void *m2_ring_polyring_impl(const void *, int, const char *const *,
                                const char *, const int *, int,
                                const int *, int)
    void *m2_ring_quotient_impl(const void *, const void *)
    void *m2_ring_from_galois_quotient(const void *)
    long m2_ring_characteristic(const void *)
    int m2_ring_is_field(const void *)
    void *m2_ring_to_string(const void *)
    void *m2_ring_gen_impl(const void *, int)
    void *m2_ring_one_impl(const void *)
    void *m2_ring_zero_impl(const void *)
    void *m2_ring_from_int_impl(const void *, const char *)
    void *m2_ring_from_rational_str_impl(const void *, const char *, const char *)
    void *m2_conway_polynomial_impl(long, int, int)

    void *m2_ring_element_promote_impl(const void *, const void *)
    void *m2_ring_element_lift_impl(const void *, const void *, int *)
    void *m2_re_add_impl(const void *, const void *)
    void *m2_re_sub_impl(const void *, const void *)
    void *m2_re_mul_impl(const void *, const void *)
    void *m2_re_div_impl(const void *, const void *)
    void *m2_re_neg_impl(const void *)
    void *m2_re_pow_int_impl(const void *, int)
    void *m2_re_pow_big_impl(const void *, const char *)
    void *m2_re_invert_impl(const void *)
    void *m2_re_numerator_impl(const void *)
    void *m2_re_denominator_impl(const void *)
    void *m2_re_fraction_impl(const void *, const void *, const void *)
    int m2_re_is_zero(const void *)
    int m2_re_is_equal(const void *, const void *)
    void *m2_re_ring(const void *)
    void *m2_re_to_string(const void *)
    void *m2_re_list_form(const void *, const void *)
    int m2_pair_len(void *)
    void *m2_pair_monomial(void *, int)
    void *m2_pair_coeff(void *, int)
    void *m2_monomial_to_arrayint(const void *)
    void *m2_re_gcd_impl(const void *, const void *)
    int m2_re_factor_impl(const void *, void **, void **)

    void *m2_free_module_impl(const void *, int)
    int m2_fm_rank(const void *)
    void *m2_fm_ring(const void *)
    void *m2_fm_to_string(const void *)

    void *m2_matrix_make_impl(const void *, int, int, const void *const *)
    int m2_matrix_nrows(const void *)
    int m2_matrix_ncols(const void *)
    void *m2_matrix_entry(const void *, int, int)
    void *m2_matrix_transpose_impl(const void *)
    int m2_matrix_is_zero(const void *)
    int m2_matrix_is_equal(const void *, const void *)
    void *m2_matrix_ring(const void *)
    void *m2_matrix_to_string(const void *)
    void *m2_matrix_add_impl(const void *, const void *)
    void *m2_matrix_sub_impl(const void *, const void *)
    void *m2_matrix_neg_impl(const void *)
    void *m2_matrix_mul_impl(const void *, const void *)
    void *m2_matrix_gb_impl(const void *, int, int, int)
    void *m2_matrix_remainder_impl(const void *, const void *, int, int)
    int m2_matrix_contains_impl(const void *, const void *, int, int)
    const char *m2_library_version_impl()


# --- helper functions --------------------------------------------------------

cdef object _lock = threading.RLock()


cdef str _m2_string_to_str(void *s):
    cdef int n
    cdef const char *data
    if s == NULL:
        return ""
    n = m2_string_len(s)
    if n <= 0:
        return ""
    data = m2_string_data(s)
    return (<bytes>data[:n]).decode("utf-8", "replace")


cdef str _cstr(const char *s):
    if s == NULL:
        return ""
    return (<bytes>s).decode("utf-8", "replace")


cdef void _raise_error():
    cdef const char *msg = m2_take_error_message()
    cdef str text = _cstr(msg)
    if not text:
        text = "unknown Macaulay2 engine error"
    raise Macaulay2Error(text)


cdef void _check_error():
    if m2_error_flag():
        _raise_error()


cdef const void *_checked(const void *p):
    if p == NULL or m2_error_flag():
        _raise_error()
    return p


def init():
    """
    Initialise the Macaulay2 engine.

    Idempotent; called implicitly by every entry point.

    EXAMPLES::

        sage: from sage.libs.macaulay2 import init
        sage: init() is None
        True
    """
    m2_initialize_impl()
    return None


def version():
    """
    Return the version string of the Macaulay2 library, if known.

    EXAMPLES::

        sage: from sage.libs.macaulay2 import version
        sage: isinstance(version(), str)
        True
    """
    m2_initialize_impl()
    return _cstr(m2_library_version_impl())


# --- base wrappers -----------------------------------------------------------

cdef class Macaulay2


cdef class Macaulay2Ring:
    """
    A Macaulay2 ring.

    Rings are created through the methods of :class:`Macaulay2`.
    """

    cdef const void *_ptr
    cdef bint _rooted
    cdef object _session
    cdef str _kind
    cdef object _base
    cdef object _names
    cdef str _order
    cdef object _quotient_ideal
    cdef object _ambient
    cdef long _characteristic
    cdef long _p
    cdef int _n
    cdef str _variable
    cdef object _gf_generator
    cdef object _quotient_generator

    def __cinit__(self):
        self._ptr = NULL
        self._rooted = False
        self._session = None
        self._kind = "unknown"
        self._base = None
        self._names = ()
        self._order = "GRevLex"
        self._quotient_ideal = None
        self._ambient = None
        self._characteristic = 0
        self._p = 0
        self._n = 0
        self._variable = ""
        self._gf_generator = None
        self._quotient_generator = None

    cdef void _set_ptr(self, const void *p):
        self._ptr = p
        if not self._rooted:
            m2_register_root(<void*>(cython.address(self._ptr)), sizeof(void*))
            self._rooted = True

    def __dealloc__(self):
        if self._rooted:
            m2_unregister_root(<void*>(cython.address(self._ptr)), sizeof(void*))

    @property
    def session(self):
        return self._session

    @property
    def kind(self):
        """The kind of ring: ``'ZZ'``, ``'QQ'``, ``'ZZp'``, ``'ZZmod'``,
        ``'GF'``, ``'poly'`` or ``'quotient'``."""
        return self._kind

    @property
    def base_ring(self):
        return self._base

    @property
    def coefficient_ring(self):
        return self._base

    @property
    def ambient_ring(self):
        return self._ambient

    @property
    def names(self):
        return self._names

    @property
    def variable_names(self):
        return self._names

    @property
    def order(self):
        return self._order

    @property
    def quotient_ideal(self):
        return self._quotient_ideal

    @property
    def p(self):
        """The prime or modulus for finite rings ``ZZ/p`` or ``GF(p^n)``."""
        return self._p

    @property
    def degree(self):
        """The extension degree for a Galois field."""
        return self._n

    @property
    def variable_name(self):
        """The generator name of a Galois field."""
        return self._variable

    @property
    def characteristic(self):
        """The characteristic of the ring."""
        return int(self._characteristic)

    @property
    def is_field(self):
        """Whether the engine considers this ring a field."""
        with _lock:
            return bool(m2_ring_is_field(self._ptr))

    @property
    def ngens(self):
        return len(self._names)

    def to_string(self):
        """Return the engine's textual description of the ring."""
        cdef str text
        with _lock:
            text = _m2_string_to_str(m2_ring_to_string(self._ptr))
        return text.replace("QQGMP", "QQ").replace("AZZFlint/", "ZZ/")

    def __repr__(self):
        return self.to_string()

    def _same_ring(self, other):
        cdef Macaulay2Ring o
        if not isinstance(other, Macaulay2Ring):
            return False
        o = <Macaulay2Ring>other
        return self._ptr == o._ptr

    def __eq__(self, other):
        return self._same_ring(other)

    def __hash__(self):
        return hash(int(<size_t>self._ptr))

    cdef Macaulay2RingElement _wrap_element(self, const void *ptr):
        return _make_ring_element(self._session, self, ptr)

    def gen(self, int i):
        """Return the ``i``-th generator of this ring."""
        if i < 0:
            i += len(self._names)
        if i < 0 or i >= len(self._names):
            raise IndexError("generator index out of range")
        with _lock:
            if self._kind == "GF" and self._gf_generator is not None and i == 0:
                return self._gf_generator
            p = _checked(m2_ring_gen_impl(self._ptr, i))
            return self._wrap_element(p)

    def gens(self):
        """Return the tuple of generators of this ring."""
        return tuple(self.gen(i) for i in range(len(self._names)))

    def one(self):
        """Return the multiplicative identity of this ring."""
        with _lock:
            p = _checked(m2_ring_one_impl(self._ptr))
            return self._wrap_element(p)

    def zero(self):
        """Return the zero element of this ring."""
        with _lock:
            p = _checked(m2_ring_zero_impl(self._ptr))
            return self._wrap_element(p)

    def from_int(self, n):
        """Return the image of the Python integer ``n`` in this ring."""
        cdef bytes bs = str(int(n)).encode("ascii")
        with _lock:
            p = _checked(m2_ring_from_int_impl(self._ptr, bs))
            return self._wrap_element(p)

    def from_rational(self, num, den=1):
        """Return the image of the rational number ``num/den`` in this ring."""
        cdef bytes bn = str(int(num)).encode("ascii")
        cdef bytes bd = str(int(den)).encode("ascii")
        if int(den) == 1:
            return self.from_int(int(num))
        with _lock:
            p = _checked(m2_ring_from_rational_str_impl(self._ptr, bn, bd))
            return self._wrap_element(p)

    cdef Macaulay2RingElement _coerce(self, value):
        cdef Macaulay2RingElement v
        if isinstance(value, Macaulay2RingElement):
            v = <Macaulay2RingElement>value
            if v._ring._ptr == self._ptr:
                if v._ring is self:
                    return v
                return self._wrap_element(v._ptr)
            promoted = v.promote(self)
            if promoted is not None:
                return promoted
            raise TypeError("cannot coerce ring element into this ring")
        if isinstance(value, bool):
            return self.one() if value else self.zero()
        if isinstance(value, numbers.Integral):
            return self.from_int(int(value))
        if isinstance(value, numbers.Rational):
            num = value.numerator
            den = value.denominator
            if callable(num):
                num = num()
            if callable(den):
                den = den()
            return self.from_rational(int(num), int(den))
        if isinstance(value, Macaulay2Ring):
            return self.from_int(1)
        raise TypeError("cannot coerce %r into a Macaulay2 ring element" % (value,))

    def __call__(self, value):
        return self._coerce(value)

    def free_module(self, int rank):
        """Return the free module of the given rank over this ring."""
        if rank < 0:
            raise ValueError("rank must be non-negative")
        with _lock:
            p = _checked(m2_free_module_impl(self._ptr, rank))
            return _make_free_module(self._session, self, p)

    def matrix(self, rows):
        """
        Return a matrix over this ring from a list of rows (row major).

        Entries may be ring elements of this ring or Python integers.
        """
        rows = list(rows)
        cdef int nrows = len(rows)
        cdef int ncols = 0
        if nrows:
            ncols = len(rows[0])
            for row in rows:
                if len(row) != ncols:
                    raise ValueError("rows must have the same length")
        cdef const void **entries = NULL
        cdef int i, j, k = 0
        cdef list keep = []
        cdef Macaulay2RingElement e
        if nrows * ncols:
            entries = <const void **>malloc(nrows * ncols * sizeof(void*))
            try:
                for i in range(nrows):
                    for j in range(ncols):
                        e = self._coerce(rows[i][j])
                        keep.append(e)
                        entries[k] = e._ptr
                        k += 1
                with _lock:
                    p = _checked(m2_matrix_make_impl(self._ptr, nrows, ncols, entries))
            finally:
                free(entries)
        else:
            with _lock:
                p = _checked(m2_matrix_make_impl(self._ptr, nrows, ncols, NULL))
        return _make_matrix(self._session, self, p)

    def ideal(self, gens):
        """Return the ideal generated by ``gens`` as a one-row matrix."""
        gens = list(gens)
        return self.matrix([gens])

    def quotient(self, ideal):
        """Return the quotient ring by the given ideal (a one-row matrix)."""
        cdef Macaulay2Matrix im
        cdef Macaulay2Ring r
        if isinstance(ideal, Macaulay2RingElement):
            ideal = self.ideal([ideal])
        elif not isinstance(ideal, Macaulay2Matrix):
            ideal = self.ideal(ideal)
        im = <Macaulay2Matrix>ideal
        if im._ring._ptr != self._ptr:
            raise TypeError("ideal must be over the same ring")
        with _lock:
            p = _checked(m2_ring_quotient_impl(self._ptr, im._ptr))
        r = _make_ring(self._session, p, "quotient")
        r._base = self
        r._ambient = self
        r._names = self._names
        r._order = self._order
        r._quotient_ideal = im
        r._characteristic = self.characteristic
        return r


cdef class Macaulay2RingElement:
    """
    An element of a :class:`Macaulay2Ring`.
    """

    cdef const void *_ptr
    cdef bint _rooted
    cdef Macaulay2Ring _ring

    def __cinit__(self):
        self._ptr = NULL
        self._rooted = False
        self._ring = None

    cdef void _set_ptr(self, const void *p):
        self._ptr = p
        if not self._rooted:
            m2_register_root(<void*>(cython.address(self._ptr)), sizeof(void*))
            self._rooted = True

    def __dealloc__(self):
        if self._rooted:
            m2_unregister_root(<void*>(cython.address(self._ptr)), sizeof(void*))

    @property
    def ring(self):
        return self._ring

    def to_string(self):
        """Return the engine's ``toString`` representation of this element.

        For the finite rings ``ZZ/p`` and ``ZZ/n`` the engine's balanced
        integer representative is normalized to the standard representative
        in ``0, ..., p-1`` (or ``0, ..., n-1``).
        """
        with _lock:
            text = _m2_string_to_str(m2_re_to_string(self._ptr))
        kind = self._ring._kind
        if kind in ("ZZp", "ZZmod"):
            try:
                value = int(text.strip())
                return str(value % self._ring._p)
            except (TypeError, ValueError):
                pass
        return text

    def __repr__(self):
        return self.to_string()

    def is_zero(self):
        return bool(m2_re_is_zero(self._ptr))

    def __bool__(self):
        return not self.is_zero()

    def _coerce_other(self, other):
        cdef Macaulay2RingElement o
        if isinstance(other, Macaulay2RingElement):
            o = <Macaulay2RingElement>other
            if o._ring._ptr == self._ring._ptr:
                return other
        return self._ring._coerce(other)

    def is_equal(self, other):
        cdef Macaulay2RingElement o = self._coerce_other(other)
        return bool(m2_re_is_equal(self._ptr, o._ptr))

    def __eq__(self, other):
        try:
            return self.is_equal(other)
        except Exception:
            return False

    def __hash__(self):
        return hash(self.to_string())

    def _binop(self, other, op):
        cdef Macaulay2Ring ring = self._ring
        cdef Macaulay2RingElement o
        cdef Macaulay2RingElement aelem
        cdef Macaulay2RingElement belem
        cdef const void *aptr = self._ptr
        cdef const void *bptr
        cdef const void *p
        if isinstance(other, Macaulay2RingElement):
            o = <Macaulay2RingElement>other
            if o._ring._ptr == ring._ptr:
                bptr = o._ptr
            else:
                belem = o.promote(ring)
                if belem is not None:
                    bptr = belem._ptr
                else:
                    aelem = self.promote(o._ring)
                    if aelem is None:
                        raise TypeError("cannot coerce operands to a common ring")
                    ring = o._ring
                    aptr = aelem._ptr
                    bptr = o._ptr
        else:
            bptr = ring._coerce(other)._ptr
        with _lock:
            if op == 0:
                p = m2_re_add_impl(aptr, bptr)
            elif op == 1:
                p = m2_re_sub_impl(aptr, bptr)
            elif op == 2:
                p = m2_re_mul_impl(aptr, bptr)
            else:
                p = m2_re_div_impl(aptr, bptr)
            p = _checked(p)
        return _make_ring_element(ring._session, ring, p)

    def __add__(self, other):
        return self._binop(other, 0)

    def __radd__(self, other):
        return self._ring._coerce(other)._binop(self, 0)

    def __sub__(self, other):
        return self._binop(other, 1)

    def __rsub__(self, other):
        return self._ring._coerce(other)._binop(self, 1)

    def __mul__(self, other):
        return self._binop(other, 2)

    def __rmul__(self, other):
        return self._ring._coerce(other)._binop(self, 2)

    def __truediv__(self, other):
        return self._binop(other, 3)

    def __rtruediv__(self, other):
        return self._ring._coerce(other)._binop(self, 3)

    def __neg__(self):
        cdef const void *p
        with _lock:
            p = _checked(m2_re_neg_impl(self._ptr))
        return _make_ring_element(self._ring._session, self._ring, p)

    def __pos__(self):
        return self

    def __pow__(self, exponent):
        cdef const void *p
        cdef bytes bs
        cdef int n
        if isinstance(exponent, int):
            n = <int>exponent
            with _lock:
                p = _checked(m2_re_pow_int_impl(self._ptr, n))
        else:
            bs = str(int(exponent)).encode("ascii")
            with _lock:
                p = _checked(m2_re_pow_big_impl(self._ptr, bs))
        return _make_ring_element(self._ring._session, self._ring, p)

    def invert(self):
        """Return the multiplicative inverse, where defined."""
        cdef const void *p
        with _lock:
            p = _checked(m2_re_invert_impl(self._ptr))
        return _make_ring_element(self._ring._session, self._ring, p)

    def numerator(self):
        """Return the numerator of a fraction ring element."""
        cdef const void *p
        cdef Macaulay2Ring target
        with _lock:
            p = _checked(m2_re_numerator_impl(self._ptr))
        # The engine returns QQ numerator in ZZ; determine by its ring pointer.
        cdef const void *rptr = m2_re_ring(p)
        if self._ring._kind == "QQ":
            target = self._ring._session.ring_zz()
        else:
            target = self._ring
        return _make_ring_element(self._ring._session, target, p)

    def denominator(self):
        """Return the denominator of a fraction ring element."""
        cdef const void *p
        cdef Macaulay2Ring target
        with _lock:
            p = _checked(m2_re_denominator_impl(self._ptr))
        if self._ring._kind == "QQ":
            target = self._ring._session.ring_zz()
        else:
            target = self._ring
        return _make_ring_element(self._ring._session, target, p)

    def fraction(self, other):
        """Return ``self / other`` as an element of the fraction ring."""
        cdef Macaulay2RingElement o = self._coerce_other(other)
        cdef const void *p
        with _lock:
            p = _checked(m2_re_fraction_impl(self._ring._ptr, self._ptr, o._ptr))
        return _make_ring_element(self._ring._session, self._ring, p)

    def promote(self, target):
        """Promote this element to ``target``, if the natural map exists."""
        cdef const void *p
        cdef Macaulay2Ring t
        if not isinstance(target, Macaulay2Ring):
            raise TypeError("target must be a Macaulay2Ring")
        t = <Macaulay2Ring>target
        if t._ptr == self._ring._ptr:
            return self
        # Promoting an integer into a Galois field is done by constructing
        # the image from the integer; the engine has no direct map.
        if t._kind == "GF" and self._ring._kind in ("ZZ", "ZZp", "ZZmod"):
            try:
                return t.from_int(int(self.to_string().strip()))
            except (TypeError, ValueError):
                pass
        if t._kind == "GF" and t._ambient is not None:
            ambient = <Macaulay2Ring>t._ambient
            if self._ring._ptr == ambient._ptr:
                with _lock:
                    if m2_error_flag():
                        _raise_error()
                    p = m2_ring_element_promote_impl(t._ptr, self._ptr)
                    if p != NULL and not m2_error_flag():
                        return _make_ring_element(self._ring._session, t, p)
                    if m2_error_flag():
                        (m2_take_error_message())
            return None
        if t._kind == "QQ" and self._ring._kind == "ZZ":
            with _lock:
                if m2_error_flag():
                    _raise_error()
                p = m2_ring_element_promote_impl(t._ptr, self._ptr)
                if p != NULL and not m2_error_flag():
                    return _make_ring_element(self._ring._session, t, p)
                if m2_error_flag():
                    m2_take_error_message()
            return None
        if t._kind == "ZZp" and self._ring._kind == "ZZ":
            with _lock:
                if m2_error_flag():
                    _raise_error()
                p = m2_ring_element_promote_impl(t._ptr, self._ptr)
                if p != NULL and not m2_error_flag():
                    return _make_ring_element(self._ring._session, t, p)
                if m2_error_flag():
                    m2_take_error_message()
            return None
        if t._kind == "poly":
            if t._base is not None:
                base = <Macaulay2Ring>t._base
                if self._ring._ptr == base._ptr:
                    with _lock:
                        if m2_error_flag():
                            _raise_error()
                        p = m2_ring_element_promote_impl(t._ptr, self._ptr)
                        if p != NULL and not m2_error_flag():
                            return _make_ring_element(self._ring._session, t, p)
                        if m2_error_flag():
                            m2_take_error_message()
                    return None
                mid = self.promote(base)
                if mid is not None:
                    return mid.promote(t)
            return None
        if t._kind == "quotient":
            if t._ambient is not None:
                ambient = <Macaulay2Ring>t._ambient
                if self._ring._ptr == ambient._ptr:
                    with _lock:
                        if m2_error_flag():
                            _raise_error()
                        p = m2_ring_element_promote_impl(t._ptr, self._ptr)
                        if p != NULL and not m2_error_flag():
                            return _make_ring_element(self._ring._session, t, p)
                        if m2_error_flag():
                            m2_take_error_message()
                    return None
                mid = self.promote(ambient)
                if mid is not None:
                    return mid.promote(t)
            return None
        # For other field extensions (e.g. fraction fields) try the engine
        # only when the target advertises the source as its base ring.
        if t._base is not None:
            base = <Macaulay2Ring>t._base
            if self._ring._ptr == base._ptr:
                with _lock:
                    if m2_error_flag():
                        _raise_error()
                    p = m2_ring_element_promote_impl(t._ptr, self._ptr)
                    if p != NULL and not m2_error_flag():
                        return _make_ring_element(self._ring._session, t, p)
                    if m2_error_flag():
                        m2_take_error_message()
        return None

    def lift(self, source):
        """Lift this element to ``source``, returning ``None`` if impossible."""
        cdef const void *p
        cdef int success = 0
        cdef Macaulay2Ring s
        if not isinstance(source, Macaulay2Ring):
            raise TypeError("source must be a Macaulay2Ring")
        s = <Macaulay2Ring>source
        with _lock:
            p = m2_ring_element_lift_impl(s._ptr, self._ptr, &success)
            if m2_error_flag():
                m2_take_error_message()
                return None
        if not success or p == NULL:
            return None
        return _make_ring_element(self._ring._session, s, p)

    def list_form(self):
        """
        Return the terms of a polynomial as ``(coefficient, exponents)``.

        The coefficient is a ring element of the coefficient ring and the
        exponents are a tuple with one entry per variable.
        """
        cdef Macaulay2Ring coeff_ring
        cdef Macaulay2Ring ambient
        cdef void *pair
        cdef const void *cpair
        cdef int nterms, i, j, alen, nvars
        cdef void *mon
        cdef void *aw
        cdef void *coeff_ptr
        cdef list result = []
        cdef list vals
        cdef list arr
        cdef tuple exps
        cdef int exp, power
        if self._ring._kind == "poly":
            coeff_ring = self._ring._base
            nvars = len(self._ring._names)
        elif self._ring._kind == "quotient":
            ambient = <Macaulay2Ring>self._ring._ambient
            coeff_ring = ambient._base
            nvars = len(ambient._names)
        else:
            raise TypeError("list_form is defined for polynomial ring elements")
        with _lock:
            cpair = _checked(m2_re_list_form(coeff_ring._ptr, self._ptr))
            pair = <void*>cpair
            nterms = m2_pair_len(pair)
        for i in range(nterms):
            mon = m2_pair_monomial(pair, i)
            coeff_ptr = m2_pair_coeff(pair, i)
            aw = m2_monomial_to_arrayint(mon)
            alen = m2_arrayint_len(aw)
            arr = [0] * nvars
            j = 1
            while j + 1 < alen:
                exp = m2_arrayint_at(aw, j)
                power = m2_arrayint_at(aw, j + 1)
                if 0 <= exp < nvars:
                    arr[exp] = power
                j += 2
            exps = tuple(arr)
            coeff = _make_ring_element(self._ring._session, coeff_ring, coeff_ptr)
            result.append((coeff, exps))
        return result

    def gcd(self, other):
        """Return the greatest common divisor with ``other``."""
        cdef Macaulay2RingElement o = self._coerce_other(other)
        cdef const void *p
        with _lock:
            p = _checked(m2_re_gcd_impl(self._ptr, o._ptr))
        return _make_ring_element(self._ring._session, self._ring, p)

    def factor(self):
        """
        Return the factorization as a list of ``(factor, multiplicity)``.

        EXAMPLES::

            sage: from sage.libs.macaulay2 import Macaulay2
            sage: M = Macaulay2()
            sage: R = M.ring_polynomial(M.ring_zz(), ('x',))
            sage: x, = R.gens()
            sage: [(str(f), e) for f, e in ((x - 1) * (x + 1) ** 2).factor()]
            [('x-1', 1), ('x+1', 2)]
        """
        cdef void *fac = NULL
        cdef void *pw = NULL
        cdef int rc, n, i
        cdef list result = []
        with _lock:
            rc = m2_re_factor_impl(self._ptr, &fac, &pw)
            if rc != 0 or m2_error_flag():
                _raise_error()
            n = m2_ring_element_array_len(fac)
            for i in range(n):
                fptr = m2_ring_element_array_at(fac, i)
                f = _make_ring_element(self._ring._session, self._ring, fptr)
                result.append((f, int(m2_arrayint_at(pw, i))))
        if len(result) > 1:
            one = self._ring.one()
            result = [(f, e) for f, e in result if not f.is_equal(one)]
        return result


cdef class Macaulay2FreeModule:
    """
    A free module over a :class:`Macaulay2Ring`.
    """

    cdef const void *_ptr
    cdef bint _rooted
    cdef Macaulay2Ring _ring

    def __cinit__(self):
        self._ptr = NULL
        self._rooted = False
        self._ring = None

    cdef void _set_ptr(self, const void *p):
        self._ptr = p
        if not self._rooted:
            m2_register_root(<void*>(cython.address(self._ptr)), sizeof(void*))
            self._rooted = True

    def __dealloc__(self):
        if self._rooted:
            m2_unregister_root(<void*>(cython.address(self._ptr)), sizeof(void*))

    @property
    def ring(self):
        return self._ring

    def rank(self):
        return int(m2_fm_rank(self._ptr))

    def to_string(self):
        with _lock:
            return _m2_string_to_str(m2_fm_to_string(self._ptr))

    def __repr__(self):
        return self.to_string()


cdef class Macaulay2Matrix:
    """
    A matrix over a :class:`Macaulay2Ring`.
    """

    cdef const void *_ptr
    cdef bint _rooted
    cdef Macaulay2Ring _ring
    cdef int _nrows
    cdef int _ncols

    def __cinit__(self):
        self._ptr = NULL
        self._rooted = False
        self._ring = None
        self._nrows = 0
        self._ncols = 0

    cdef void _set_ptr(self, const void *p):
        self._ptr = p
        if not self._rooted:
            m2_register_root(<void*>(cython.address(self._ptr)), sizeof(void*))
            self._rooted = True

    def __dealloc__(self):
        if self._rooted:
            m2_unregister_root(<void*>(cython.address(self._ptr)), sizeof(void*))

    @property
    def ring(self):
        return self._ring

    def nrows(self):
        return self._nrows

    def ncols(self):
        return self._ncols

    def numrows(self):
        return self._nrows

    def numcols(self):
        return self._ncols

    def entry(self, int r, int c):
        """Return the entry at row ``r`` and column ``c`` (zero based)."""
        if r < 0 or r >= self._nrows or c < 0 or c >= self._ncols:
            raise IndexError("matrix index out of range")
        with _lock:
            p = _checked(m2_matrix_entry(self._ptr, r, c))
        return _make_ring_element(self._ring._session, self._ring, p)

    def entries(self):
        """Return the entries as a tuple of rows of ring elements."""
        return tuple(tuple(self.entry(r, c) for c in range(self._ncols))
                     for r in range(self._nrows))

    def transpose(self):
        cdef const void *p
        with _lock:
            p = _checked(m2_matrix_transpose_impl(self._ptr))
        m = _make_matrix(self._ring._session, self._ring, p)
        m._nrows = self._ncols
        m._ncols = self._nrows
        return m

    def is_zero(self):
        return bool(m2_matrix_is_zero(self._ptr))

    def __eq__(self, other):
        cdef Macaulay2Matrix o
        if not isinstance(other, Macaulay2Matrix):
            return False
        o = <Macaulay2Matrix>other
        return m2_matrix_is_equal(self._ptr, o._ptr) == 1

    def __hash__(self):
        return hash(self.to_string())

    def to_string(self):
        """Return the engine's textual representation of the matrix."""
        with _lock:
            return _m2_string_to_str(m2_matrix_to_string(self._ptr))

    def __repr__(self):
        return self.to_string()

    def __add__(self, other):
        cdef const void *p
        cdef Macaulay2Matrix o
        if not isinstance(other, Macaulay2Matrix):
            raise TypeError("can only add matrices")
        o = <Macaulay2Matrix>other
        with _lock:
            p = _checked(m2_matrix_add_impl(self._ptr, o._ptr))
        return _make_matrix_from_ptr(self._ring._session, self._ring, p)

    def __sub__(self, other):
        cdef const void *p
        cdef Macaulay2Matrix o
        if not isinstance(other, Macaulay2Matrix):
            raise TypeError("can only subtract matrices")
        o = <Macaulay2Matrix>other
        with _lock:
            p = _checked(m2_matrix_sub_impl(self._ptr, o._ptr))
        return _make_matrix_from_ptr(self._ring._session, self._ring, p)

    def __neg__(self):
        cdef const void *p
        with _lock:
            p = _checked(m2_matrix_neg_impl(self._ptr))
        return _make_matrix_from_ptr(self._ring._session, self._ring, p)

    def __mul__(self, other):
        cdef const void *p
        cdef Macaulay2Matrix o
        if isinstance(other, Macaulay2Matrix):
            o = <Macaulay2Matrix>other
            with _lock:
                p = _checked(m2_matrix_mul_impl(self._ptr, o._ptr))
            return _make_matrix_from_ptr(self._ring._session, self._ring, p)
        if isinstance(other, Macaulay2RingElement):
            b = other._coerce(self._ring)
            entries = [[self.entry(r, c) * b for c in range(self._ncols)]
                       for r in range(self._nrows)]
            return self._ring.matrix(entries)
        if isinstance(other, int):
            b = self._ring.from_int(other)
            entries = [[self.entry(r, c) * b for c in range(self._ncols)]
                       for r in range(self._nrows)]
            return self._ring.matrix(entries)
        raise TypeError("cannot multiply matrix by %r" % (other,))

    def __rmul__(self, other):
        if isinstance(other, int) or isinstance(other, Macaulay2RingElement):
            return self.__mul__(other)
        return NotImplemented

    def groebner_basis(self, algorithm=0, strategy=0, collect_syz=False):
        """
        Compute a Groebner basis of the columns of this matrix.

        The matrix is normally a one-row ideal matrix.
        """
        cdef const void *p
        with _lock:
            p = _checked(m2_matrix_gb_impl(self._ptr, int(bool(collect_syz)),
                                           int(algorithm), int(strategy)))
        return _make_matrix_from_ptr(self._ring._session, self._ring, p)

    def remainder(self, value, algorithm=0, strategy=0):
        """
        Reduce ``value`` (a ring element or matrix) by this ideal.

        This matrix is interpreted as an ideal/submodule; a Groebner basis is
        computed from it.
        """
        cdef const void *p
        cdef const void *vptr
        cdef Macaulay2Matrix vm
        cdef bint element = False
        cdef Macaulay2RingElement e
        if isinstance(value, Macaulay2RingElement):
            e = self._ring._coerce(value)
            vm = self._ring.matrix([[e]])
            vptr = vm._ptr
            element = True
        elif isinstance(value, Macaulay2Matrix):
            vm = value
            vptr = vm._ptr
        else:
            raise TypeError("value must be a ring element or matrix")
        with _lock:
            p = _checked(m2_matrix_remainder_impl(vptr, self._ptr,
                                                  int(algorithm), int(strategy)))
        result = _make_matrix_from_ptr(self._ring._session, self._ring, p)
        if element:
            return result.entry(0, 0)
        return result

    def contains(self, value, algorithm=0, strategy=0):
        """Return whether ``value`` lies in this ideal/submodule."""
        cdef const void *vptr
        cdef Macaulay2Matrix vm
        cdef bint element = False
        cdef Macaulay2RingElement e
        if isinstance(value, Macaulay2RingElement):
            e = self._ring._coerce(value)
            vm = self._ring.matrix([[e]])
            vptr = vm._ptr
            element = True
        elif isinstance(value, Macaulay2Matrix):
            vm = value
            vptr = vm._ptr
        else:
            raise TypeError("value must be a ring element or matrix")
        with _lock:
            r = m2_matrix_contains_impl(vptr, self._ptr, int(algorithm), int(strategy))
            if m2_error_flag():
                _raise_error()
        return r == -1


# --- construction helpers ----------------------------------------------------

cdef Macaulay2Ring _make_ring(Macaulay2 session, const void *ptr, str kind):
    cdef Macaulay2Ring r = Macaulay2Ring.__new__(Macaulay2Ring)
    r._session = session
    r._set_ptr(ptr)
    r._kind = kind
    return r


cdef Macaulay2RingElement _make_ring_element(
        Macaulay2 session, Macaulay2Ring ring, const void *ptr):
    cdef Macaulay2RingElement e = Macaulay2RingElement.__new__(Macaulay2RingElement)
    e._ring = ring
    e._set_ptr(ptr)
    return e


cdef Macaulay2FreeModule _make_free_module(
        Macaulay2 session, Macaulay2Ring ring, const void *ptr):
    cdef Macaulay2FreeModule F = Macaulay2FreeModule.__new__(Macaulay2FreeModule)
    F._ring = ring
    F._set_ptr(ptr)
    return F


cdef Macaulay2Matrix _make_matrix(
        Macaulay2 session, Macaulay2Ring ring, const void *ptr):
    cdef Macaulay2Matrix m = Macaulay2Matrix.__new__(Macaulay2Matrix)
    m._ring = ring
    m._set_ptr(ptr)
    m._nrows = m2_matrix_nrows(ptr)
    m._ncols = m2_matrix_ncols(ptr)
    return m


cdef Macaulay2Matrix _make_matrix_from_ptr(
        Macaulay2 session, Macaulay2Ring ring, const void *ptr):
    return _make_matrix(session, ring, ptr)


# --- the engine handle -------------------------------------------------------

cdef class Macaulay2:
    """
    A handle on the process-wide Macaulay2 engine.

    EXAMPLES::

        sage: from sage.libs.macaulay2 import Macaulay2
        sage: M = Macaulay2()
        sage: R = M.ring_qq()
        sage: R.characteristic
        0
        sage: M.ring_zzp(7).characteristic
        7
    """

    cdef object _cache
    cdef object _zz
    cdef object _qq

    def __cinit__(self):
        m2_initialize_impl()
        self._cache = {}
        self._zz = None
        self._qq = None

    def ring_zz(self):
        """Return the ring of integers ``ZZ``."""
        cdef Macaulay2Ring r
        if self._zz is None:
            with _lock:
                p = _checked(m2_ring_zz())
            r = _make_ring(self, p, "ZZ")
            r._names = ()
            r._characteristic = 0
            self._zz = r
        return self._zz

    def ring_qq(self):
        """Return the rational field ``QQ``."""
        cdef Macaulay2Ring r
        if self._qq is None:
            with _lock:
                p = _checked(m2_ring_qq())
            r = _make_ring(self, p, "QQ")
            r._names = ()
            r._characteristic = 0
            self._qq = r
        return self._qq

    def ring_zzp(self, unsigned long p):
        """Return the prime field ``ZZ/p``."""
        cdef Macaulay2Ring r
        if p < 2:
            raise ValueError("p must be a prime")
        key = ("zzp", p)
        r = self._cache.get(key)
        if r is None:
            with _lock:
                ptr = _checked(m2_ring_zzp_impl(p))
            r = _make_ring(self, ptr, "ZZp")
            r._names = ()
            r._characteristic = p
            r._p = p
            r._n = 1
            self._cache[key] = r
        return r

    def ring_zz_mod(self, unsigned long n):
        """Return the ring ``ZZ/n`` for composite ``n`` (engine quotient of ZZ[])."""
        cdef Macaulay2Ring r
        if n == 0:
            raise ValueError("n must be nonzero")
        if n >= 2:
            d = 2
            is_prime = True
            while d * d <= n:
                if n % d == 0:
                    is_prime = False
                    break
                d += 1
            if is_prime:
                return self.ring_zzp(n)
        key = ("zzmod", n)
        r = self._cache.get(key)
        if r is None:
            with _lock:
                ptr = _checked(m2_ring_zz_mod_impl(n))
            r = _make_ring(self, ptr, "ZZmod")
            r._names = ()
            r._p = n
            r._n = 1
            r._characteristic = n
            self._cache[key] = r
        return r

    def ring_polynomial(self, base, names, order="GRevLex",
                         degrees=None, hefts=None):
        """
        Return a polynomial ring over ``base`` in the variables ``names``.

        EXAMPLES::

            sage: from sage.libs.macaulay2 import Macaulay2
            sage: M = Macaulay2()
            sage: R = M.ring_polynomial(M.ring_qq(), ('x', 'y'))
            sage: R.names
            ('x', 'y')
            sage: R.characteristic
            0
        """
        cdef Macaulay2Ring br
        cdef Macaulay2Ring r
        if not isinstance(base, Macaulay2Ring):
            raise TypeError("base must be a Macaulay2Ring")
        br = <Macaulay2Ring>base
        names = tuple(str(x) for x in names)
        n = len(names)
        if n == 0:
            raise ValueError("a polynomial ring needs at least one variable")
        if degrees is None:
            degs = [1] * n
        else:
            degs = [int(d) for d in degrees]
            if len(degs) == 1:
                degs = degs * n
            if len(degs) != n:
                raise ValueError("degrees must have one entry per variable")
        if hefts is None:
            heft_list = [1]
        else:
            heft_list = [int(h) for h in hefts]
        key = ("poly", <size_t>br._ptr, names, str(order), tuple(degs), tuple(heft_list))
        r = self._cache.get(key)
        if r is not None:
            return r
        cdef char **cnames = <char **>malloc(n * sizeof(char *))
        cdef int *cdegs = <int *>malloc(len(degs) * sizeof(int))
        cdef int *chefts = <int *>malloc(len(heft_list) * sizeof(int))
        cdef list keep_names = []
        cdef int i
        if cnames == NULL or cdegs == NULL or chefts == NULL:
            if cnames != NULL: free(cnames)
            if cdegs != NULL: free(cdegs)
            if chefts != NULL: free(chefts)
            raise MemoryError()
        try:
            for i in range(n):
                b = names[i].encode("utf-8")
                keep_names.append(b)
                cnames[i] = b
            for i in range(len(degs)):
                cdegs[i] = degs[i]
            for i in range(len(heft_list)):
                chefts[i] = heft_list[i]
            b_order = str(order).encode("utf-8")
            with _lock:
                ptr = _checked(m2_ring_polyring_impl(
                    br._ptr, n, <const char *const *>cnames, b_order,
                    cdegs, len(degs), chefts, len(heft_list)))
        finally:
            free(cnames)
            free(cdegs)
            free(chefts)
        r = _make_ring(self, ptr, "poly")
        r._base = br
        r._names = names
        r._order = str(order)
        r._characteristic = br.characteristic
        self._cache[key] = r
        return r

    def ring_galois_field(self, long p, int n=1, str variable="a"):
        """
        Return the Galois field ``GF(p^n)`` with generator named ``variable``.

        EXAMPLES::

            sage: from sage.libs.macaulay2 import Macaulay2
            sage: M = Macaulay2()
            sage: F = M.ring_galois_field(7, 2)
            sage: a = F.gen(0)
            sage: a ** 48 == F.one()
            True
        """
        if p < 2:
            raise ValueError("p must be a prime")
        if n < 1:
            raise ValueError("n must be positive")
        cdef Macaulay2Ring base
        cdef Macaulay2Ring R
        cdef Macaulay2Ring QR
        cdef Macaulay2Ring gf
        if n == 1:
            return self.ring_zzp(p)
        key = ("gf", p, n, variable)
        r = self._cache.get(key)
        if r is not None:
            return r
        base = self.ring_zzp(p)
        R = self.ring_polynomial(base, (variable,), "GRevLex")
        a = R.gen(0)
        cdef void *aw = NULL
        cdef int alen
        conway = None
        with _lock:
            aw = m2_conway_polynomial_impl(p, n, 1)
            if m2_error_flag():
                _raise_error()
            alen = m2_arrayint_len(aw)
            coeffs = [m2_arrayint_at(aw, i) for i in range(alen)]
        if not coeffs:
            raise Macaulay2Error("no irreducible polynomial found for GF(%s^%s)" % (p, n))
        f = base.zero()
        for i, c in enumerate(coeffs):
            if c:
                f = f + base.from_int(c) * a ** i
        ideal = R.matrix([[f]])
        QR = R.quotient(ideal)
        qa = QR.gen(0)
        with _lock:
            gf_ptr = _checked(m2_ring_from_galois_quotient((<Macaulay2RingElement>qa)._ptr))
        gf = _make_ring(self, gf_ptr, "GF")
        gf._base = base
        gf._names = (variable,)
        gf._order = "GRevLex"
        gf._characteristic = p
        gf._p = p
        gf._n = n
        gf._variable = variable
        gf._ambient = QR
        gf._quotient_ideal = ideal
        # promote the quotient generator to the field
        gen = qa.promote(gf)
        if gen is None:
            gen = gf.gen(0)
        gf._gf_generator = gen
        gf._quotient_generator = qa
        self._cache[key] = gf
        return gf

    def free_module(self, ring, int rank):
        """Return the free module of ``rank`` over ``ring``."""
        if not isinstance(ring, Macaulay2Ring):
            raise TypeError("ring must be a Macaulay2Ring")
        return ring.free_module(rank)

    def matrix(self, ring, rows):
        """Return a matrix over ``ring`` from a list of rows."""
        if not isinstance(ring, Macaulay2Ring):
            raise TypeError("ring must be a Macaulay2Ring")
        return ring.matrix(rows)

    def ideal(self, ring, gens):
        """Return an ideal of ``ring`` as a one-row matrix."""
        if not isinstance(ring, Macaulay2Ring):
            raise TypeError("ring must be a Macaulay2Ring")
        return ring.ideal(gens)


cdef Macaulay2 _default_session = None


def macaulay2():
    """
    Return the shared :class:`Macaulay2` engine handle.

    EXAMPLES::

        sage: from sage.libs.macaulay2 import macaulay2
        sage: macaulay2().ring_zz().characteristic
        0
    """
    global _default_session
    if _default_session is None:
        _default_session = Macaulay2()
    return _default_session
