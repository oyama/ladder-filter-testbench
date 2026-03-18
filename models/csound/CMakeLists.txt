# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroyuki OYAMA

include(ExternalProject)

# Bundled Csound is pinned to the stable 6.18.1 release, whose host API
# version remains 6.0 across platforms.
set(TESTBENCH_CSOUND_API_VERSION "6.0")

function(_testbench_csound_common_cmake_args out_var)
    set(_args
        -DBUILD_TESTS=OFF
        -DBUILD_UTILITIES=OFF
        -DBUILD_INSTALLER=OFF
        -DBUILD_STATIC_LIBRARY=OFF
        -DUSE_VCPKG=OFF
        -DLIBRARY_INSTALL_DIR=${CMAKE_BINARY_DIR}/lib
    )

    if(CMAKE_BUILD_TYPE)
        list(APPEND _args -DCMAKE_BUILD_TYPE=${CMAKE_BUILD_TYPE})
    endif()
    foreach(_var
        CMAKE_C_COMPILER
        CMAKE_CXX_COMPILER
        CMAKE_TOOLCHAIN_FILE
        CMAKE_PREFIX_PATH
        CMAKE_FIND_ROOT_PATH
        CMAKE_OSX_DEPLOYMENT_TARGET
        CMAKE_OSX_SYSROOT
        CMAKE_OSX_ARCHITECTURES)
        if(DEFINED ${_var} AND NOT "${${_var}}" STREQUAL "")
            list(APPEND _args -D${_var}=${${_var}})
        endif()
    endforeach()
    set(${out_var} "${_args}" PARENT_SCOPE)
endfunction()

function(_testbench_csound_artifact_layout out_prefix api_version build_dir)
    if(APPLE)
        set(${out_prefix}_BUILD_TARGET "CsoundLib64" PARENT_SCOPE)
        set(${out_prefix}_FRAMEWORK_DEST "${CMAKE_BINARY_DIR}/lib/Csound" PARENT_SCOPE)
        set(${out_prefix}_LIBRARY_PATH
            "${build_dir}/CsoundLib64.framework/Versions/${api_version}/CsoundLib64" PARENT_SCOPE)
        set(${out_prefix}_HEADER_DIR
            "${build_dir}/CsoundLib64.framework/Versions/${api_version}/Headers" PARENT_SCOPE)
        set(${out_prefix}_PLUGIN_DIR
            "${CMAKE_BINARY_DIR}/lib/Csound/CsoundLib64.framework/Versions/${api_version}/Resources/Opcodes64" PARENT_SCOPE)
        set(${out_prefix}_BYPRODUCTS
            "${build_dir}/CsoundLib64.framework/Versions/${api_version}/CsoundLib64" PARENT_SCOPE)
        set(${out_prefix}_IMPORTED_IMPLIB "" PARENT_SCOPE)
        set(${out_prefix}_RUNTIME_PATHS
            "${build_dir};${CMAKE_BINARY_DIR}/lib/Csound" PARENT_SCOPE)
    elseif(WIN32)
        set(${out_prefix}_BUILD_TARGET "csound64" PARENT_SCOPE)
        set(${out_prefix}_FRAMEWORK_DEST "" PARENT_SCOPE)
        set(${out_prefix}_LIBRARY_PATH "${CMAKE_BINARY_DIR}/lib/csound64.dll" PARENT_SCOPE)
        set(${out_prefix}_HEADER_DIR "" PARENT_SCOPE)
        set(${out_prefix}_PLUGIN_DIR "${CMAKE_BINARY_DIR}/lib/csound/plugins64-${api_version}" PARENT_SCOPE)
        set(${out_prefix}_BYPRODUCTS
            "${CMAKE_BINARY_DIR}/lib/csound64.dll;${CMAKE_BINARY_DIR}/lib/csound64.lib" PARENT_SCOPE)
        set(${out_prefix}_IMPORTED_IMPLIB "${CMAKE_BINARY_DIR}/lib/csound64.lib" PARENT_SCOPE)
        set(${out_prefix}_RUNTIME_PATHS "" PARENT_SCOPE)
    else()
        set(${out_prefix}_BUILD_TARGET "csound64" PARENT_SCOPE)
        set(${out_prefix}_FRAMEWORK_DEST "" PARENT_SCOPE)
        set(${out_prefix}_LIBRARY_PATH "${CMAKE_BINARY_DIR}/lib/libcsound64.so" PARENT_SCOPE)
        set(${out_prefix}_HEADER_DIR "" PARENT_SCOPE)
        set(${out_prefix}_PLUGIN_DIR "${CMAKE_BINARY_DIR}/lib/csound/plugins64-${api_version}" PARENT_SCOPE)
        set(${out_prefix}_BYPRODUCTS "${CMAKE_BINARY_DIR}/lib/libcsound64.so" PARENT_SCOPE)
        set(${out_prefix}_IMPORTED_IMPLIB "" PARENT_SCOPE)
        set(${out_prefix}_RUNTIME_PATHS "" PARENT_SCOPE)
    endif()
