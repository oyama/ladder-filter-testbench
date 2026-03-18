#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <memory>
#include <random>
#include <string>
#include <vector>

struct json_t;

namespace rack {

struct NVGcolor {
    unsigned char r = 0;
    unsigned char g = 0;
    unsigned char b = 0;
    unsigned char a = 255;
};

inline NVGcolor nvgRGB(int r, int g, int b) {
    return NVGcolor{
        static_cast<unsigned char>(r),
        static_cast<unsigned char>(g),
        static_cast<unsigned char>(b),
        255
    };
}

inline constexpr int NVG_ALIGN_RIGHT = 0;

inline void nvgFontFaceId(void*, int) {}
inline void nvgFontSize(void*, float) {}
inline void nvgTextLetterSpacing(void*, float) {}
inline void nvgTextAlign(void*, int) {}
inline void nvgBeginPath(void*) {}
inline void nvgRoundedRect(void*, float, float, float, float, float) {}
inline void nvgFillColor(void*, NVGcolor) {}
inline void nvgFill(void*) {}
inline void nvgText(void*, float, float, const char*, const char*) {}

struct Vec {
    float x = 0.0f;
    float y = 0.0f;

    Vec() = default;
    Vec(float x_, float y_) : x(x_), y(y_) {}
};

namespace math {
using Vec = rack::Vec;
}

inline Vec mm2px(Vec v) {
    return v;
}

struct Box {
    Vec size;
};

struct DrawArgs {
    void* vg = nullptr;
};

struct Widget {
    Box box;

    virtual ~Widget() = default;
    virtual void draw(const DrawArgs&) {}
    virtual void drawLayer(const DrawArgs&, int) {}
};

struct Font {
    int handle = 0;
};

struct Window {
    std::shared_ptr<Font> loadFont(const std::string&) {
        return std::make_shared<Font>();
    }
};

struct AppContext {
    Window* window = nullptr;
};

inline Window g_window;
inline AppContext g_app{&g_window};
inline AppContext* APP = &g_app;

struct Plugin {};
struct Model {};

namespace asset {
inline std::string plugin(Plugin*, const std::string& path) {
    return path;
}
inline std::string system(const std::string& path) {
    return path;
}
}  // namespace asset

namespace color {
inline constexpr NVGcolor BLACK_TRANSPARENT{0, 0, 0, 0};
}

inline constexpr NVGcolor SCHEME_YELLOW{255, 255, 0, 255};
inline constexpr NVGcolor SCHEME_RED{255, 0, 0, 255};
inline constexpr NVGcolor SCHEME_BLUE{0, 0, 255, 255};

namespace simd {

struct mask_4 {
    std::array<bool, 4> v{};
};

struct float_4 {
    std::array<float, 4> v{};

    float_4() = default;
    float_4(float value) {
        v.fill(value);
    }

    float& operator[](std::size_t i) {
        return v[i];
    }

    const float& operator[](std::size_t i) const {
        return v[i];
    }
};

inline float_4 operator+(const float_4& a, const float_4& b) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = a[i] + b[i];
    return out;
}

inline float_4 operator+(const float_4& a, float b) {
    return a + float_4(b);
}

inline float_4 operator+(float a, const float_4& b) {
    return float_4(a) + b;
}

inline float_4 operator-(const float_4& a, const float_4& b) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = a[i] - b[i];
    return out;
}

inline float_4 operator-(const float_4& a, float b) {
    return a - float_4(b);
}

inline float_4 operator-(float a, const float_4& b) {
    return float_4(a) - b;
}

inline float_4 operator*(const float_4& a, const float_4& b) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = a[i] * b[i];
    return out;
}

inline float_4 operator*(const float_4& a, float b) {
    return a * float_4(b);
}

inline float_4 operator*(float a, const float_4& b) {
    return float_4(a) * b;
}

inline float_4 operator/(const float_4& a, const float_4& b) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = a[i] / b[i];
    return out;
}

inline float_4 operator/(const float_4& a, float b) {
    return a / float_4(b);
}

inline float_4& operator+=(float_4& a, const float_4& b) {
    for (int i = 0; i < 4; ++i)
        a[i] += b[i];
    return a;
}

inline float_4& operator*=(float_4& a, const float_4& b) {
    for (int i = 0; i < 4; ++i)
        a[i] *= b[i];
    return a;
}

inline mask_4 operator>(const float_4& a, float b) {
    mask_4 out;
    for (int i = 0; i < 4; ++i)
        out.v[i] = a[i] > b;
    return out;
}

inline mask_4 operator>(const float_4& a, const float_4& b) {
    mask_4 out;
    for (int i = 0; i < 4; ++i)
        out.v[i] = a[i] > b[i];
    return out;
}

inline float_4 abs(const float_4& x) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = std::fabs(x[i]);
    return out;
}

inline float_4 clamp(const float_4& x, float lo, float hi) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = std::clamp(x[i], lo, hi);
    return out;
}

inline float_4 rcp(const float_4& x) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = 1.0f / x[i];
    return out;
}

inline float_4 rsqrt(const float_4& x) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = 1.0f / std::sqrt(x[i]);
    return out;
}

inline float_4 pow(const float_4& x, float exponent) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = std::pow(x[i], exponent);
    return out;
}

inline float_4 ifelse(const mask_4& cond, const float_4& yes, const float_4& no) {
    float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = cond.v[i] ? yes[i] : no[i];
    return out;
}

}  // namespace simd

