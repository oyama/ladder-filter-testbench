include(ExternalProject)

# Bundled Csound is pinned to the stable 6.18.1 release, whose host API
# version remains 6.0 across platforms.
set(TESTBENCH_CSOUND_API_VERSION "6.0")

# Csound cannot be integrated with a plain add_subdirectory() in this project.
#
# The upstream Csound build writes generated files relative to CMAKE_SOURCE_DIR
# (notably Android/CsoundAndroid/jni/version.h). When Csound is added as a
# normal subdirectory, CMAKE_SOURCE_DIR becomes the testbench root and those
# generated files leak into this repository's top-level tree.
#
# To keep the bundled submodule unmodified while avoiding those side effects,
# the testbench configures lib/Csound as a separate CMake project via
# ExternalProject_Add(). This keeps Csound's own CMAKE_SOURCE_DIR rooted at the
# submodule instead of the testbench, while still exposing a normal imported
# library target (Csound::Csound) to the rest of the testbench.
#
# The top-level CMakeLists.txt intentionally keeps the integration surface small:
#
#   testbench_csound_add_subdirectory(lib/Csound)
#
# so the fact that Csound needs special handling remains visible, but the
# platform-specific details stay confined to this helper.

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
      INTERFACE_INCLUDE_DIRECTORIES "${_header_dir};${source_dir}/include"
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
  set(_build_dir "${CMAKE_BINARY_DIR}/_deps/csound-build")
  set(_api_version "${TESTBENCH_CSOUND_API_VERSION}")

  _testbench_csound_common_cmake_args(_cmake_args)
  _testbench_csound_build_target_name(_build_target)

  ExternalProject_Add(testbench_csound_external
    SOURCE_DIR "${_source_dir}"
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
