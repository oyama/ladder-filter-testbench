# register_test_case(
#   NAME    <case_name>
#   MODELS  <model1> [model2 ...]  # "spice" triggers Python runner; others use --case/--model args
# )
#
# Creates the following targets:
#   case_<name>        — generate all model CSVs
#   case_<name>_plot   — generate comparison plot
#
function(register_test_case)
  cmake_parse_arguments(TC "" "NAME" "MODELS" ${ARGN})

  if(NOT TC_NAME)
    message(FATAL_ERROR "register_test_case: NAME is required")
  endif()

  set(out_dir "${CMAKE_BINARY_DIR}/out/${TC_NAME}")

  # ---- Per-model CSV generation -------------------------------------------
  set(all_outputs "")
  set(all_model_names "")
  set(all_input_paths "")

  foreach(model IN LISTS TC_MODELS)
    set(csv_out "${out_dir}/${model}.csv")
    list(APPEND all_outputs     "${csv_out}")
    list(APPEND all_model_names "${model}")
    list(APPEND all_input_paths "${csv_out}")

    if(model STREQUAL "spice")
      add_custom_command(OUTPUT "${csv_out}"
        COMMAND "${VENV_PYTHON}" -m tools.spice --case "${TC_NAME}"
        WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
        DEPENDS python_venv
        COMMENT "Running SPICE simulation for ${TC_NAME}"
      )
    else()
      add_custom_command(OUTPUT "${csv_out}"
        COMMAND "$<TARGET_FILE:testbench>" --case "${TC_NAME}" --model "${model}" --output "${csv_out}"
        WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
        DEPENDS testbench
        COMMENT "Running ${model} model for ${TC_NAME}"
      )
    endif()
  endforeach()

  # ---- Aggregate target ---------------------------------------------------
  add_custom_target("case_${TC_NAME}"
    DEPENDS ${all_outputs}
  )

  # ---- Plot target --------------------------------------------------------
  add_custom_target("case_${TC_NAME}_plot"
    COMMAND "${VENV_PYTHON}" -m tools.plot
      --case "${TC_NAME}"
      --input ${all_input_paths}
      --model-name ${all_model_names}
    DEPENDS python_venv "case_${TC_NAME}"
    WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
    COMMENT "Generating plot for ${TC_NAME}"
  )
endfunction()
