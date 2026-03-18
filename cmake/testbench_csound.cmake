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

  # Forward the parent project's toolchain-related cache settings into the
  # nested Csound configure so ExternalProject builds do not silently fall back
  # to upstream defaults that differ from the top-level build.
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

function(_testbench_csound_setup_imported_target api_version source_dir generated_header_dir header_dir library_path plugin_dir imported_implib)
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

function(testbench_csound_add_subdirectory directory)
  get_filename_component(_source_dir "${directory}" ABSOLUTE BASE_DIR "${CMAKE_SOURCE_DIR}")
  set(_build_dir "${CMAKE_BINARY_DIR}/_deps/csound-build")
  set(_api_version "${TESTBENCH_CSOUND_API_VERSION}")
  set(_generated_header_dir "${_build_dir}/include")

  _testbench_csound_common_cmake_args(_cmake_args)
  _testbench_csound_artifact_layout(_layout "${_api_version}" "${_build_dir}")
  if(NOT "${_layout_FRAMEWORK_DEST}" STREQUAL "")
    list(APPEND _cmake_args -DCS_FRAMEWORK_DEST=${_layout_FRAMEWORK_DEST})
  endif()

  ExternalProject_Add(testbench_csound_external
    SOURCE_DIR "${_source_dir}"
    BINARY_DIR "${_build_dir}"
    UPDATE_COMMAND ""
    PATCH_COMMAND ""
    INSTALL_COMMAND ""
    CMAKE_ARGS ${_cmake_args}
    BUILD_COMMAND ${CMAKE_COMMAND} --build <BINARY_DIR> --target ${_layout_BUILD_TARGET}
    BUILD_BYPRODUCTS ${_layout_BYPRODUCTS}
  )

  _testbench_csound_setup_imported_target(
    "${_api_version}"
    "${_source_dir}"
    "${_generated_header_dir}"
    "${_layout_HEADER_DIR}"
    "${_layout_LIBRARY_PATH}"
    "${_layout_PLUGIN_DIR}"
    "${_layout_IMPORTED_IMPLIB}"
  )
  set(TESTBENCH_CSOUND_RUNTIME_PATHS "${_layout_RUNTIME_PATHS}" PARENT_SCOPE)
endfunction()

function(testbench_csound_configure_runtime target_name)
  if(TESTBENCH_CSOUND_RUNTIME_PATHS)
    set_property(TARGET "${target_name}" APPEND PROPERTY BUILD_RPATH ${TESTBENCH_CSOUND_RUNTIME_PATHS})
  endif()
endfunction()
