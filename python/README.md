Python Bindings for FakeVim (PySide6)
======================================

These bindings expose the FakeVim C++ library to Python via
[PySide6](https://doc.qt.io/qtforpython/) and its binding generator
[shiboken6](https://doc.qt.io/qtforpython/shiboken6/).

Prerequisites
-------------

| Requirement | Version | Notes |
|---|---|---|
| **CMake** | ≥ 3.18 | |
| **MSVC** | 2019 (v14.2x) | Windows only; use the same toolchain that Qt was built with |
| **Qt6** | ≥ 6.0 | Must match the Qt version used to build the FakeVim C++ library |
| **Python** | ≥ 3.8, 64-bit | Must match the bitness of Qt and PySide6 |
| **PySide6** | matches Qt version | `pip install PySide6` |
| **shiboken6-generator** | matches PySide6 | `pip install shiboken6-generator` |

> **Windows note**: install PySide6 into the **same** Python that you point
> CMake at (`-DPython3_EXECUTABLE=...`).  A user-install (`pip install --user`)
> is fine.

Build
-----

### Step 1 – build and install the FakeVim C++ library

From the repository root (adjust the Qt path and generator to match your setup):

**Windows (MSVC)**
```
cmake -S . -B build ^
      -G "Visual Studio 16 2019" -A x64 ^
      -DCMAKE_PREFIX_PATH=C:/Qt/6.6.3/msvc2019_64 ^
      -DCMAKE_INSTALL_PREFIX=./install

cmake --build build --config Release
cmake --install build --config Release
```

**Linux / macOS**
```
cmake -S . -B build \
      -DCMAKE_PREFIX_PATH=/path/to/Qt/6.6.3/gcc_64 \
      -DCMAKE_INSTALL_PREFIX=./install \
      -DCMAKE_BUILD_TYPE=Release

cmake --build build --parallel
cmake --install build
```

### Step 2 – build the Python bindings

```
cmake -S python/ -B python/build ^
      -G "Visual Studio 16 2019" -A x64 ^
      -DCMAKE_PREFIX_PATH="C:/Qt/6.6.3/msvc2019_64;./install" ^
      -DPython3_EXECUTABLE=C:/Python312/python.exe

cmake --build python/build --config Release
```

> **Tip (Linux/macOS)**: use the `build.sh` convenience script instead:
> ```
> FAKEVIM_INSTALL_DIR=./install ./python/build.sh
> ```

Install
-------

```
cmake --install python/build --config Release
```

This copies `FakeVim.pyd` (Windows) or `FakeVim.so` (Linux/macOS) plus
`fakevim.dll` (Windows) into your Python **user** site-packages directory
(`python -m site --user-site`), making `import FakeVim` available without
modifying `sys.path`.

Windows DLL note
----------------

On Windows, Python 3.8+ no longer searches `PATH` when loading extension DLL
dependencies.  `FakeVim.pyd` depends on `pyside6.abi3.dll` and `Qt6*.dll`
which live inside the `PySide6/` sub-directory of site-packages — not in the
top-level directory where `FakeVim.pyd` is installed.

**The required workaround** is to import at least one concrete PySide6 Qt
module **before** importing FakeVim.  This causes Python to load those DLLs
into the process, making them available for all subsequent extension loads:

```python
# Correct – Qt DLLs are now in the process memory before FakeVim.pyd loads
import PySide6.QtWidgets   # or QtCore, QtGui – any Qt submodule works
import FakeVim

# Wrong on Windows – import PySide6 alone does NOT load any Qt DLLs
import PySide6
import FakeVim  # ImportError: DLL load failed
```

The included `test.py` example already follows this pattern (it imports from
`PySide6.QtWidgets` before `from FakeVim import ...`).

Usage
-----

Subclass `FakeVimProxy` to receive events from the handler:

```python
from PySide6.QtWidgets import QApplication, QPlainTextEdit
from FakeVim import FakeVimHandler, FakeVimProxy, MessageLevel

class MyProxy(FakeVimProxy):
    def commandBufferChanged(self, msg, cursorPos, anchorPos, level, eventFilter):
        print("Command buffer:", msg)

    def handleExCommand(self, cmd):
        if cmd.matches("q", "quit"):
            QApplication.quit()
            return True
        return False

app = QApplication([])
editor = QPlainTextEdit()
handler = FakeVimHandler(editor)
proxy = MyProxy(handler)
handler.installEventFilter()
handler.setupWidget()
editor.show()
app.exec()
```

See `test.py` for a complete working example.

Exposed API
-----------

| Symbol | Type | Description |
|---|---|---|
| `FakeVimHandler` | class | Main vim-emulation handler |
| `FakeVimProxy` | class | Subclass to receive handler events |
| `MessageLevel` | enum | `MessageMode`, `MessageCommand`, `MessageInfo`, `MessageWarning`, `MessageError`, `MessageShowCmd` |
| `RangeMode` | enum | `RangeCharMode`, `RangeLineMode`, `RangeBlockMode`, … |
| `Range` | value class | `beginPos`, `endPos`, `rangemode` |
| `ExCommand` | value class | `cmd`, `hasBang`, `args`, `range`, `count`; `.matches(min, full)` |

Notes
-----

* Signal members of `FakeVimHandler` (e.g. `commandBufferChanged`) are **not**
  directly accessible from Python — they use a custom `Signal<>` template that
  shiboken6 cannot wrap.  Use a `FakeVimProxy` subclass instead; it connects
  all handler signals in its C++ constructor.

* Build FakeVim and the Python bindings with the **same** version of Qt,
  Python, and MSVC toolchain.

* The CMake module path (`python/cmake/`) contains custom `FindShiboken6.cmake`
  and `FindPySide6.cmake` modules that locate the pip-installed packages by
  querying the Python interpreter.  No manual `-DShiboken6_DIR` or
  `-DPySide6_DIR` is required.

* A NumPy ≥ 2.x compatibility warning may appear when importing on systems that
  also have NumPy installed.  This is a harmless diagnostic from NumPy's
  compatibility checker and does not affect the functionality of FakeVim.
