add_library(vcvrack_model STATIC
    ladder_filter.cpp
)

target_include_directories(vcvrack_model PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${CMAKE_CURRENT_SOURCE_DIR}/stubs
)

target_compile_features(vcvrack_model PUBLIC cxx_std_20)
