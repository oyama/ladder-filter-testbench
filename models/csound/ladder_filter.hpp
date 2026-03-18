// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA
//
// Wrapper around Csound's built-in `moogladder` opcode.
//
// The DSP implementation itself comes from the bundled Csound submodule; this
// file only adapts that opcode to the testbench LadderFilter API.
//
// References:
// - Csound manual, `moogladder` opcode:
//   https://csound.com/docs/manual/moogladder.html
// - Csound source tree in this repository:
//   models/csound/lib/Csound/Opcodes/newfils.c
//   models/csound/lib/Csound/Opcodes/newfils.h

#pragma once

#include <cmath>
#include <memory>
#include <stdexcept>
#include <string>

#include "csound.h"

namespace csound_model {

// Minimal orchestra for wrapping Csound's built-in moogladder opcode.
inline constexpr const char* ORCHESTRA_TEMPLATE =
    "sr = {SR}\n"
    "ksmps = 1\n"
    "nchnls = 1\n"
    "nchnls_i = 1\n"
    "0dbfs = 1\n"
    "gkcutoff chnexport \"cutoff_hz\", 3\n"
    "gkres chnexport \"resonance_k\", 3\n"
    "instr 1\n"
    "  ain inch 1\n"
    "  aout moogladder ain, gkcutoff, gkres\n"
    "  out aout\n"
    "endin\n";

class LadderFilter {
public:
#ifndef CSOUND_MOOGLADDER_INPUT_DRIVE
// Match the external testbench signal scale to the opcode's tanh knee.
#define CSOUND_MOOGLADDER_INPUT_DRIVE (1.22070315f / (2.0f * 0.026f))
#endif
    static constexpr float INPUT_DRIVE = static_cast<float>(CSOUND_MOOGLADDER_INPUT_DRIVE);
    static constexpr float OUTPUT_TRIM = 1.0f / INPUT_DRIVE;

    explicit LadderFilter(float sampling_rate)
        : sampling_rate_(sampling_rate) {
        create_engine();
        init_performance();
    }

    LadderFilter(const LadderFilter&) = delete;
    LadderFilter& operator=(const LadderFilter&) = delete;

    LadderFilter(LadderFilter&&) = delete;
    LadderFilter& operator=(LadderFilter&&) = delete;

    ~LadderFilter() {
        reset_engine();
    }

    void clear() {
        // Reset only the running instrument state; keep the Csound engine hot.
        stop_active_instrument();
        zero_io_buffers();
    }

    void set_cutoff(float cutoff_hz) {
        cutoff_hz_ = cutoff_hz;
        update_control_channel("cutoff_hz", cutoff_hz_);
    }

    void set_resonance(float resonance_k) {
        resonance_k_ = resonance_k / 4.0f;
        update_control_channel("resonance_k", resonance_k_);
    }

    float process(float x) {
        ensure_instrument_started();

        MYFLT* spin = csoundGetSpin(csound_.get());
        spin[0]     = static_cast<MYFLT>(x * INPUT_DRIVE);

        const int status = csoundPerformKsmps(csound_.get());
        if (status != 0) {
            throw std::runtime_error("csoundPerformKsmps failed");
        }

        const MYFLT* spout = csoundGetSpout(csound_.get());
        return static_cast<float>(spout[0]) * OUTPUT_TRIM;
    }

private:
    struct CsoundDeleter {
        void operator()(CSOUND* csound) const {
            if (csound != nullptr) {
                csoundDestroy(csound);
            }
        }
    };

    static void discard_messages(CSOUND*, int32_t, const char*) {
    }

    float sampling_rate_ = 48000.0f;
    float cutoff_hz_     = 1000.0f;
    float resonance_k_   = 0.0f;
    bool  instrument_started_ = false;

    std::unique_ptr<CSOUND, CsoundDeleter> csound_;

    static std::string make_orchestra(float sampling_rate) {
        std::string orc = ORCHESTRA_TEMPLATE;
        const std::string sampling_rate_text = std::to_string(std::lround(sampling_rate));
        const std::string placeholder = "{SR}";
        const std::size_t pos = orc.find(placeholder);
        if (pos == std::string::npos) {
            throw std::runtime_error("ORCHESTRA_TEMPLATE is missing {SR} placeholder");
        }
        orc.replace(pos, placeholder.size(), sampling_rate_text);
        return orc;
    }

    void create_engine() {
        csound_.reset(csoundCreate(nullptr));
        if (csound_ == nullptr) {
            throw std::runtime_error("csoundCreate failed");
        }
    }

    void init_performance() {
        csoundSetMessageStringCallback(csound_.get(), &discard_messages);

        set_option("--logfile=NULL");
        set_option("-m0");
        set_option("-n");
        set_option("--sample-accurate");
        set_option("--nchnls=1");
        set_option("--nchnls_i=1");

        const std::string orc = make_orchestra(sampling_rate_);
        if (csoundCompileOrc(csound_.get(), orc.c_str()) != 0) {
            throw std::runtime_error("csoundCompileOrc failed");
        }
        if (csoundStart(csound_.get()) != 0) {
            throw std::runtime_error("csoundStart failed");
        }
        instrument_started_ = false;
        update_control_channel("cutoff_hz", cutoff_hz_);
        update_control_channel("resonance_k", resonance_k_);
    }

    void reset_engine() {
        csound_.reset();
    }

    void stop_active_instrument() {
        if (!instrument_started_) {
            return;
        }

        // In Csound score semantics, negative p1 turns off an indefinite note.
        MYFLT pfields[] = {MYFLT{-1.0}, MYFLT{0.0}, MYFLT{0.0}};
        if (csoundScoreEvent(csound_.get(), 'i', pfields, 3) != 0) {
            throw std::runtime_error("csoundScoreEvent failed while stopping instrument");
        }
        zero_io_buffers();

        const int status = csoundPerformKsmps(csound_.get());
        if (status != 0) {
            throw std::runtime_error("csoundPerformKsmps failed while stopping instrument");
        }

        instrument_started_ = false;
    }

    void ensure_instrument_started() {
        if (instrument_started_) {
            return;
        }

        update_control_channel("cutoff_hz", cutoff_hz_);
        update_control_channel("resonance_k", resonance_k_);

        // Keep one indefinite instrument alive and move parameters via channels.
        MYFLT pfields[] = {MYFLT{1.0}, MYFLT{0.0}, MYFLT{-1.0}};
        if (csoundScoreEvent(csound_.get(), 'i', pfields, 3) != 0) {
            throw std::runtime_error("csoundScoreEvent failed while starting instrument");
        }
        instrument_started_ = true;
    }

    void zero_io_buffers() {
        if (MYFLT* spin = csoundGetSpin(csound_.get())) {
            spin[0] = MYFLT{0};
        }
        if (MYFLT* spout = csoundGetSpout(csound_.get())) {
            spout[0] = MYFLT{0};
        }
    }

    void set_option(const char* option) {
        if (csoundSetOption(csound_.get(), option) != 0) {
            throw std::runtime_error(std::string("csoundSetOption failed: ") + option);
        }
    }

    void update_control_channel(const char* name, float value) {
        csoundSetControlChannel(csound_.get(), name, static_cast<MYFLT>(value));
    }

};

}  // namespace csound_model
