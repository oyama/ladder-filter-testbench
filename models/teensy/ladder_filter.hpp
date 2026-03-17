// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// Teensy Audio Library ladder filter — testbench wrapper.
//
// Provenance:
//   Wraps AudioFilterLadder from the Teensy Audio Library by Richard van
//   Hoesel (MIT, 2021). Algorithm: Huovilainen New Moog (HNM) as per
//   CMJ Jun 2006. The DSP core is unmodified.
//   https://github.com/PaulStoffregen/Audio
//
// Platform adaptation (stubs/):
//   Arduino.h, AudioStream.h, arm_math.h stubs allow compilation on
//   Linux/macOS. arm_math.h implements arm_fir_interpolate_f32 and
//   arm_fir_decimate_f32 as portable polyphase FIR routines so that
//   initpoly() sets polyCapable = true and update() uses the polyphase
//   FIR oversampling path — identical in quality to real Teensy hardware.
//
// Sample rate:
//   AUDIO_SAMPLE_RATE_EXACT is a compile-time constant in the Teensy
//   library, fixed at 44100 Hz. The sampling_rate argument to the
//   constructor is accepted for interface compatibility but ignored.
//   Test cases should be configured at 44100 Hz for correct results.
//
// Resonance mapping:
//   resonance(res) sets internal K = res * 4.  We pass res = k / 4.0
//   so that K = k — the same convention as the other models in this
//   testbench (self-oscillation near k ≈ 4).
//   passbandGain(0.0) disables the default pbg = 0.5 feedforward
//   compensation, which would otherwise add an input boost of 1 + 0.5*K.
//
// Latency:
//   One block (128 samples) of latency due to block-based processing.
//
// int16 dynamic range and INTERNAL_SCALE:
//   AudioFilterLadder transports audio as int16_t (±32767). Testbench
//   signals are voltages (e.g., 0.01 V), which map to only ~327 int16
//   steps — severe quantization. INTERNAL_SCALE multiplies the float
//   signal before int16 conversion and divides it back on output so that
//   the full int16 range is used more effectively.
//   Value 1: raw clip at ±32767/32767 = ±1.0 normalised unit (±2·VT ≈ ±52 mV).
//   Chosen to avoid int16 saturation when VT normalisation is applied by the
//   test harness (input × 1/(2·VT) ≈ 19.23). With INTERNAL_SCALE=1 the
//   resolution at 0.01 V VT-normalised input (≈ 0.19) is ~6200 steps (≈12.6 bits).
//   Linear behaviour is unaffected; nonlinear operating point shifts
//   with the scale — this is an inherent limitation of int16 transport.

#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <memory>

#include "filter_ladder.h"

namespace teensy_model {

class LadderFilter {
public:
    static constexpr float MAX_RESONANCE_K   = 4.5f;
    static constexpr float VT                = 0.026f;
    static constexpr float TWO_VT            = 2.0f * VT;
    static constexpr float INV_TWO_VT        = 1.0f / TWO_VT;
    // Note: int16 transport clamps at ±1/INTERNAL_SCALE normalised units.
    // Scale factor applied before int16 conversion (and inverted on output).
    // Raises the effective resolution for small testbench signals.
    static constexpr float INTERNAL_SCALE    = 1.0f;

    // sampling_rate is accepted for interface compatibility but ignored;
    // the filter always runs at AUDIO_SAMPLE_RATE_EXACT (44100 Hz).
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

    // Sample-by-sample interface. Returns the output one block (128 samples)
    // behind the input; the first 128 output samples are zero.
    float process(float x) {
        float y      = out_buf_[in_pos_];   // output from previous block
        // Normalize into the transistor pair's 2*Vt domain so Teensy's
        // nonlinearity operates at the same level as the SPICE reference.
        in_buf_[in_pos_++] = x * INV_TWO_VT;
        if (in_pos_ == AUDIO_BLOCK_SAMPLES) {
            flush_block();
            in_pos_ = 0;
        }
        // Restore the external signal domain after the internally scaled run.
        return y * TWO_VT;
    }

private:
    void make_filter() {
        filter_ = std::make_unique<AudioFilterLadder>();
        filter_->frequency(cutoff_hz_);
        filter_->resonance(resonance_k_ / 4.0f);
        filter_->passbandGain(0.0f);             // disable pbg feedforward boost
        filter_->inputDrive(1.0f);               // unity gain on input path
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

    float cutoff_hz_  = 1000.0f;
    float resonance_k_ = 0.0f;

    std::unique_ptr<AudioFilterLadder> filter_;
    audio_block_t block_{};

    std::array<float, AUDIO_BLOCK_SAMPLES> in_buf_{};
    std::array<float, AUDIO_BLOCK_SAMPLES> out_buf_{};
    int in_pos_ = 0;
};

}  // namespace teensy_model
