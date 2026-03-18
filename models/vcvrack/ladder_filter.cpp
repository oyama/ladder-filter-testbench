#include "ladder_filter.hpp"

#include <algorithm>
#include <cmath>
#include <memory>
#include <stdexcept>

#include "../../lib/VCVRack-Fundamental/src/VCF.cpp"

Plugin* pluginInstance = nullptr;

namespace vcvrack {

struct LadderFilter::Impl {
    explicit Impl(float sr) : sampling_rate(sr) {
        random::enable_uniform_noise = false;
        module.outputs[VCF::LPF_OUTPUT].connected = true;
        module.outputs[VCF::HPF_OUTPUT].connected = false;
        module.inputs[VCF::IN_INPUT].channels = 1;
        module.onReset();
    }

    float sampling_rate = 48000.0f;
    ProcessArgs args{1.0f / 48000.0f};
    VCF module;
};

namespace {

// BJT thermal voltage — identical to SPICE reference (.param VT=0.026)
constexpr float kVT    = 0.026f;
constexpr float kTwoVT = 2.0f * kVT;  // 0.052 V
// VCV Rack VCF is designed for ±5 V signals (it divides input by 5 V
// internally and multiplies output by 5 V).  The testbench operates in the
// BJT thermal-voltage domain where 2*VT = 0.052 V is the saturation scale.
// Scale testbench voltages into VCV Rack's domain so that the softclip
// saturator operates at the same normalised drive level as the SPICE BJT:
//   2*VT  ↔  ±5 V   →   gain = 5 / (2*VT) ≈ 96.15
constexpr float kVcvrackInputGain  = 5.0f / kTwoVT;   // ≈ 96.15
constexpr float kVcvrackOutputGain = kTwoVT / 5.0f;   // ≈ 0.0104
//
// NOTE — ADAA1 phase delay:
// Each of the 5 SoftclipADAA1 elements introduces a T/2 group delay
// (the averaging formula is a half-sample FIR).  In the feedback loop
// this accumulates to 2.5-sample delay, causing the resonance peak to
// shift downward at high fc/fs ratios:
//   48 kHz, fc=3.5 kHz  →  ~66° phase error  (audible cutoff shift)
//   96 kHz              →  ~33°
//   192 kHz (4× OS)     →  ~17°
//   384 kHz (8× OS)     →   ~8°  (negligible)
// Use --sampling-rate 192000 or higher for accurate high-frequency results.

float cutoff_hz_to_log_pot_param(float cutoff_hz) {
    constexpr float min_freq = 8.0f;
    constexpr float max_freq = 22000.0f;
    cutoff_hz = std::clamp(cutoff_hz, min_freq, max_freq);
    // VCV Rack Fundamental VCF uses a log-frequency knob:
    //   freq = FREQ_C4 * 2^(10 * param - 5)
    // so the wrapper must map the testbench's Hz-domain cutoff request back
    // into the module's potentiometer domain before calling process().
    return (std::log2(cutoff_hz / dsp::FREQ_C4) + 5.0f) / 10.0f;
}

float resonance_to_param(float resonance_k) {
    // VCV Rack Fundamental exposes resonance as a 0..1 knob position.
    // The DSP core maps that control nonlinearly:
    //   frame.resonance = pow(param, 2) * 10
    // Invert the quadratic so that frame.resonance == resonance_k linearly:
    //   param = sqrt(resonance_k / 10)
    // This ensures self-oscillation onset (frame.resonance ≈ 4) lines up with
    // the testbench convention of k ≈ 4 for self-oscillation.
    return std::sqrt(std::clamp(resonance_k, 0.0f, 10.0f) / 10.0f);
}

}  // namespace

LadderFilter::LadderFilter(float sampling_rate)
    : impl_(std::make_unique<Impl>(sampling_rate)) {
    impl_->args.sampleTime = 1.0f / sampling_rate;
    clear();
    set_cutoff(1000.0f);
    set_resonance(0.0f);
}

LadderFilter::~LadderFilter() = default;
LadderFilter::LadderFilter(LadderFilter&&) noexcept = default;
LadderFilter& LadderFilter::operator=(LadderFilter&&) noexcept = default;

void LadderFilter::clear() {
    impl_->module.onReset();
    impl_->module.inputs[VCF::IN_INPUT].setVoltage(0.0f);
    impl_->module.outputs[VCF::LPF_OUTPUT].setChannels(1);
}

void LadderFilter::set_cutoff(float cutoff_hz) {
    impl_->module.params[VCF::FREQ_PARAM].setValue(cutoff_hz_to_log_pot_param(cutoff_hz));
    impl_->module.params[VCF::FREQ_CV_PARAM].setValue(0.0f);
}

void LadderFilter::set_resonance(float resonance_k) {
    impl_->module.params[VCF::RES_PARAM].setValue(resonance_to_param(resonance_k));
    impl_->module.params[VCF::RES_CV_PARAM].setValue(0.0f);
}

float LadderFilter::process(float x) {
    impl_->module.inputs[VCF::IN_INPUT].channels = 1;
    impl_->module.inputs[VCF::IN_INPUT].setVoltage(x * kVcvrackInputGain);
    impl_->module.process(impl_->args);
    return impl_->module.outputs[VCF::LPF_OUTPUT].getVoltage() * kVcvrackOutputGain;
}

}  // namespace vcvrack
