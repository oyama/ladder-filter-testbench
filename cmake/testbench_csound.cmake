include(ExternalProject)

# Csound cannot be integrated with a plain add_subdirectory() in this project.
#
# The upstream Csound build writes generated files relative to CMAKE_SOURCE_DIR
# (notably Android/CsoundAndroid/jni/version.h). When Csound is added as a
# normal subdirectory, CMAKE_SOURCE_DIR becomes the testbench root and those
# generated files leak into this repository's top-level tree.
#
# To keep the bundled submodule unmodified while avoiding those side effects,
# the testbench stages lib/Csound into build/_deps/csound-src and configures it
# as a separate CMake project via ExternalProject_Add(). This keeps Csound's
# own generated files inside the build tree, while still exposing a normal
# imported library target (Csound::Csound) to the rest of the testbench.
#
# The top-level CMakeLists.txt intentionally keeps the integration surface small:
#
#   testbench_csound_add_subdirectory(lib/Csound)
#
# so the fact that Csound needs special handling remains visible, but the
# platform-specific details stay confined to this helper.

function(_testbench_csound_get_api_version out_var source_dir)
  file(STRINGS "${source_dir}/CMakeLists.txt"
       _api_line
       REGEX "^set\\(APIVERSION \"[^\"]+\"\\)")
  string(REGEX REPLACE "^set\\(APIVERSION \"([^\"]+)\"\\)$" "\\1"
         _api_version
         "${_api_line}")
  if(NOT _api_version)
    message(FATAL_ERROR "Unable to determine Csound APIVERSION from ${source_dir}/CMakeLists.txt")
  endif()
  set(${out_var} "${_api_version}" PARENT_SCOPE)
endfunction()

function(_testbench_csound_stage_source source_dir staged_dir)
  # Recreate a clean staged source tree so Csound sees itself as the top-level
  # project during configure/build.
  file(REMOVE_RECURSE "${staged_dir}")
  file(MAKE_DIRECTORY "${staged_dir}")
  file(COPY "${source_dir}/" DESTINATION "${staged_dir}")
endfunction()

function(_testbench_csound_common_cmake_args out_var)
  # Build only the host API pieces needed by models/csound. This avoids
  # pulling in installers, tests, and other optional subsystems.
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
  if(APPLE)
    list(APPEND _args -DCS_FRAMEWORK_DEST=${CMAKE_BINARY_DIR}/lib/Csound)
  endif()
  set(${out_var} "${_args}" PARENT_SCOPE)
endfunction()

function(_testbench_csound_setup_imported_target api_version source_dir)
  if(TARGET Csound::Csound)
    return()
  endif()

  # Normalize Csound's platform-dependent output names into a single imported
  # target that the wrapper model can link against.
  if(APPLE)
    set(_library_path
      "${CMAKE_BINARY_DIR}/lib/Csound/CsoundLib64.framework/Versions/${api_version}/CsoundLib64")
    set(_header_dir
      "${CMAKE_BINARY_DIR}/lib/Csound/CsoundLib64.framework/Versions/${api_version}/Headers")
    set(_plugin_dir
      "${CMAKE_BINARY_DIR}/lib/Csound/CsoundLib64.framework/Versions/${api_version}/Resources/Opcodes64")
    add_library(Csound::Csound SHARED IMPORTED GLOBAL)
    set_target_properties(Csound::Csound PROPERTIES
      IMPORTED_LOCATION "${_library_path}"
      INTERFACE_INCLUDE_DIRECTORIES "${source_dir}/include;${_header_dir}"
    )
  elseif(WIN32)
    set(_library_path "${CMAKE_BINARY_DIR}/lib/csound64.dll")
    set(_implib_path "${CMAKE_BINARY_DIR}/lib/csound64.lib")
    set(_plugin_dir "${CMAKE_BINARY_DIR}/lib/csound/plugins64-${api_version}")
    add_library(Csound::Csound SHARED IMPORTED GLOBAL)
    set_target_properties(Csound::Csound PROPERTIES
      IMPORTED_LOCATION "${_library_path}"
      IMPORTED_IMPLIB "${_implib_path}"
      INTERFACE_INCLUDE_DIRECTORIES "${source_dir}/include"
    )
  else()
    set(_library_path "${CMAKE_BINARY_DIR}/lib/libcsound64.so")
    set(_plugin_dir "${CMAKE_BINARY_DIR}/lib/csound/plugins64-${api_version}")
    add_library(Csound::Csound SHARED IMPORTED GLOBAL)
    set_target_properties(Csound::Csound PROPERTIES
      IMPORTED_LOCATION "${_library_path}"
      INTERFACE_INCLUDE_DIRECTORIES "${source_dir}/include"
    )
  endif()

  file(MAKE_DIRECTORY "${_plugin_dir}")
  add_dependencies(Csound::Csound testbench_csound_external)
endfunction()

function(_testbench_csound_build_target_name out_var)
  if(APPLE)
    set(${out_var} "CsoundLib64" PARENT_SCOPE)
  else()
    set(${out_var} "csound64" PARENT_SCOPE)
  endif()
endfunction()

function(testbench_csound_add_subdirectory directory)
  get_filename_component(_source_dir "${directory}" ABSOLUTE BASE_DIR "${CMAKE_SOURCE_DIR}")
  set(_staged_source_dir "${CMAKE_BINARY_DIR}/_deps/csound-src")
  set(_build_dir "${CMAKE_BINARY_DIR}/_deps/csound-build")

  _testbench_csound_stage_source("${_source_dir}" "${_staged_source_dir}")
  _testbench_csound_get_api_version(_api_version "${_source_dir}")
  _testbench_csound_common_cmake_args(_cmake_args)
  _testbench_csound_build_target_name(_build_target)

  ExternalProject_Add(testbench_csound_external
    SOURCE_DIR "${_staged_source_dir}"
    BINARY_DIR "${_build_dir}"
    UPDATE_COMMAND ""
    PATCH_COMMAND ""
    INSTALL_COMMAND ""
    CMAKE_ARGS ${_cmake_args}
    BUILD_COMMAND ${CMAKE_COMMAND} --build <BINARY_DIR> --target ${_build_target}
    BUILD_BYPRODUCTS
      "${CMAKE_BINARY_DIR}/lib/Csound/CsoundLib64.framework/Versions/${_api_version}/CsoundLib64"
      "${CMAKE_BINARY_DIR}/lib/libcsound64.so"
      "${CMAKE_BINARY_DIR}/lib/csound64.dll"
      "${CMAKE_BINARY_DIR}/lib/csound64.lib"
  )

  _testbench_csound_setup_imported_target("${_api_version}" "${_source_dir}")
endfunction()
