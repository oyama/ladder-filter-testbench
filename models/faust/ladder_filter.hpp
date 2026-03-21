// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Hiroyuki OYAMA

#pragma once

// FAUST standard library ve.moogLadder — linear 4-pole TPT/ZDF ladder filter.
//
// Reference:
//   FAUST vaeffects.lib, ve.moogLadder — Dario Sanfilippo (MIT-style STK-4.3 license)
//
// Provenance:
//   The DSP core is the FAUST standard library function ve.moogLadder,
//   compiled from models/faust/ladder_filter.dsp with FAUST 2.83.1:
//     faust -lang cpp -cn FaustLadder -scn faust_interface -i \
//           ladder_filter.dsp -o generated/ladder_filter.cpp
//   The generated C++ is included verbatim below. This file provides the
//   minimal FAUST infrastructure types (faust_interface, UI, Meta) required
//   by the generated code, and wraps the resulting class in the testbench
//   LadderFilterModel interface.
//
//   This model is LINEAR — ve.moogLadder contains no saturation stages.
//
// Parameter mapping:
//   set_cutoff(hz)   → "cutoff" hslider, 20..20000 Hz
//                      converted in DSP to normFreq = (log10(hz/2) − 1) / 3
//   set_resonance(k) → benchmark k is first mapped to the Q parameter expected
//                      by ve.moogLadder:
//                        Q = k * (25 - 1/sqrt(2)) / 4 + 1/sqrt(2)
//
//                      This is not an empirical wrapper tweak. It is the
//                      inverse of the mapping used by the FAUST library itself:
//                        https://github.com/grame-cncm/faustlibraries
//                        vaeffects.lib, moogLadder(normFreq, Q, x):
//                          k = 4 * (Q - 1/sqrt(2)) / (25 - 1/sqrt(2))
//
//                      The same Q range is also documented in:
//                        https://faustlibraries.grame.fr/libs/vaeffects/#vemoogladder
//                      where Q spans 0.707...25 and feedback=4 is described as
//                      the self-oscillation threshold of the linear ladder.

#include <algorithm>
#include <cmath>
#include <string_view>

#ifndef FAUSTFLOAT
#define FAUSTFLOAT float
#endif

// ---------------------------------------------------------------------------
// Minimal FAUST infrastructure types required by the generated code.
// ---------------------------------------------------------------------------

struct Meta {
    virtual void declare(const char*, const char*) {}
    virtual ~Meta() = default;
};

struct UI {
    virtual void openVerticalBox(const char*)  {}
    virtual void closeBox()                    {}
    virtual void declare(FAUSTFLOAT*, const char*, const char*) {}
    virtual void addHorizontalSlider(const char*, FAUSTFLOAT*,
                                     FAUSTFLOAT, FAUSTFLOAT,
                                     FAUSTFLOAT, FAUSTFLOAT) {}
    virtual ~UI() = default;
};

class faust_interface {
public:
    virtual ~faust_interface() = default;
    virtual int  getNumInputs()                                       = 0;
    virtual int  getNumOutputs()                                      = 0;
    virtual void buildUserInterface(UI*)                              = 0;
    virtual void instanceClear()                                      = 0;
    virtual void init(int sample_rate)                                = 0;
    virtual void compute(int, FAUSTFLOAT**, FAUSTFLOAT**)            = 0;
    virtual int  getSampleRate()                                      = 0;
};

// ---------------------------------------------------------------------------
// FAUST-generated DSP class (verbatim output of faust -lang cpp).
// ---------------------------------------------------------------------------

#include "generated/ladder_filter.cpp"

// ---------------------------------------------------------------------------
// Testbench wrapper.
// ---------------------------------------------------------------------------

namespace faust {

class LadderFilter {
public:
    static constexpr float MAX_RESONANCE_K = 4.5f;

    explicit LadderFilter(float sampling_rate) {
        dsp_.init(static_cast<int>(sampling_rate));
        // Capture parameter pointers via the FAUST UI mechanism so that
        // set_cutoff / set_resonance can write directly into the hslider fields
        // that compute() reads at the start of each block.
        ParamUI ui;
        dsp_.buildUserInterface(&ui);
        cutoff_ptr_ = ui.cutoff_ptr;
        k_ptr_      = ui.k_ptr;
        set_cutoff(1000.0f);
        set_resonance(0.0f);
    }

    void clear() {
        dsp_.instanceClear();
    }

    void set_cutoff(float cutoff_hz) {
        if (cutoff_ptr_)
            *cutoff_ptr_ = std::clamp(cutoff_hz, 20.0f, 20000.0f);
    }

    void set_resonance(float resonance_k) {
        if (k_ptr_)
            *k_ptr_ = std::clamp(resonance_k, 0.0f, MAX_RESONANCE_K);
    }

    float process(float x) {
        FAUSTFLOAT in  = x;
        FAUSTFLOAT out = 0.0f;
        FAUSTFLOAT* ins[1]  = {&in};
        FAUSTFLOAT* outs[1] = {&out};
        dsp_.compute(1, ins, outs);
        return out;
    }

private:
    // Minimal UI that captures hslider zone pointers by label name.
    struct ParamUI : UI {
        FAUSTFLOAT* cutoff_ptr = nullptr;
        FAUSTFLOAT* k_ptr      = nullptr;

        void addHorizontalSlider(const char* label, FAUSTFLOAT* zone,
                                  FAUSTFLOAT, FAUSTFLOAT,
                                  FAUSTFLOAT, FAUSTFLOAT) override {
            if (std::string_view(label) == "cutoff") cutoff_ptr = zone;
            else if (std::string_view(label) == "k")  k_ptr      = zone;
        }
    };

    FaustLadder dsp_;
    FAUSTFLOAT* cutoff_ptr_ = nullptr;
    FAUSTFLOAT* k_ptr_      = nullptr;
};

}  // namespace faust
