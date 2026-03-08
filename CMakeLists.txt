cmake_minimum_required(VERSION 3.20)
project(ladder_filter_testbench LANGUAGES CXX)

include(cmake/python_venv.cmake)
add_subdirectory(models/dangelo2014)
add_subdirectory(lib/JUCE)
add_subdirectory(models/juce)

add_executable(linear_response_shape
  src/tests/linear_response_shape_main.cpp
)
target_include_directories(linear_response_shape PRIVATE
  ${CMAKE_CURRENT_SOURCE_DIR}/src
  ${CMAKE_CURRENT_SOURCE_DIR}
)
target_link_libraries(linear_response_shape PRIVATE dangelo2014 juce_model)
target_compile_features(linear_response_shape PRIVATE cxx_std_20)


add_custom_command(OUTPUT ${CMAKE_BINARY_DIR}/out/linear_response_shape/spice.csv
  COMMAND ${VENV_PYTHON} -m tools.spice --case linear_response_shape
  WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
  DEPENDS python_venv
  COMMENT "Running SPICE simulation"
)
add_custom_command(OUTPUT ${CMAKE_BINARY_DIR}/out/linear_response_shape/dangelo2014.csv
  COMMAND $<TARGET_FILE:linear_response_shape> --model dangelo2014
  WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
  DEPENDS linear_response_shape
  COMMENT "Running D'Angelo 2014 model"
)
add_custom_command(OUTPUT ${CMAKE_BINARY_DIR}/out/linear_response_shape/juce.csv
  COMMAND $<TARGET_FILE:linear_response_shape> --model juce
  WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
  DEPENDS linear_response_shape
  COMMENT "Running JUCE model"
)


add_custom_target(case_linear_response_shape DEPENDS
  ${CMAKE_BINARY_DIR}/out/linear_response_shape/spice.csv
  ${CMAKE_BINARY_DIR}/out/linear_response_shape/dangelo2014.csv
  ${CMAKE_BINARY_DIR}/out/linear_response_shape/juce.csv)

add_custom_target(case_linear_response_shape_plot
  COMMAND ${VENV_PYTHON} -m tools.plot
    --case linear_response_shape
    --input
      ${CMAKE_BINARY_DIR}/out/linear_response_shape/spice.csv
      ${CMAKE_BINARY_DIR}/out/linear_response_shape/dangelo2014.csv
      ${CMAKE_BINARY_DIR}/out/linear_response_shape/juce.csv
    --model-name
      spice
      dangelo2014
      juce
  DEPENDS python_venv case_linear_response_shape
  WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
  COMMENT "Generating plot for linear_response_shape"
)
