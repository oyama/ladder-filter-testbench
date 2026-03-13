// Variant of models/teensy/ladder_filter.hpp for comparison.
// This version keeps input/output scaling changes separated as an explicit
// model variant.

#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <memory>

#include "filter_ladder.h"

namespace teensy_io_scaled {

class LadderFilter {
public:
    static constexpr float MAX_RESONANCE_K   = 4.5f;
    static constexpr float INTERNAL_SCALE    = 1.0f;

    explicit LadderFilter(float /*sampling_rate*/) {
        make_filter();
    }

    void clear() {
        make_filter();
        in_buf_.fill(0.0f);
        out_buf_.fill(0.0f);
        in_pos_ = 0;
    }

    void set_cutoff(float hz) {
        cutoff_hz_ = hz;
        filter_->frequency(hz);
    }

    void set_resonance(float k) {
        resonance_k_ = std::clamp(k, 0.0f, MAX_RESONANCE_K);
        filter_->resonance(resonance_k_ / 4.0f);
    }

    float process(float x) {
        constexpr float two_vt     = 2.0f * 0.026f;
        constexpr float inv_two_vt = 1.0f / two_vt;

        float y      = out_buf_[in_pos_];
        in_buf_[in_pos_++] = x * inv_two_vt;
        if (in_pos_ == AUDIO_BLOCK_SAMPLES) {
            flush_block();
            in_pos_ = 0;
        }
        return y * two_vt;
    }

private:
    void make_filter() {
        filter_ = std::make_unique<AudioFilterLadder>();
        filter_->frequency(cutoff_hz_);
        filter_->resonance(resonance_k_ / 4.0f);
        filter_->passbandGain(0.0f);
        filter_->inputDrive(1.0f);
    }

    void flush_block() {
        for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) {
            block_.data[i] = static_cast<int16_t>(
                std::clamp(in_buf_[i] * INTERNAL_SCALE * 32767.0f, -32768.0f, 32767.0f));
        }
        filter_->mock_set_input(&block_);
        filter_->update();
        const auto* out = filter_->mock_get_output();
        for (int i = 0; i < AUDIO_BLOCK_SAMPLES; i++) {
            out_buf_[i] = out ? (out->data[i] / 32768.0f / INTERNAL_SCALE) : 0.0f;
        }
    }

    float cutoff_hz_   = 1000.0f;
    float resonance_k_ = 0.0f;

    std::unique_ptr<AudioFilterLadder> filter_;
    audio_block_t block_{};

    std::array<float, AUDIO_BLOCK_SAMPLES> in_buf_{};
    std::array<float, AUDIO_BLOCK_SAMPLES> out_buf_{};
    int in_pos_ = 0;
};

}  // namespace teensy_io_scaled
