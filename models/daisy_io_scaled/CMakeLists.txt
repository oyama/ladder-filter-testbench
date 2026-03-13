# daisy_io_scaled — DaisySP LadderFilter wrapper with explicit I/O scaling variant
#
# Compiles ladder.cpp from the DaisySP submodule (lib/DaisySP) as a static
# library and exposes the testbench wrapper header (ladder_filter.hpp).

add_library(daisy_io_scaled STATIC
    ${CMAKE_SOURCE_DIR}/lib/DaisySP/Source/Filters/ladder.cpp
)

target_include_directories(daisy_io_scaled
    PUBLIC  ${CMAKE_CURRENT_SOURCE_DIR}
    PUBLIC  ${CMAKE_SOURCE_DIR}/lib/DaisySP/Source/Filters
    PRIVATE ${CMAKE_SOURCE_DIR}/lib/DaisySP/Source
)

target_compile_features(daisy_io_scaled PUBLIC cxx_std_20)
