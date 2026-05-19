cmake_minimum_required(VERSION 3.18)
project(FakeVimPython)

# ── Custom Find modules (needed for pip-installed PySide6/shiboken6) ──────────
# pip-installed packages do not ship CMake config files, so we provide our own
# Find modules that locate everything by querying the Python interpreter.
list(PREPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/cmake")

# ── Python ────────────────────────────────────────────────────────────────────
find_package(Python3 REQUIRED COMPONENTS Interpreter Development)

# ── Shiboken6 & PySide6 ───────────────────────────────────────────────────────
find_package(Shiboken6 6.0 REQUIRED)
find_package(PySide6   6.0 REQUIRED COMPONENTS Core Gui Widgets)

# ── Qt6 ───────────────────────────────────────────────────────────────────────
find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets)

# ── FakeVim library ───────────────────────────────────────────────────────────
find_package(fakevim REQUIRED)

# ── Locate the shiboken6 generator executable ────────────────────────────────
get_property(SHIBOKEN6_GENERATOR TARGET Shiboken6::shiboken6 PROPERTY LOCATION)

# ── Locate PySide6 typesystem XML files ──────────────────────────────────────
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c
        "import os, PySide6; print(os.path.join(PySide6.__path__[0], 'typesystems'))"
    OUTPUT_VARIABLE PYSIDE6_TYPESYSTEMS
    OUTPUT_STRIP_TRAILING_WHITESPACE
    RESULT_VARIABLE _pyside6_ts_result
    ERROR_QUIET
)
if(NOT _pyside6_ts_result EQUAL 0)
    message(FATAL_ERROR "Could not locate PySide6 typesystems directory. "
        "Make sure PySide6 is installed: pip install PySide6")
endif()
message(STATUS "PySide6 typesystems: ${PYSIDE6_TYPESYSTEMS}")

# ── Collect include paths needed by shiboken6 ────────────────────────────────
get_target_property(Qt6Core_INC    Qt6::Core    INTERFACE_INCLUDE_DIRECTORIES)
get_target_property(Qt6Gui_INC     Qt6::Gui     INTERFACE_INCLUDE_DIRECTORIES)
get_target_property(Qt6Widgets_INC Qt6::Widgets INTERFACE_INCLUDE_DIRECTORIES)
get_target_property(Shiboken6_INC  Shiboken6::libshiboken INTERFACE_INCLUDE_DIRECTORIES)
get_target_property(PySide6_INC    PySide6::pyside6       INTERFACE_INCLUDE_DIRECTORIES)

# The installed fakevim headers (install/include/fakevim) are needed in the
# shiboken6 include path in addition to the source root so that
# shiboken6/clang can resolve:
#   fakevimhandler.h: #include "private/fakevim_export.h"
# Clang falls back to -I search paths for relative includes that fail the
# file-relative lookup, so install/include/fakevim provides the generated
# private/fakevim_export.h header.
get_target_property(FakeVim_INC fakevim INTERFACE_INCLUDE_DIRECTORIES)

set(BINDING_SOURCE_DIR  "${CMAKE_CURRENT_SOURCE_DIR}")
set(FAKEVIM_ROOT        "${CMAKE_CURRENT_SOURCE_DIR}/..")
set(BINDING_OUTPUT_DIR  "${CMAKE_CURRENT_BINARY_DIR}/FakeVim")
file(MAKE_DIRECTORY "${BINDING_OUTPUT_DIR}")

# Build a semicolon-separated (Windows) or colon-separated (Unix) include path
if(WIN32)
    set(_SEP ";")
else()
    set(_SEP ":")
endif()

string(JOIN "${_SEP}" SHIBOKEN_INCLUDE_PATHS
    "${BINDING_SOURCE_DIR}"
    "${FAKEVIM_ROOT}"
    "${FakeVim_INC}"
    "${Python3_INCLUDE_DIRS}"
    ${Qt6Core_INC}
    ${Qt6Gui_INC}
    ${Qt6Widgets_INC}
)

# ── List of source files that shiboken6 will generate ────────────────────────
# shiboken6 uses the *full* C++ namespace chain in the wrapper filename:
#   FakeVim::Internal::FakeVimHandler → fakevim_internal_fakevimhandler_wrapper.cpp
#   FakeVim::Internal::Range          → fakevim_internal_range_wrapper.cpp
#   FakeVim::Internal::ExCommand      → fakevim_internal_excommand_wrapper.cpp
#   FakeVimProxy (global ns)          → fakevimproxy_wrapper.cpp
#   module init                       → fakevim_module_wrapper.cpp
set(GENERATED_SOURCES
    "${BINDING_OUTPUT_DIR}/fakevim_module_wrapper.cpp"
    "${BINDING_OUTPUT_DIR}/fakevim_internal_fakevimhandler_wrapper.cpp"
    "${BINDING_OUTPUT_DIR}/fakevimproxy_wrapper.cpp"
    "${BINDING_OUTPUT_DIR}/fakevim_internal_range_wrapper.cpp"
    "${BINDING_OUTPUT_DIR}/fakevim_internal_excommand_wrapper.cpp"
)

# ── Run shiboken6 to generate the binding source files ──────────────────────
# On Windows, run shiboken6 via the run_shiboken6.py wrapper.  The wrapper
# strips MSYS2/MinGW entries from PATH before calling the generator so that
# libclang uses its own resource directory instead of the MinGW clang
# headers (which contain GCC-only types incompatible with MSVC mode).
if(WIN32)
    set(_SHIBOKEN_COMMAND
        "${Python3_EXECUTABLE}"
        "${BINDING_SOURCE_DIR}/run_shiboken6.py"
        "${SHIBOKEN6_GENERATOR}"
    )
