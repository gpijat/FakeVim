# FindShiboken6.cmake
# --------------------
# Locates Shiboken6 (generator + runtime library) by querying the active
# Python interpreter.  This module is needed because pip-installed
# shiboken6 / shiboken6-generator packages do not ship CMake config files.
#
# Imported targets created
# ~~~~~~~~~~~~~~~~~~~~~~~~
#   Shiboken6::shiboken6      IMPORTED EXECUTABLE  – the code generator
#   Shiboken6::libshiboken    IMPORTED SHARED LIB  – the runtime library
#
# Result variables
# ~~~~~~~~~~~~~~~~
#   Shiboken6_FOUND
#   Shiboken6_VERSION

cmake_minimum_required(VERSION 3.18)

# We need the Python interpreter to locate the packages.
if(NOT Python3_EXECUTABLE)
    find_package(Python3 QUIET COMPONENTS Interpreter)
endif()

if(NOT Python3_EXECUTABLE)
    set(Shiboken6_FOUND FALSE)
    if(Shiboken6_FIND_REQUIRED)
        message(FATAL_ERROR "FindShiboken6: Python3 interpreter is required.")
    endif()
    return()
endif()

# ── Locate shiboken6_generator (the code-generator package) ──────────────────
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c
        "import shiboken6_generator as _m, os; print(os.path.dirname(_m.__file__))"
    OUTPUT_VARIABLE _sb6gen_dir
    OUTPUT_STRIP_TRAILING_WHITESPACE
    RESULT_VARIABLE _sb6gen_result
    ERROR_QUIET
)

if(NOT _sb6gen_result EQUAL 0 OR NOT _sb6gen_dir)
    set(Shiboken6_FOUND FALSE)
    if(Shiboken6_FIND_REQUIRED)
        message(FATAL_ERROR
            "FindShiboken6: Could not find the 'shiboken6_generator' Python package.\n"
            "Install it with:  pip install shiboken6-generator")
    endif()
    return()
endif()

# Generator executable: prefer the one inside the package dir, fall back to Scripts/
set(_sb6_exe "${_sb6gen_dir}/shiboken6.exe")
if(NOT EXISTS "${_sb6_exe}")
    # Scripts directory sits next to the Python executable
    get_filename_component(_py_dir "${Python3_EXECUTABLE}" DIRECTORY)
    set(_sb6_exe "${_py_dir}/Scripts/shiboken6.exe")
endif()
if(NOT EXISTS "${_sb6_exe}")
    # Unix-style no-extension binary
    set(_sb6_exe "${_sb6gen_dir}/shiboken6")
endif()

if(NOT EXISTS "${_sb6_exe}")
    set(Shiboken6_FOUND FALSE)
    if(Shiboken6_FIND_REQUIRED)
        message(FATAL_ERROR
            "FindShiboken6: shiboken6 generator executable not found in '${_sb6gen_dir}'.")
    endif()
    return()
endif()

# shiboken6_generator include dir (headers needed to compile generated code)
set(_sb6_inc_dir "${_sb6gen_dir}/include")

# ── Locate shiboken6 runtime (the Python extension / shared library) ──────────
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c
        "import shiboken6 as _m, os; print(os.path.dirname(_m.__file__))"
    OUTPUT_VARIABLE _sb6_dir
    OUTPUT_STRIP_TRAILING_WHITESPACE
    RESULT_VARIABLE _sb6_result
    ERROR_QUIET
)

if(NOT _sb6_result EQUAL 0 OR NOT _sb6_dir)
    set(Shiboken6_FOUND FALSE)
    if(Shiboken6_FIND_REQUIRED)
        message(FATAL_ERROR
            "FindShiboken6: Could not find the 'shiboken6' Python runtime package.\n"
            "Install it with:  pip install shiboken6")
    endif()
    return()
endif()

# Version string
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -c
        "import shiboken6; print(shiboken6.__version__)"
    OUTPUT_VARIABLE Shiboken6_VERSION
    OUTPUT_STRIP_TRAILING_WHITESPACE
    ERROR_QUIET
)

# Platform-specific library names
if(WIN32)
    set(_sb6_implib  "${_sb6_dir}/shiboken6.abi3.lib")
    set(_sb6_dll     "${_sb6_dir}/shiboken6.abi3.dll")
else()
    # On Linux/macOS the .so is both the shared library and the import library
    file(GLOB _sb6_so "${_sb6_dir}/shiboken6*.so*" "${_sb6_dir}/shiboken6*.dylib")
    list(GET _sb6_so 0 _sb6_dll)
    set(_sb6_implib "${_sb6_dll}")
endif()

# ── Create imported targets ───────────────────────────────────────────────────
if(NOT TARGET Shiboken6::shiboken6)
    add_executable(Shiboken6::shiboken6 IMPORTED GLOBAL)
    set_target_properties(Shiboken6::shiboken6 PROPERTIES
        IMPORTED_LOCATION "${_sb6_exe}"
    )
endif()

if(NOT TARGET Shiboken6::libshiboken)
    add_library(Shiboken6::libshiboken SHARED IMPORTED GLOBAL)
    set_target_properties(Shiboken6::libshiboken PROPERTIES
        IMPORTED_LOCATION                 "${_sb6_dll}"
        IMPORTED_IMPLIB                   "${_sb6_implib}"
        INTERFACE_INCLUDE_DIRECTORIES     "${_sb6_inc_dir}"
    )
endif()

set(Shiboken6_FOUND TRUE)
set(Shiboken6Tools_FOUND TRUE)  # some callers also check for this

message(STATUS "Found Shiboken6 ${Shiboken6_VERSION}")
message(STATUS "  Generator : ${_sb6_exe}")
message(STATUS "  Library   : ${_sb6_dll}")
message(STATUS "  Includes  : ${_sb6_inc_dir}")
