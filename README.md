FakeVim
=======

**This is a fork of [hluk/FakeVim](https://github.com/hluk/FakeVim)** branched from 
commit **[f693878ed57c6cd31c028dc06d79dc962ee2fbc4](https://github.com/hluk/FakeVim/commit/f693878ed57c6cd31c028dc06d79dc962ee2fbc4)** which is a standalone extraction of the 
FakeVim plugin from [Qt Creator](https://github.com/qt-creator/qt-creator).

FakeVim is a C++ library that brings Vim key-binding emulation to any
`QTextEdit` or `QPlainTextEdit` widget. Drop it into a Qt application and
your text editor instantly speaks Vim with normal/insert/visual/command-line
modes, registers, macros, marks, `:substitute`, and much more.


> Last upstream update on May 17 2026 from **[e94cf33ef65bc9d4f443bb9dc83e3a86edc35798](https://github.com/qt-creator/qt-creator/commit/e94cf33ef65bc9d4f443bb9dc83e3a86edc35798)**

---

Philosophy and Purpose
----------------------

### Where the code comes from

The FakeVim feature lives inside Qt Creator as the plugin
`src/plugins/fakevim/`. It is tightly integrated with Qt Creator's internal
APIs (`utils/`, `coreplugin/`, …) and cannot be compiled outside of the Qt
Creator tree without modification.

The original [hluk/FakeVim](https://github.com/hluk/FakeVim) fork solved this
by introducing a `FAKEVIM_STANDALONE` preprocessor guard: when that macro is
defined, all references to Qt Creator internals are replaced with lightweight
shims defined directly in the headers. This makes the five source files
(`fakevimhandler.cpp/.h`, `fakevimactions.cpp/.h`, `fakevimtr.h`) compile on
their own against a plain Qt installation.

### What this fork adds

This fork picks up where hluk/FakeVim left off (it was last updated for Qt 5)
and brings the project into the Qt 6 / C++17 era:

| Area | Change |
|---|---|
| **Qt 6** | All CMake targets, Qt macros and `QRegExp` → `QRegularExpression` |
| **C++17** | `foreach` → range-`for`; Qt 5.15 version guards removed |
| **Python bindings** | Ported from PyQt5 / SIP to **PySide6 / shiboken6**, built with CMake |
| **CI** | GitHub Actions updated to Qt 6.6 and Ubuntu 22.04 |

### How updates from upstream work

The five `fakevim/` source files are periodically re-copied verbatim from the
Qt Creator repository and then a patch (`utils/patches/add-patches-for-upstream.patch`)
is re-applied to restore the standalone shims. See the
[Updating from Qt Creator](#updating-from-qt-creator) section for the exact
workflow.

### The Python binding architecture

The binding is **not** a hand-written wrapper. It uses
[shiboken6](https://doc.qt.io/qtforpython/shiboken6/), the same binding
generator that PySide6 itself is built with to auto-generate C++ glue code
from two descriptor files:

| File | Role |
|---|---|
| `python/FakeVim_global.h` | Umbrella C++ header; tells shiboken6 which headers to parse |
| `python/FakeVim_typesystem.xml` | Describes what to expose, what to suppress, ownership rules, etc. It's the shiboken6 equivalent of the previous `.sip` file |

Because `FakeVimHandler`'s public API uses a custom `Callback<>` template
(not Qt signals), a thin `FakeVimProxy` C++ shim is also provided. You
subclass `FakeVimProxy` in Python to receive handler events.

---

Repository Layout
-----------------

```
fakevim/          Core C++ library, synced verbatim from Qt Creator
example/          Minimal QTextEdit editor demo (CMake)
tests/            Qt Test suite (CMake, -DBUILD_TESTS=ON)
python/           PySide6 / shiboken6 binding
  cmake/          Custom Find modules for pip-installed PySide6 & shiboken6
  FakeVim_global.h          Shiboken6 input header
  FakeVim_typesystem.xml    Shiboken6 type description (≈ .sip file)
  fakevimproxy.h/.cpp       C++ proxy shim (subclass from Python)
  run_shiboken6.py          Windows PATH wrapper for shiboken6 (see note)
  test.py                   Full demo / smoke test
utils/
  update_from_qtc.sh        Sync script (Linux / macOS)
  update_from_qtc.ps1       Sync script (Windows / PowerShell)
  patches/add-patches-for-upstream.patch   Standalone patch
cmake/            Shared CMake modules (library, Qt, pkg-config, C++17)
```

---

Prerequisites
-------------

### C++ library

| Requirement | Minimum version |
|---|---|
| CMake | 3.16 |
| Qt | 6.0 (Widgets module) |
| C++ compiler | C++17 (GCC 8, Clang 7, MSVC 2019) |

### Python binding (additional)

| Requirement | Notes |
|---|---|
| CMake | 3.18 |
| Python | ≥ 3.8, **64-bit**, same bitness as Qt |
| PySide6 | `pip install PySide6` |
| shiboken6-generator | `pip install shiboken6-generator` |

> Both `PySide6` and `shiboken6-generator` must be installed into the **same**
> Python interpreter that CMake will use for the build.

---

Part 1 - C++ Library
--------------------

### 1.1 Configure

**Linux / macOS**
```sh
cmake -S . -B build \
      -DCMAKE_PREFIX_PATH=/path/to/Qt/6.x.x/gcc_64 \
      -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_INSTALL_PREFIX=./install
```

**Windows (MSVC) - see note below**
```powershell
cmake -S . -B build `
      -G "Visual Studio 16 2019" -A x64 `
      -DCMAKE_PREFIX_PATH=C:/Qt/6.6.3/msvc2019_64 `
      -DCMAKE_INSTALL_PREFIX=install
```

Optional flags:

| Flag | Default | Description |
|---|---|---|
| `-DBUILD_EXAMPLE=ON` | OFF | Build the demo editor (`fakevim_example`) |
| `-DBUILD_TESTS=ON` | OFF | Build the Qt Test suite |
| `-DCREATE_STATIC_LIBRARY=ON` | OFF | Build a static `.lib`/`.a` instead of a shared library |

### 1.2 Build

```sh
# Linux / macOS
cmake --build build --parallel

# Windows
cmake --build build --config Release
```

### 1.3 Install

The install step copies the library, public headers, and CMake package files
into `CMAKE_INSTALL_PREFIX` (e.g. `./install`). The Python binding build
depends on this installed tree, so **always install before building the
bindings**.

```sh
# Linux / macOS
cmake --install build

# Windows
cmake --install build --config Release
```

Installed layout:
```
install/
  bin/          fakevim.dll  (Windows)
  lib/          libfakevim.so / fakevim.lib
  include/
    fakevim/    fakevimhandler.h  fakevimactions.h  (+ private/)
  lib/cmake/fakevim/   fakevimConfig.cmake  (for find_package)
  lib/pkgconfig/fakevim.pc
```

### 1.4 Run tests and example (optional)

```sh
cmake -S . -B build -DBUILD_TESTS=ON -DBUILD_EXAMPLE=ON ...
cmake --build build [--config Release]
ctest --test-dir build --output-on-failure [-C Release]
./build/fakevim_example [file]          # Linux/macOS
build\Release\fakevim_example.exe       # Windows
```

> **Windows note:** the test runner needs `Qt6Test.dll` on the DLL search
> path. The easiest way is to add the Qt `bin/` directory to `PATH` before
> running `ctest`, or to run it from the Qt Creator "Run" button.

---

Part 2 - Python Binding
-----------------------

The binding is a separate CMake project rooted at `python/`. It must be
configured **after** the C++ library has been installed (Step 1.3) because it
uses `find_package(fakevim)` to locate the installed headers and library.

### 2.1 Install Python dependencies

```sh
pip install PySide6 shiboken6-generator
```

### 2.2 Configure

**Linux / macOS**
```sh
cmake -S python -B python/build \
      -DCMAKE_PREFIX_PATH="/path/to/Qt/6.x.x/gcc_64;./install" \
      -DCMAKE_BUILD_TYPE=Release
```

**Windows (MSVC) - see note below**
```powershell
cmake -S python -B python/build `
      -G "Visual Studio 16 2019" -A x64 `
      -DCMAKE_PREFIX_PATH="C:/Qt/6.6.3/msvc2019_64;../install" `
      -DPython3_EXECUTABLE=C:/Python312/python.exe
```

### 2.3 Build

```sh
# Linux / macOS
cmake --build python/build --parallel

# Windows
cmake --build python/build --config Release
```

During the build, CMake first runs `shiboken6` to generate C++ wrapper source
files from `FakeVim_typesystem.xml` and `FakeVim_global.h`, then compiles
those files together with `fakevimproxy.cpp` into the final Python extension
module (`FakeVim.pyd` on Windows, `FakeVim.so` on Linux/macOS).

### 2.4 Install

```sh
cmake --install python/build --config Release
```

**Where does it install?**

The destination is chosen automatically at CMake configure time:

| Situation | Default destination |
|---|---|
| Inside a **virtual environment** | The venv's own `site-packages/` (no admin needed) |
| **Global Python** (no venv active) | Per-user site-packages, `%APPDATA%\Python\Python312\site-packages` on Windows, `~/.local/lib/python3.x/site-packages` on Linux (no admin needed) |
| **Override** | Pass `-DPYTHON_INSTALL_DIR=<path>` at configure time |

To install into the system site-packages (requires admin / sudo):
```sh
cmake -S python -B python/build ... -DPYTHON_INSTALL_DIR=C:/Python312/Lib/site-packages
cmake --install python/build --config Release
```

On Windows the install step also copies `fakevim.dll` next to `FakeVim.pyd`
so that the extension can be imported without adding anything to `PATH`.

### 2.5 Verify

```python
# On Windows: always import a PySide6 Qt submodule BEFORE FakeVim
# (see note below)
import PySide6.QtWidgets
import FakeVim
print(dir(FakeVim))   # should list FakeVimHandler, FakeVimProxy, MessageLevel, …
```

> **Windows DLL load order note:**  Python 3.8+ no longer searches `PATH` when
> loading extension DLL dependencies. `FakeVim.pyd` depends on Qt DLLs that
> live inside PySide6's package directory. Importing any concrete PySide6
> submodule first (e.g. `PySide6.QtWidgets`) loads those DLLs into the process
> and makes them visible to all subsequent imports. Importing bare `PySide6`
> alone is not enough. The included `test.py` already handles this correctly.

### 2.6 Run the demo

```sh
python python/test.py [file_to_open]

# Run a single command non-interactively (useful for CI)
FAKEVIM_CMD=":q" python python/test.py       # Linux/macOS
$env:FAKEVIM_CMD=":q"; python python/test.py # Windows PowerShell
```

---

Python API Overview
-------------------

### Subclass `FakeVimProxy`

The `FakeVimHandler` class uses a custom `Callback<>` template for its
callbacks, these are **not** Qt signals and cannot be connected from Python.
Instead, subclass `FakeVimProxy` and override whichever methods you need.
The C++ constructor of `FakeVimProxy` wires all handler callbacks
automatically.

```python
from PySide6.QtWidgets import QApplication, QPlainTextEdit
from FakeVim import FakeVimHandler, FakeVimProxy, MessageLevel

class MyProxy(FakeVimProxy):

    def commandBufferChanged(self, msg, cursorPos, anchorPos, level, eventFilter):
        """Called whenever the command / status bar text changes."""
        print(f"[vim] {msg}")

    def statusDataChanged(self, msg):
        """Called for mode indicator text (e.g. '-- INSERT --')."""
        print(f"[mode] {msg}")

    def handleExCommand(self, cmd):
        """Return True if you handled the command, False to let FakeVim handle it."""
        if cmd.matches("q", "quit"):
            QApplication.quit()
            return True
        return False

app = QApplication([])
editor = QPlainTextEdit()
handler = FakeVimHandler(editor)
proxy = MyProxy(handler)          # connects all callbacks
handler.installEventFilter()
handler.setupWidget()
editor.show()
app.exec()
```

See `python/test.py` for a complete example with block selection, search
highlighting, a status bar, file open/save, and vimrc sourcing.

### Exposed symbols

| Symbol | Kind | Description |
|---|---|---|
| `FakeVimHandler` | class | Main handler, attach to a `QWidget` |
| `FakeVimProxy` | class | Subclass to receive handler events |
| `MessageLevel` | enum | `MessageMode`, `MessageCommand`, `MessageInfo`, `MessageWarning`, `MessageError`, `MessageShowCmd` |
| `RangeMode` | enum | `RangeCharMode`, `RangeLineMode`, `RangeBlockMode`, … |
| `Range` | value class | `beginPos`, `endPos`, `rangemode` |
| `ExCommand` | value class | `cmd`, `hasBang`, `args`, `range`, `count`; `.matches(short, long)` |

---

Supported Vim Features
----------------------

Most commands work with motion, visual mode, registers, and repeat counts.

### Modes
* normal, insert, replace, visual, command-line (`:`)

### Normal and Visual Modes
* basic movement - `h`/`j`/`k`/`l`, `<C-U>`, `<C-D>`, `<C-F>`, `<C-B>`, `gg`, `G`, `0`, `^`, `$`, etc.
* word movement - `w`, `e`, `b`, etc.
* "inner/a" text objects - `ciw`, `3daw`, `ya{`, etc.
* `f`, `t` movement
* `[`, `]`, `{`, `}` movement (paragraph)
* delete / change / yank / paste with register
* undo / redo
* `<C-A>`, `<C-X>` - increment / decrement numbers (decimal, octal, hex)
* `.` - repeat last change
* `/search`, `?search`, `*`, `#`, `n`, `N` - regex search (`\<`/`\>` mapped to `\b`)
* `@`, `q` - macro record and replay
* marks and `gv` (last visual selection)
* indentation - `=`, `<<`, `>>` with motion, count, visual
* case - `~`, `gU`, `gu`
* `i`, `a`, `o`, `I`, `A`, `O` - enter insert mode
* scroll - `zt`, `zb`, `zz`, etc.
* wrapped-line movement - `gj`, `gk`, `g0`, `g^`, `g$`

### Command-Line Mode
* `:map`, `:unmap`, `:inoremap`, etc.
* `:source` - basic vimrc sourcing
* `:substitute` - range substitution
* `:'<,'>!cmd` - filter selection through external command
* `:.!cmd` - insert command output
* `:read`, `:yank`, `:delete`, `:change`, `:move`, `:join`
* `:20` - jump to line
* `:history`, `:registers` / `:display`, `:nohlsearch`
* `:undo`, `:redo`, `:normal`
* `:<`, `:>`

### Insert Mode
* `<C-O>` - single normal-mode command
* `<C-V>` - insert raw character
* `<Insert>` - toggle replace mode

### `:set` Options
`autoindent`, `backspace`, `clipboard`, `expandtab`, `hlsearch`,
`ignorecase`, `incsearch`, `iskeyword`, `scrolloff`, `shiftwidth`,
`showcmd`, `smartcase`, `smartindent`, `smarttab`, `startofline`,
`tabstop`, `tildeop`, `wrapscan`

---

Updating from Qt Creator
------------------------

The five files in `fakevim/` are kept in sync with the Qt Creator source tree.
The update scripts copy them verbatim and then re-apply the standalone patch.

### 1. Get / update the Qt Creator repository

```sh
# First time
git clone "https://codereview.qt-project.org/qt-creator/qt-creator" /path/to/qt-creator

# Subsequent times, the script can fetch for you (bash) or you can do it manually
cd /path/to/qt-creator && git fetch origin master
```

### 2. Run the sync script

**Linux / macOS**
```sh
utils/update_from_qtc.sh /path/to/qt-creator
```

**Windows (PowerShell)**
```powershell
utils/update_from_qtc.ps1 -QtCreatorPath C:\path\to\qt-creator
# Add -Update to also run git fetch inside qt-creator
utils/update_from_qtc.ps1 -QtCreatorPath C:\path\to\qt-creator -Update
```

The script:
1. Copies the five source files from `src/plugins/fakevim/` verbatim and commits them (`ORIG_HEAD` now points here).
2. Applies `utils/patches/add-patches-for-upstream.patch` and amends the commit (`HEAD` now points here).

### 3. Fix any patch conflicts

If the upstream changed something that conflicts with the patch, the `git apply`
will fail. Fix the `fakevim/` files manually until the project builds again.

### 4. Regenerate the patch

After fixing conflicts (or whenever you make new standalone changes):

```sh
# Diff from the raw-upstream commit to your current working state
git diff ORIG_HEAD -- \
    fakevim/fakevimactions.h \
    fakevim/fakevimactions.cpp \
    fakevim/fakevimhandler.h \
    fakevim/fakevimhandler.cpp \
    fakevim/fakevimtr.h \
    > utils/patches/add-patches-for-upstream.patch

# Stage everything and fold into the commit
git add fakevim/ utils/patches/add-patches-for-upstream.patch
git commit --amend --no-edit
```

> `ORIG_HEAD` is set automatically by `git commit --amend` and points to the
> pre-amend state. It is valid until the **next** amend or rebase regenerate
> the patch before doing anything else.

---

Windows / MSVC Build Notes
--------------------------

This section collects all Windows-specific quirks in one place.

### CMake not on PATH

If CMake is not on your `PATH`, add it for the current session:
```powershell
$env:PATH += ";C:\Program Files\CMake\bin"
```

### Generator and architecture

Always specify the generator and architecture explicitly on Windows to avoid
CMake picking the wrong one:
```
-G "Visual Studio 16 2019" -A x64
```
Use `"Visual Studio 17 2022"` if you have VS 2022 installed.


### MSYS2 / MinGW and shiboken6

`shiboken6` uses `libclang` internally to parse C++ headers. When the build
is invoked from an MSYS2 or MinGW shell, the MinGW `clang` binary ends up on
`PATH` and its resource directory contains GCC-specific types that are
incompatible with MSVC mode, causing fatal parse errors.

The `python/run_shiboken6.py` wrapper solves this automatically: it strips
MSYS2/MinGW entries from `PATH` before invoking `shiboken6.exe` so that
`libclang` resolves its resource directory relative to the shiboken6 binary
instead. CMake invokes the wrapper transparently on Windows, no manual
action required.

### DLL search path at import time

See the note in [Section 2.5](#25-verify) about importing `PySide6.QtWidgets`
before `FakeVim`.

---

CI
--

GitHub Actions runs the full matrix on every push to `master`:

| Job | OS | Qt | Python binding |
|---|---|---|---|
| Windows | `windows-latest` | 6.6.3 / MSVC 2019 | no |
| macOS | `macos-latest` | 6.6.3 / Clang | no |
| Linux | `ubuntu-22.04` | system Qt 6 (apt) | yes (build + test) |

The Python binding is currently only CI-tested on Linux. Windows and macOS
builds of the binding are verified manually.

---

License
-------

The `fakevim/` source files are copyright The Qt Company Ltd. and licensed
under the **GPL-3.0-only WITH Qt-GPL-exception-1.0** (see `LICENSE.LGPL` and
`LGPL_EXCEPTION.TXT`).

The surrounding build infrastructure, Python binding, and example code are
provided under the same license terms.
