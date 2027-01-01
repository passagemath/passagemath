# Add data to the wheel

import os
import shlex
import sys

from pathlib import Path

from auditwheel.wheeltools import InWheel

from sage.config import SAGE_LOCAL

if "TMPDIR" in os.environ:
    os.environ["TMPDIR"] = str(Path(os.environ["TMPDIR"]).resolve())

wheel = Path(sys.argv[1])

# SAGE_LOCAL/bin/M2 --> sage_wheels/bin/M2 etc.
with InWheel(wheel, wheel):
    command = f'set -o pipefail; (cd {shlex.quote(SAGE_LOCAL)} && tar cf - --dereference bin/M2* {{share,lib,libexec}}/Macaulay2 bin/{{cohomcalg,csdp,normaliz}} ) | (mkdir -p sage_wheels && cd sage_wheels && tar xvf -)'
    print(f'Running {command}')
    sys.stdout.flush()
    if os.system(f"bash -c {shlex.quote(command)}") != 0:
        sys.exit(1)

    # The M2 wrapper script prepends
    # sage_wheels/bin/../lib/Macaulay2/lib to (DY)LD_LIBRARY_PATH,
    # but that directory does not exist in the repaired wheel:
    # auditwheel (Linux) and delocate (macOS), which run after this
    # script, move the shared libraries to the sibling directories
    # passagemath_macaulay2.libs and passagemath_macaulay2.dylibs
    # at the top level of site-packages.  Patch the wrapper so that
    # M2-binary and the programs it calls (normaliz etc.) can find
    # the libraries there.  See
    # https://github.com/passagemath/passagemath/issues/3002
    wrapper = Path("sage_wheels/bin/M2")
    text = wrapper.read_text()
    if "passagemath_macaulay2.libs" not in text:
        lines = text.splitlines(keepends=True)
        patch = (
            'export LD_LIBRARY_PATH=`dirname "$0"`/../../passagemath_macaulay2.libs:$LD_LIBRARY_PATH\n'
            'export DYLD_LIBRARY_PATH=`dirname "$0"`/../../passagemath_macaulay2.dylibs:$DYLD_LIBRARY_PATH\n'
        )
        # Insert after the shebang line, before the original
        # LD_LIBRARY_PATH assignment and exec of M2-binary.
        insert_at = 1 if lines and lines[0].startswith("#!") else 0
        lines.insert(insert_at, patch)
        wrapper.write_text("".join(lines))
        print(f"Patched {wrapper}:\n{wrapper.read_text()}")
