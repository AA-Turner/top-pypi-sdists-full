cmake_minimum_required(VERSION 3.19)

# setup.py passes the full file name of the extension, suffix included.
set(EXTENSION_NAME
    "_gc_monitor.so"
    CACHE STRING "Name of the extension")
project(_gc_monitor LANGUAGES CXX)
message(STATUS "Building extension: ${EXTENSION_NAME}")

list(APPEND CMAKE_MODULE_PATH "${CMAKE_CURRENT_SOURCE_DIR}/../cmake")
include(AnalysisFunc)

find_package(Python3 COMPONENTS Interpreter Development)
if(NOT Python3_INCLUDE_DIRS)
    message(FATAL_ERROR "Python3_INCLUDE_DIRS not found")
endif()

# The monitor records its timings in the profiler stats and attaches its snapshots to the uploads of libdd_wrapper.
if(NOT DEFINED DD_WRAPPER_DIR)
    message(FATAL_ERROR "DD_WRAPPER_DIR is not set")
endif()
add_library(dd_wrapper SHARED IMPORTED)
set_target_properties(
    dd_wrapper
    PROPERTIES IMPORTED_LOCATION "${DD_WRAPPER_DIR}/libdd_wrapper${EXTENSION_SUFFIX}" INTERFACE_INCLUDE_DIRECTORIES
                                                                                      "${CMAKE_CURRENT_SOURCE_DIR}/../dd_wrapper/include")

set(THREADS_PREFER_PTHREAD_FLAG ON)
find_package(Threads REQUIRED)

add_library(${EXTENSION_NAME} SHARED _gc_monitor.cpp gc_monitor.cpp gc_monitor_json.cpp)
add_ddup_config(${EXTENSION_NAME})

# The Python C API macros use old-style casts.
set_source_files_properties(_gc_monitor.cpp gc_monitor.cpp PROPERTIES COMPILE_FLAGS "-Wno-old-style-cast")

# setup.py expects the exact file name, and only PyInit__gc_monitor needs to be exported.
set_target_properties(
    ${EXTENSION_NAME}
    PROPERTIES PREFIX ""
               SUFFIX ""
               CXX_VISIBILITY_PRESET hidden
               VISIBILITY_INLINES_HIDDEN ON)

target_include_directories(${EXTENSION_NAME} PRIVATE .)
target_include_directories(${EXTENSION_NAME} SYSTEM PRIVATE ${Python3_INCLUDE_DIRS} ${RUST_GENERATED_HEADERS_DIR})

# libdd_wrapper sits one directory up, in _ddtrace_native/profiling.
if(APPLE)
    set_target_properties(${EXTENSION_NAME} PROPERTIES INSTALL_RPATH "@loader_path/.." BUILD_WITH_INSTALL_RPATH TRUE)
elseif(UNIX)
    set_target_properties(${EXTENSION_NAME} PROPERTIES INSTALL_RPATH "$ORIGIN/.." BUILD_WITH_INSTALL_RPATH TRUE)
endif()

target_link_libraries(${EXTENSION_NAME} PRIVATE dd_wrapper Threads::Threads)

if(LIB_INSTALL_DIR)
    install(TARGETS ${EXTENSION_NAME} LIBRARY DESTINATION ${LIB_INSTALL_DIR})
endif()