namespace dsp {
inline constexpr float FREQ_C4 = 261.625565f;

inline float exp2_taylor5(float x) {
    return std::exp2(x);
}

inline simd::float_4 exp2_taylor5(const simd::float_4& x) {
    simd::float_4 out;
    for (int i = 0; i < 4; ++i)
        out[i] = std::exp2(x[i]);
    return out;
}
}  // namespace dsp

namespace random {
inline bool enable_uniform_noise = true;

inline float uniform() {
    if (!enable_uniform_noise)
        return 0.5f;
    static std::minstd_rand rng(0x5eedu);
    static std::uniform_real_distribution<float> dist(0.0f, 1.0f);
    return dist(rng);
}
}  // namespace random

struct Param {
    float value = 0.0f;

    float getValue() const {
        return value;
    }

    void setValue(float v) {
        value = v;
    }
};

struct Input {
    int channels = 0;
    std::vector<float> voltages;

    int getChannels() const {
        return channels;
    }

    void setVoltage(float value, int channel = 0) {
        if (channel >= static_cast<int>(voltages.size()))
            voltages.resize(static_cast<std::size_t>(channel + 1), 0.0f);
        voltages[static_cast<std::size_t>(channel)] = value;
    }

    template <typename T>
    T getVoltageSimd(int first_channel) const {
        return getPolyVoltageSimd<T>(first_channel);
    }

    template <typename T>
    T getPolyVoltageSimd(int first_channel) const {
        T out{};
        for (int i = 0; i < 4; ++i) {
            const int channel = first_channel + i;
            if (channel < channels && channel < static_cast<int>(voltages.size()))
                out[i] = voltages[static_cast<std::size_t>(channel)];
            else
                out[i] = 0.0f;
        }
        return out;
    }
};

struct Output {
    bool connected = true;
    int channels = 0;
    std::vector<float> voltages;

    bool isConnected() const {
        return connected;
    }

    template <typename T>
    void setVoltageSimd(const T& value, int first_channel) {
        const int needed = first_channel + 4;
        if (needed > static_cast<int>(voltages.size()))
            voltages.resize(static_cast<std::size_t>(needed), 0.0f);
        for (int i = 0; i < 4; ++i)
            voltages[static_cast<std::size_t>(first_channel + i)] = value[i];
    }

    void setChannels(int new_channels) {
        channels = new_channels;
        voltages.resize(static_cast<std::size_t>(new_channels), 0.0f);
    }

    float getVoltage(int channel = 0) const {
        if (channel >= static_cast<int>(voltages.size()))
            return 0.0f;
        return voltages[static_cast<std::size_t>(channel)];
    }
};

struct ProcessArgs {
    float sampleTime = 1.0f / 48000.0f;
};

struct Module {
    std::vector<Param> params;
    std::vector<Input> inputs;
    std::vector<Output> outputs;

    virtual ~Module() = default;
    virtual void onReset() {}
    virtual void process(const ProcessArgs&) {}
    virtual void paramsFromJson(json_t*) {}

    void config(int num_params, int num_inputs, int num_outputs) {
        params.resize(static_cast<std::size_t>(num_params));
        inputs.resize(static_cast<std::size_t>(num_inputs));
        outputs.resize(static_cast<std::size_t>(num_outputs));
    }

    void configParam(int param_id,
                     float,
                     float,
                     float default_value,
                     const char*,
                     const char* = "",
                     float = 0.0f,
                     float = 0.0f,
                     float = 0.0f) {
        params[static_cast<std::size_t>(param_id)].setValue(default_value);
    }

    void configInput(int, const char*) {}
    void configOutput(int, const char*) {}
    void configBypass(int, int) {}
};

struct ModuleWidget : Widget {
    void setModule(Module*) {}
    void setPanel(Widget*) {}
    void addChild(Widget*) {}
    void addParam(Widget*) {}
    void addInput(Widget*) {}
    void addOutput(Widget*) {}
};

namespace app {
struct SvgSwitch : Widget {
    bool momentary = false;
    void addFrame(std::shared_ptr<void>) {}
};
}  // namespace app

struct Svg {
    static std::shared_ptr<void> load(const std::string&) {
        return {};
    }
};

struct GrayModuleLightWidget : Widget {
    NVGcolor borderColor{};
    NVGcolor bgColor{};

    void addBaseColor(NVGcolor) {}
};

struct MenuItem : Widget {};
struct ThemedScrew : Widget {};
struct RoundHugeBlackKnob : Widget {};
struct RoundLargeBlackKnob : Widget {};
struct Trimpot : Widget {};
struct ThemedPJ301MPort : Widget {};

inline constexpr float RACK_GRID_WIDTH = 15.0f;
inline constexpr float RACK_GRID_HEIGHT = 380.0f;

inline Widget* createPanel(const std::string&, const std::string&) {
    return new Widget();
}

template <typename T, typename... Args>
T* createWidget(Args&&...) {
    return new T();
}

template <typename T, typename... Args>
T* createParamCentered(Args&&...) {
    return new T();
}

template <typename T, typename... Args>
T* createInputCentered(Args&&...) {
    return new T();
}

template <typename T, typename... Args>
T* createOutputCentered(Args&&...) {
    return new T();
}

template <typename TModule, typename TWidget>
Model* createModel(const char*) {
    return new Model();
}

}  // namespace rack