else()
    set(_SHIBOKEN_COMMAND "${SHIBOKEN6_GENERATOR}")
endif()

add_custom_command(
    OUTPUT  ${GENERATED_SOURCES}
    COMMAND ${_SHIBOKEN_COMMAND}
                "--generator-set=shiboken"
                "--enable-pyside-extensions"
                "--avoid-protected-hack"
                "--include-paths=${SHIBOKEN_INCLUDE_PATHS}"
                "--typesystem-paths=${PYSIDE6_TYPESYSTEMS}"
                "--output-directory=${CMAKE_CURRENT_BINARY_DIR}"
                "${BINDING_SOURCE_DIR}/FakeVim_global.h"
                "${BINDING_SOURCE_DIR}/FakeVim_typesystem.xml"
    DEPENDS
        "${BINDING_SOURCE_DIR}/FakeVim_global.h"
        "${BINDING_SOURCE_DIR}/FakeVim_typesystem.xml"
        "${BINDING_SOURCE_DIR}/fakevimproxy.h"
        "${BINDING_SOURCE_DIR}/run_shiboken6.py"
        "${FAKEVIM_ROOT}/fakevim/fakevimhandler.h"
    WORKING_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}"
    COMMENT "Generating FakeVim Python bindings with shiboken6..."
)

add_custom_target(generate_bindings DEPENDS ${GENERATED_SOURCES})

# ── Build the Python extension module ────────────────────────────────────────
add_library(FakeVimPython MODULE
    ${GENERATED_SOURCES}
    "${BINDING_SOURCE_DIR}/fakevimproxy.cpp"
)
add_dependencies(FakeVimPython generate_bindings)
set_target_properties(FakeVimPython PROPERTIES AUTOMOC ON)

# Name the output "FakeVim" so Python can import it as "import FakeVim"
set_target_properties(FakeVimPython PROPERTIES
    OUTPUT_NAME  "FakeVim"
    PREFIX       ""
)
if(WIN32)
    set_target_properties(FakeVimPython PROPERTIES SUFFIX ".pyd")
else()
    set_target_properties(FakeVimPython PROPERTIES SUFFIX ".so")
endif()

target_include_directories(FakeVimPython PRIVATE
    "${BINDING_SOURCE_DIR}"
    "${FAKEVIM_ROOT}"
    "${FAKEVIM_ROOT}/fakevim"
    "${BINDING_OUTPUT_DIR}"
    "${Python3_INCLUDE_DIRS}"
    ${Shiboken6_INC}
    ${PySide6_INC}
    ${Qt6Core_INC}
    ${Qt6Gui_INC}
    ${Qt6Widgets_INC}
)

target_link_libraries(FakeVimPython PRIVATE
    fakevim
    Shiboken6::libshiboken
    PySide6::pyside6
    Qt6::Core
    Qt6::Gui
    Qt6::Widgets
    ${Python3_LIBRARIES}
)

# ── Install ───────────────────────────────────────────────────────────────────
# Allow the caller to pin an explicit directory (e.g. a specific venv).
# When left empty the destination is chosen automatically:
#   • inside a venv  → venv's own site-packages  (sysconfig, no admin needed)
#   • global Python  → per-user site-packages    (site, no admin needed)
# To install to the system site-packages (needs admin) pass the path explicitly:
#   cmake --install ... -DPYTHON_INSTALL_DIR=<path>
set(PYTHON_INSTALL_DIR "" CACHE PATH
    "Directory for the FakeVim Python module (default: auto-detected site-packages)")

if(PYTHON_INSTALL_DIR STREQUAL "")
    execute_process(
        COMMAND "${Python3_EXECUTABLE}" -c
            "import sys, sysconfig, site; in_venv = sys.prefix != sys.base_prefix; print(sysconfig.get_path('platlib') if in_venv else site.getusersitepackages())"
        OUTPUT_VARIABLE _fv_site_packages
        OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE _fv_sitelib_result
    )
    if(NOT _fv_sitelib_result EQUAL 0 OR NOT _fv_site_packages)
        message(FATAL_ERROR
            "Could not determine the Python site-packages directory.\n"
            "Set -DPYTHON_INSTALL_DIR=<path> to specify it manually.")
    endif()
    set(_fv_install_dir "${_fv_site_packages}")
else()
    set(_fv_install_dir "${PYTHON_INSTALL_DIR}")
endif()

message(STATUS "FakeVim Python module will be installed to: ${_fv_install_dir}")

install(TARGETS FakeVimPython
    LIBRARY DESTINATION "${_fv_install_dir}"
    RUNTIME DESTINATION "${_fv_install_dir}"
)

# On Windows: also install fakevim.dll next to FakeVim.pyd so that the
# extension can find it without having to add the install/bin directory
# to the DLL search path.
if(WIN32)
    get_target_property(_fv_dll fakevim IMPORTED_LOCATION_RELEASE)
    if(NOT _fv_dll)
        get_target_property(_fv_dll fakevim IMPORTED_LOCATION)
    endif()
    if(_fv_dll AND EXISTS "${_fv_dll}")
        install(FILES "${_fv_dll}" DESTINATION "${_fv_install_dir}")
    endif()
endif()
