#pragma once

#include <concepts>

template <typename T>
concept LadderFilterModel =
    requires(T filter, float sampling_rate, float x) {
        { T(sampling_rate) } -> std::same_as<T>;
        { filter.clear() } -> std::same_as<void>;
        { filter.set_cutoff(x) } -> std::same_as<void>;
        { filter.set_resonance(x) } -> std::same_as<void>;
        { filter.process(x) } -> std::same_as<float>;
        // true  = model normalises by 2·VT internally (Huovilainen, D'Angelo)
        // false = model receives raw voltage; test harness applies 1/(2·VT)
        //         scaling when Config::vt_normalize is enabled
        requires std::same_as<const bool, decltype(T::VT_NORMALIZED)>;
    };
