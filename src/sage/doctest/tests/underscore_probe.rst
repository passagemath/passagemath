With ``--probe``, the doctester treats ``_`` like any other variable.

A probed example that uses a value set only in an example with other tags
does not get the notice that its tag may no longer be needed::

    sage: a = 2  # optional - foo
    sage: a + 1  # optional - bar
    3
    sage: 2  # optional - foo
    2
    sage: _ + 1  # optional - bar
    3

A probed example that uses a value set without tags gets the notice::

    sage: b = 5
    sage: b + 1  # optional - bar
    6
    sage: 5
    5
    sage: _ + 1  # optional - bar
    6

Using a value set in a probed example gives a warning::

    sage: c = 7  # optional - bar
    sage: c + 1
    8
    sage: 7  # optional - bar
    7
    sage: _ + 1
    8