endfunction()

function(_testbench_csound_setup_imported_target source_dir generated_header_dir header_dir library_path plugin_dir imported_implib)
    if(TARGET Csound::Csound)
        return()
    endif()

    set(_include_dirs "${generated_header_dir}")
    if(NOT "${header_dir}" STREQUAL "")
        list(APPEND _include_dirs "${header_dir}")
    endif()
    list(APPEND _include_dirs "${source_dir}/include")

    add_library(Csound::Csound SHARED IMPORTED GLOBAL)
    set_target_properties(Csound::Csound PROPERTIES
        IMPORTED_LOCATION "${library_path}"
        INTERFACE_INCLUDE_DIRECTORIES "${_include_dirs}"
    )
    if(NOT "${imported_implib}" STREQUAL "")
        set_target_properties(Csound::Csound PROPERTIES
            IMPORTED_IMPLIB "${imported_implib}"
        )
    endif()

    file(MAKE_DIRECTORY "${plugin_dir}")
    add_dependencies(Csound::Csound testbench_csound_external)
endfunction()

add_library(csound_model INTERFACE)
target_include_directories(csound_model INTERFACE
    ${CMAKE_CURRENT_SOURCE_DIR}
)
set(CSOUND_MOOGLADDER_INPUT_DRIVE "23.4750606" CACHE STRING "Input pre-drive for the Csound moogladder wrapper")
target_compile_definitions(csound_model INTERFACE
    CSOUND_MOOGLADDER_INPUT_DRIVE=${CSOUND_MOOGLADDER_INPUT_DRIVE}
)

get_filename_component(_csound_source_dir "${CMAKE_CURRENT_SOURCE_DIR}/lib/Csound" ABSOLUTE)
set(_csound_build_dir "${CMAKE_BINARY_DIR}/models/csound/_deps/csound-build")
set(_csound_generated_header_dir "${_csound_build_dir}/include")
_testbench_csound_common_cmake_args(_csound_cmake_args)
_testbench_csound_artifact_layout(_csound_layout "${TESTBENCH_CSOUND_API_VERSION}" "${_csound_build_dir}")
if(NOT "${_csound_layout_FRAMEWORK_DEST}" STREQUAL "")
    list(APPEND _csound_cmake_args -DCS_FRAMEWORK_DEST=${_csound_layout_FRAMEWORK_DEST})
endif()

ExternalProject_Add(testbench_csound_external
    SOURCE_DIR "${_csound_source_dir}"
    BINARY_DIR "${_csound_build_dir}"
    UPDATE_COMMAND ""
    PATCH_COMMAND ""
    INSTALL_COMMAND ""
    CMAKE_ARGS ${_csound_cmake_args}
    BUILD_COMMAND ${CMAKE_COMMAND} --build <BINARY_DIR> --target ${_csound_layout_BUILD_TARGET}
    BUILD_BYPRODUCTS ${_csound_layout_BYPRODUCTS}
)

_testbench_csound_setup_imported_target(
    "${_csound_source_dir}"
    "${_csound_generated_header_dir}"
    "${_csound_layout_HEADER_DIR}"
    "${_csound_layout_LIBRARY_PATH}"
    "${_csound_layout_PLUGIN_DIR}"
    "${_csound_layout_IMPORTED_IMPLIB}"
)
testbench_append_runtime_paths(${_csound_layout_RUNTIME_PATHS})

target_link_libraries(csound_model INTERFACE Csound::Csound)
target_compile_features(csound_model INTERFACE cxx_std_20)
