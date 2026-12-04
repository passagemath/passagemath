The doctester records which example last set ``_``, the result of the
previous example, so that it can warn when ``_`` is used after an example
with tags.

An earlier example without tags does not hide the example that set ``_``
last::

    sage: 1
    1
    sage: 2  # optional - foo
    2
    sage: _ + 1
    3

An example that uses ``_`` and then sets it again::

    sage: 2  # optional - foo
    2
    sage: _ + 1  # optional - foo
    3
    sage: _ + 1
    4

The same object shown twice::

    sage: L = [1]
    sage: L
    [1]
    sage: L  # optional - foo
    [1]
    sage: _
    [1]

Examples that do not set ``_`` do not give a warning::

    sage: 5
    5
    sage: print(6)  # optional - foo
    6
    sage: None  # optional - foo
    sage: a = 7  # optional - foo
    sage: 1/0  # optional - foo
    Traceback (most recent call last):
    ...
    ZeroDivisionError: ...
    sage: _ + 1
    6

Examples without tags do not give a warning::

    sage: 8
    8
    sage: _ + 1
    9

An example that sets ``_`` before using it does not depend on the
previous example, but an example that uses ``_`` first does::

    sage: 2  # optional - foo
    2
    sage: 10; _ + 1
    10
    11
    sage: 3  # optional - foo
    3
    sage: _ + 1; 30
    4
    30

Assigning to ``_`` hides the result of the previous example, so then
only the assignment counts::

    sage: _ = 10  # optional - foo
    sage: _ + 1
    11
    sage: _ = 20
    sage: 30  # optional - foo
    30
    sage: _ + 1
    21
