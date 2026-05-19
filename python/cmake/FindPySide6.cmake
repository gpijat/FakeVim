# FindPySide6.cmake
# ------------------
# Locates PySide6 by querying the active Python interpreter.
# This module is needed because pip-installed PySide6 packages do not ship
# CMake config files (or they are empty on Windows user installs).
#
# Imported targets created
# ~~~~~~~~~~~~~~~~~~~~~~~~
#   PySide6::pyside6    IMPORTED SHARED LIB  – the PySide6 runtime
#
# Result variables
# ~~~~~~~~~~~~~~~~
#   PySide6_FOUND
#   PySide6_VERSION
#   PySide6_<Component>_FOUND  (set TRUE for each requested component so
#                               the parent find_package() call succeeds)

cmake_minimum_required(VERSION 3.18)

# We need the Python interpreter to locate the package.
if(NOT Python3_EXECUTABLE)
    find_package(Python3 QUIET COMPONENTS Interpreter)
endif()

if(NOT Python3_EXECUTABLE)
    set(PySide6_FOUND FALSE)
    if(PySide6_FIND_REQUIRED)
        message(FATAL_ERROR "FindPySide6: Python3 interpreter is required.")
    endif()
    return()
endif()

# ── Locate PySide6 package directory ─────────────────────────────────────────
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c
        "import PySide6 as _m; print(_m.__path__[0])"
    OUTPUT_VARIABLE _ps6_dir
    OUTPUT_STRIP_TRAILING_WHITESPACE
    RESULT_VARIABLE _ps6_result
    ERROR_QUIET
)

if(NOT _ps6_result EQUAL 0 OR NOT _ps6_dir)
    set(PySide6_FOUND FALSE)
    if(PySide6_FIND_REQUIRED)
        message(FATAL_ERROR
            "FindPySide6: Could not find the 'PySide6' Python package.\n"
            "Install it with:  pip install PySide6")
    endif()
    return()
endif()

# Version string
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c
        "import PySide6; print(PySide6.__version__)"
    OUTPUT_VARIABLE PySide6_VERSION
    OUTPUT_STRIP_TRAILING_WHITESPACE
    ERROR_QUIET
)

# ── Platform-specific library names ──────────────────────────────────────────
if(WIN32)
    set(_ps6_implib "${_ps6_dir}/pyside6.abi3.lib")
    set(_ps6_dll    "${_ps6_dir}/pyside6.abi3.dll")
else()
    file(GLOB _ps6_so "${_ps6_dir}/libpyside6*.so*" "${_ps6_dir}/libpyside6*.dylib")
    list(GET _ps6_so 0 _ps6_dll)
    set(_ps6_implib "${_ps6_dll}")
endif()

# Include directories: the PySide6 root include dir and its Qt sub-dirs
# (PySide6 ships its own copies of Qt headers at include/QtCore, etc.)
set(_ps6_inc_dirs "${_ps6_dir}/include")
foreach(_component Core Gui Widgets)
    set(_sub "${_ps6_dir}/include/Qt${_component}")
    if(IS_DIRECTORY "${_sub}")
        list(APPEND _ps6_inc_dirs "${_sub}")
    endif()
endforeach()

# ── Create imported target ────────────────────────────────────────────────────
if(NOT TARGET PySide6::pyside6)
    add_library(PySide6::pyside6 SHARED IMPORTED GLOBAL)
    set_target_properties(PySide6::pyside6 PROPERTIES
        IMPORTED_LOCATION             "${_ps6_dll}"
        IMPORTED_IMPLIB               "${_ps6_implib}"
        INTERFACE_INCLUDE_DIRECTORIES "${_ps6_inc_dirs}"
    )
endif()

# Mark all requested components as found so find_package() does not fail
# on the COMPONENTS check.  The pip-installed PySide6 is a monolithic library;
# there are no per-component import libs.
foreach(_comp IN LISTS PySide6_FIND_COMPONENTS)
    set(PySide6_${_comp}_FOUND TRUE)
endforeach()

set(PySide6_FOUND TRUE)

message(STATUS "Found PySide6 ${PySide6_VERSION}")
message(STATUS "  Library  : ${_ps6_dll}")
message(STATUS "  Includes : ${_ps6_inc_dirs}")
