#pragma once

#include <memory>

namespace vcvrack {

class LadderFilter {
public:
    explicit LadderFilter(float sampling_rate);
    ~LadderFilter();

    LadderFilter(const LadderFilter&) = delete;
    LadderFilter& operator=(const LadderFilter&) = delete;
    LadderFilter(LadderFilter&&) noexcept;
    LadderFilter& operator=(LadderFilter&&) noexcept;

    void clear();
    void set_cutoff(float cutoff_hz);
    void set_resonance(float resonance_k);
    float process(float x);

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

}  // namespace vcvrack
