# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
# 3.25, as kirimaspice needs: it is the first CMake that knows C++26.
cmake_minimum_required(VERSION 3.25)
project(kirimasim_ams LANGUAGES CXX)

# The bridge is built as C++23, as kirimasim and kirimaspice are. 26 is
# accepted too, to see when it can move.
if(NOT DEFINED CMAKE_CXX_STANDARD)
    set(CMAKE_CXX_STANDARD 23)
elseif(NOT CMAKE_CXX_STANDARD MATCHES "^(23|26)$")
    message(FATAL_ERROR "kirimasim-ams is built as C++23 (CMAKE_CXX_STANDARD 23, "
                        "or 26 to try the next standard), not ${CMAKE_CXX_STANDARD}")
endif()
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Warnings for this repository's code, as kirimasim gives its own. With
# KIRIMASIM_AMS_WERROR they are errors: CI sets it on both runners, and other
# compilers only show them. The headers of kirimaspice and of the host are
# system headers here, so a warning in them stops neither CI nor Nightly.
option(KIRIMASIM_AMS_WERROR "Treat warnings in kirimasim-ams's own code as errors" OFF)
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    add_compile_options(-Wall -Wextra -Wpedantic)
    if(KIRIMASIM_AMS_WERROR)
        add_compile_options(-Werror)
    endif()
endif()

find_path(KIRIMASPICE_INCLUDE_DIR kirimaspice/transient.h REQUIRED)
find_library(KIRIMASPICE_LIBRARY kirimaspice_c REQUIRED)
find_path(VPI_INCLUDE_DIR vpi_user.h REQUIRED)
add_library(kirimasim_ams MODULE src/bridge.cpp)
target_include_directories(kirimasim_ams SYSTEM PRIVATE "${KIRIMASPICE_INCLUDE_DIR}" "${VPI_INCLUDE_DIR}")
target_link_libraries(kirimasim_ams PRIVATE "${KIRIMASPICE_LIBRARY}")
set_target_properties(kirimasim_ams PROPERTIES PREFIX "" SUFFIX ".vpi")
if(APPLE)
    target_link_options(kirimasim_ams PRIVATE "LINKER:-undefined,dynamic_lookup")
endif()

include(CTest)
if(BUILD_TESTING)
    enable_language(C)
    # probe checks the VPI operations the bridge uses; shell_probe checks
    # what M7's generated shells will rely on.
    foreach(probe IN ITEMS probe shell_probe)
        add_library(${probe} MODULE tests/${probe}.c)
        target_compile_features(${probe} PRIVATE c_std_11)
        target_include_directories(${probe} SYSTEM PRIVATE "${VPI_INCLUDE_DIR}")
        set_target_properties(${probe} PROPERTIES PREFIX "" SUFFIX ".vpi")
        if(APPLE)
            target_link_options(${probe} PRIVATE "LINKER:-undefined,dynamic_lookup")
        endif()
    endforeach()
    find_package(Python3 3.12 COMPONENTS Interpreter QUIET)
    find_program(KIRIMASIM_EXECUTABLE kirimasim)
    find_program(IVERILOG_EXECUTABLE iverilog)
    find_program(VVP_EXECUTABLE vvp)
    if(Python3_Interpreter_FOUND AND KIRIMASIM_EXECUTABLE AND IVERILOG_EXECUTABLE AND VVP_EXECUTABLE)
        add_test(NAME mixed_signal_comparison COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/compare.py"
            --plugin "$<TARGET_FILE:kirimasim_ams>" --kirimasim "${KIRIMASIM_EXECUTABLE}"
            --iverilog "${IVERILOG_EXECUTABLE}" --vvp "${VVP_EXECUTABLE}"
            --output "${CMAKE_CURRENT_BINARY_DIR}/comparison")
    endif()
    find_path(FST_INCLUDE_DIR fstapi.h)
    find_library(FST_LIBRARY NAMES fst kirimasim_fstapi)
    find_package(ZLIB QUIET)
    if(Python3_Interpreter_FOUND AND KIRIMASIM_EXECUTABLE AND FST_INCLUDE_DIR AND FST_LIBRARY AND ZLIB_FOUND)
        add_executable(fst_values tests/fst_values.c)
        target_include_directories(fst_values SYSTEM PRIVATE "${FST_INCLUDE_DIR}")
        target_link_libraries(fst_values PRIVATE "${FST_LIBRARY}" ZLIB::ZLIB)
        add_executable(wave_reference tests/wave_reference.c)
        target_include_directories(wave_reference SYSTEM PRIVATE "${KIRIMASPICE_INCLUDE_DIR}")
        target_link_libraries(wave_reference PRIVATE "${KIRIMASPICE_LIBRARY}")
        add_test(NAME mixed_signal_fst COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/tests/waveforms.py" --plugin "$<TARGET_FILE:kirimasim_ams>"
            --kirimasim "${KIRIMASIM_EXECUTABLE}" --reader "$<TARGET_FILE:fst_values>"
            --reference "$<TARGET_FILE:wave_reference>" --output "${CMAKE_CURRENT_BINARY_DIR}/waveforms")
    endif()
endif()
