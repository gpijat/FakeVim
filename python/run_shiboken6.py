#!/usr/bin/env python3
"""
run_shiboken6.py - Environment wrapper for the shiboken6 code generator.

Usage (from CMake):
    python run_shiboken6.py <shiboken6_exe> [shiboken6 args...]

Why this wrapper exists (Windows / MSVC builds)
-----------------------------------------------
shiboken6 uses libclang internally to parse C++ headers. libclang locates
its "resource directory" (compiler builtins such as emmintrin.h, stddef.h,
…) by searching for a `clang` executable in the PATH.

When the build is invoked from a MSYS2/MinGW64 shell, MSYS2's clang 18 is
on the PATH and its resource directory is
    C:\\msys64\\mingw64\\lib\\clang\\18\\include
That directory contains GCC-specific types (_Float16, __bf16, …) that are
not valid in MSVC-compatibility mode (-fms-compatibility-version=...) and
cause fatal errors in libclang's parsing pass.

This wrapper:
  1. Adds the directory that contains shiboken6.exe to the *front* of PATH
     so that libclang first sees the shiboken6-bundled clang binary (if any)
     rather than the system one.
  2. Strips any MSYS2 / MinGW path entries from PATH so that the wrong
     clang resource directory is never picked up.
  3. Forwards all remaining arguments to shiboken6.exe unchanged.
"""

import os
import subprocess
import sys
from pathlib import Path


def _clean_path(path_str: str) -> str:
    """Remove MSYS2/MinGW entries from a Windows PATH string."""
    msys_prefixes = (
        "C:\\msys64",
        "C:\\msys32",
        "C:\\mingw64",
        "C:\\mingw32",
    )
    sep = ";"
    entries = path_str.split(sep)
    filtered = []
    for entry in entries:
        norm = entry.replace("/", "\\").rstrip("\\")
        skip = any(norm.lower().startswith(p.lower()) for p in msys_prefixes)
        if not skip:
            filtered.append(entry)
    return sep.join(filtered)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: run_shiboken6.py <shiboken6_exe> [args...]", file=sys.stderr)
        sys.exit(1)

    shiboken6_exe = sys.argv[1]
    shiboken6_dir = str(Path(shiboken6_exe).parent.resolve())

    env = os.environ.copy()

    # Put the generator directory first so libclang resolves its resource
    # directory relative to the shiboken6 binary rather than a system clang.
    original_path = env.get("PATH", "")
    clean = _clean_path(original_path)
    env["PATH"] = shiboken6_dir + ";" + clean

    # Explicitly clear any stale CLANG_RESOURCE_DIR that might exist.
    env.pop("CLANG_RESOURCE_DIR", None)

    cmd = [shiboken6_exe] + sys.argv[2:]
    sys.exit(subprocess.call(cmd, env=env))


if __name__ == "__main__":
    main()
