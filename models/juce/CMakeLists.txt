if(NOT TARGET juce::juce_dsp)
    add_subdirectory(lib/JUCE lib/JUCE EXCLUDE_FROM_ALL)
endif()

add_library(juce_model INTERFACE)
target_include_directories(juce_model INTERFACE ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(juce_model INTERFACE juce::juce_dsp)
target_compile_features(juce_model INTERFACE cxx_std_20)
