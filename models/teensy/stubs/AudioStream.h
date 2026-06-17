// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
// Minimal AudioStream stub for compiling Teensy Audio Library on non-Teensy platforms.
#pragma once
#include <cstdint>
#include <cstring>

#ifndef AUDIO_BLOCK_SAMPLES
#define AUDIO_BLOCK_SAMPLES 128
#endif

#ifndef AUDIO_SAMPLE_RATE_EXACT
#define AUDIO_SAMPLE_RATE_EXACT 44100.0f
#endif

struct audio_block_t {
    int16_t data[AUDIO_BLOCK_SAMPLES];
};

class AudioStream {
   public:
    AudioStream(int n_inputs, audio_block_t** queue) : n_inputs_(n_inputs), queue_(queue) {
        for (int i = 0; i < n_inputs_; i++)
            queue_[i] = nullptr;
    }
    virtual ~AudioStream() = default;
    virtual void update() = 0;

    // Mock interface: set input block before calling update(), read output after.
    void mock_set_input(audio_block_t* block, int index = 0) {
        if (index >= 0 && index < n_inputs_)
            queue_[index] = block;
    }
    audio_block_t* mock_get_output() const {
        return last_output_;
    }

   protected:
    audio_block_t* receiveWritable(int index = 0) {
        if (index >= 0 && index < n_inputs_) {
            auto* b = queue_[index];
            queue_[index] = nullptr;
            return b;
        }
        return nullptr;
    }
    audio_block_t* receiveReadOnly(int index = 0) {
        return receiveWritable(index);
    }
    void release(audio_block_t*) { /* no-op */ }
    audio_block_t* allocate() {
        memset(&emergency_, 0, sizeof(emergency_));
        return &emergency_;
    }
    void transmit(audio_block_t* block, int = 0) {
        last_output_ = block;
    }

   private:
    int n_inputs_;
    audio_block_t** queue_;
    audio_block_t* last_output_ = nullptr;
    audio_block_t emergency_{};
};
