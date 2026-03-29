cmake_minimum_required(VERSION 3.22)
project(ladder_filter_testbench LANGUAGES C CXX)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
list(APPEND CMAKE_MODULE_PATH "${CMAKE_SOURCE_DIR}/cmake")

include(cmake/python_venv.cmake)
include(cmake/testbench_register_case.cmake)
include(cmake/testbench_register_model.cmake)

# spice is not a digital model; it seeds the default list before testbench_register_model() calls.
set(TESTBENCH_DEFAULT_MODELS spice)

testbench_register_model(huovilainen2004 DEFAULT)
testbench_register_model(zavalishin2012 DEFAULT)
testbench_register_model(zavalishin2012_boundary_in DIRECTORY models/zavalishin2012/variants/zavalishin2012_boundary_in)
testbench_register_model(zavalishin2012_linear_in_stage1 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage1)
testbench_register_model(zavalishin2012_linear_in_stage2 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage2)
testbench_register_model(zavalishin2012_linear_in_stage3 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage3)
testbench_register_model(zavalishin2012_linear_in_stage4 DIRECTORY models/zavalishin2012/variants/zavalishin2012_linear_in_stage4)
testbench_register_model(zavalishin2012_ablate_stage234 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage234)
testbench_register_model(zavalishin2012_ablate_stage24 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage24)
testbench_register_model(zavalishin2012_ablate_stage34 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage34)
testbench_register_model(zavalishin2012_ablate_stage13 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage13)
testbench_register_model(zavalishin2012_ablate_stage14 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage14)
testbench_register_model(zavalishin2012_ablate_stage23 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage23)
testbench_register_model(zavalishin2012_ablate_stage134 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage134)
testbench_register_model(zavalishin2012_ablate_stage124 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage124)
testbench_register_model(zavalishin2012_ablate_stage123 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage123)
testbench_register_model(zavalishin2012_ablate_stage12 DIRECTORY models/zavalishin2012/variants/zavalishin2012_ablate_stage12)
testbench_register_model(zavalishin2012_boundary_in_fb DIRECTORY models/zavalishin2012/variants/zavalishin2012_boundary_in_fb)
testbench_register_model(zavalishin2012_atan DIRECTORY models/zavalishin2012/variants/zavalishin2012_atan)
testbench_register_model(zavalishin2012_softclip DIRECTORY models/zavalishin2012/variants/zavalishin2012_softclip)
testbench_register_model(zavalishin2012_hardclip DIRECTORY models/zavalishin2012/variants/zavalishin2012_hardclip)
testbench_register_model(dangelo2014 DEFAULT)
testbench_register_model(dangelo2013)
testbench_register_model(faust TARGET faust_model)
testbench_register_model(teensy NAMESPACE teensy_model TARGET teensy_model)
testbench_register_model(daisy TARGET daisy_model)
testbench_register_model(mystran2012)


# Generate src/model_registry.hpp in the build tree.
generate_model_registry()

add_executable(testbench src/tests/main.cpp)
target_include_directories(testbench PRIVATE
  "${MODEL_REGISTRY_INCLUDE_DIR}"
  "${CMAKE_SOURCE_DIR}/src"
  "${CMAKE_SOURCE_DIR}"
)
target_link_libraries(testbench PRIVATE ${TESTBENCH_MODULE_TARGETS})
target_compile_features(testbench PRIVATE cxx_std_20)
testbench_apply_runtime_paths(testbench)

testbench_register_case(linear_frequency_response  SAMPLING_RATE 192000)
testbench_register_case(linear_cutoff_accuracy     SAMPLING_RATE 192000)
testbench_register_case(linear_resonance_gain)
testbench_register_case(self_oscillation_sustain   SAMPLING_RATE 192000)
testbench_register_case(nonlinear_cutoff_shift     SAMPLING_RATE 192000)
testbench_register_case(nonlinear_cutoff_sweep     SAMPLING_RATE 192000)
testbench_register_case(nonlinear_harmonic_spectra)
testbench_register_case(nonlinear_drive_sweep SAMPLING_RATE 192000)

add_custom_target(plots DEPENDS ${TESTBENCH_CASE_TARGETS})

add_custom_target(report
  COMMAND "${VENV_PYTHON}" -m testbench.report
          --build-dir "${CMAKE_BINARY_DIR}"
          --output "${CMAKE_BINARY_DIR}/results/report.md"
  DEPENDS
    python_venv
    ${TESTBENCH_CASE_TARGETS}
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  COMMENT "Generating quantitative metrics report -> results/report.md"
)
