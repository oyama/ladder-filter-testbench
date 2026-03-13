// Variant of models/juce/ladder_filter.hpp for comparison.
// This version keeps input/output scaling changes separated as an explicit
// model variant.

#pragma once

#include <array>
#include <juce_dsp/juce_dsp.h>

namespace juce_io_scaled {

class LadderFilter {
public:

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        juce::dsp::ProcessSpec spec{};
        spec.sampleRate = static_cast<double>(sampling_rate_);
        spec.maximumBlockSize = 1;
        spec.numChannels = 1;
        filter_.prepare(spec);
        filter_.setMode(juce::dsp::LadderFilterMode::LPF24);
        filter_.setDrive(1.0f);
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        filter_.reset();
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = cutoff_hz;
        filter_.setCutoffFrequencyHz(cutoff_hz_);
        flush_smoothing();
    }

    void set_resonance(float resonance_k) {
        resonance_k_ = resonance_k / 4.5f;
        filter_.setResonance(resonance_k_);
        flush_smoothing();
    }

    float process(float x) {
        constexpr float two_vt     = 2.0f * 0.026f;
        constexpr float inv_two_vt = 1.0f / two_vt;
        sample_[0] = x * inv_two_vt;

        float* channels[] = { sample_.data() };
        juce::dsp::AudioBlock<float> block(channels, 1, 0, 1);
        juce::dsp::ProcessContextReplacing<float> context(block);
        filter_.process(context);

        // Cancel the hard-coded outputGain (1.2) in JUCE's LadderFilter.
        return (sample_[0] / 1.2f) * two_vt;
    }

private:
    float sampling_rate_ = 48000.0f;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    std::array<float, 1> sample_{};
    juce::dsp::LadderFilter<float> filter_;

    void flush_smoothing() {
        constexpr int kFlushSamples = 48000;
        for (int i = 0; i < kFlushSamples; ++i) {
            process(0.0f);
        }
        filter_.reset();
    }
};

}  // namespace juce_io_scaled
