#pragma once

#include <array>
#include <juce_dsp/juce_dsp.h>

namespace juce_model {

class LadderFilter {
public:
    static constexpr float VT         = 0.026f;
    static constexpr float TWO_VT     = 2.0f * VT;
    static constexpr float INV_TWO_VT = 1.0f / TWO_VT;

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
        // Normalize into the transistor pair's 2*Vt domain so JUCE's saturator
        // operates at the same level as the SPICE reference.
        sample_[0] = x * INV_TWO_VT;

        float* channels[] = { sample_.data() };
        juce::dsp::AudioBlock<float> block(channels, 1, 0, 1);
        juce::dsp::ProcessContextReplacing<float> context(block);
        filter_.process(context);

        // Cancel JUCE's hard-coded outputGain (1.2), then restore the external
        // signal domain after running internally at the SPICE-matched level.
        return (sample_[0] / 1.2f) * TWO_VT;
    }

private:
    float sampling_rate_ = 48000.0f;
    float cutoff_hz_ = 1000.0f;
    float resonance_k_ = 0.0f;

    std::array<float, 1> sample_{};
    juce::dsp::LadderFilter<float> filter_;

    void flush_smoothing() {
        // JUCE's LadderFilter hard-codes a 50 ms parameter ramp internally.
        // For fixed-parameter cases we burn through that ramp with zero input
        // so the smoother settles without wiping the internal ladder state.
        constexpr int kFlushSamples = 48000;
        for (int i = 0; i < kFlushSamples; ++i) {
            process(0.0f);
        }
        filter_.reset();
    }

};

}  // namespace juce_model
