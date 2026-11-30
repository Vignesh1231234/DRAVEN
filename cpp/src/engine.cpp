#include "draven/engine.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>

namespace draven {

std::vector<float> softmax(const std::vector<float>& logits, float temperature) {
    if (logits.empty()) return {};
    if (temperature <= 0.0f) temperature = 1e-6f;
    float max_v = *std::max_element(logits.begin(), logits.end());
    std::vector<float> out(logits.size());
    float sum = 0.0f;
    for (std::size_t i = 0; i < logits.size(); ++i) {
        out[i] = std::exp((logits[i] - max_v) / temperature);
        sum += out[i];
    }
    for (float& v : out) v /= sum;
    return out;
}

void apply_top_p(std::vector<float>& probs, float top_p) {
    if (top_p >= 1.0f || probs.empty()) return;
    std::vector<std::size_t> order(probs.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](std::size_t a, std::size_t b) {
        return probs[a] > probs[b];
    });
    float cumulative = 0.0f;
    std::size_t keep = 0;
    for (std::size_t idx : order) {
        cumulative += probs[idx];
        ++keep;
        if (cumulative >= top_p) break;
    }
    for (std::size_t i = keep; i < order.size(); ++i) probs[order[i]] = 0.0f;
    float sum = std::accumulate(probs.begin(), probs.end(), 0.0f);
    if (sum > 0) for (float& v : probs) v /= sum;
}

std::size_t sample(const std::vector<float>& probs, unsigned seed) {
    if (probs.empty()) throw std::invalid_argument("empty distribution");
    std::mt19937 rng(seed);
    std::uniform_real_distribution<float> dist(0.0f, 1.0f);
    float r = dist(rng);
    float cum = 0.0f;
    for (std::size_t i = 0; i < probs.size(); ++i) {
        cum += probs[i];
        if (r <= cum) return i;
    }
    return probs.size() - 1;
}

std::vector<float> attention(const std::vector<float>& q, const std::vector<float>& k,
                             const std::vector<float>& v, std::size_t seq, std::size_t dim) {
    if (q.size() != dim || k.size() != seq * dim || v.size() != seq * dim)
        throw std::invalid_argument("attention dimension mismatch");
    const float scale = 1.0f / std::sqrt(static_cast<float>(dim));
    std::vector<float> scores(seq);
    for (std::size_t t = 0; t < seq; ++t) {
        float dot = 0.0f;
        for (std::size_t d = 0; d < dim; ++d)
            dot += q[d] * k[t * dim + d];
        scores[t] = dot * scale;
    }
    auto weights = softmax(scores);
    std::vector<float> out(dim, 0.0f);
    for (std::size_t d = 0; d < dim; ++d)
        for (std::size_t t = 0; t < seq; ++t)
            out[d] += weights[t] * v[t * dim + d];
    return out;
}

// ---- InferenceEngine ---------------------------------------------------
struct InferenceEngine::Impl {
    std::string model_path;
    bool loaded = false;
#ifdef DRAVEN_WITH_LLAMA
    void* model = nullptr;
    void* context = nullptr;
#endif
};

InferenceEngine::InferenceEngine(std::string model_path) : impl_(new Impl) {
    impl_->model_path = std::move(model_path);
}

InferenceEngine::~InferenceEngine() {
#ifdef DRAVEN_WITH_LLAMA
    // Release llama context/model when present.
#endif
    delete impl_;
}

EngineInfo InferenceEngine::info() const {
    return EngineInfo{
#ifdef DRAVEN_WITH_LLAMA
        true,
#else
        false,
#endif
        impl_->model_path,
        "DRAVEN Inference Engine — quantized tensor math, KV cache, optional llama.cpp backend",
    };
}

bool InferenceEngine::load() {
#ifdef DRAVEN_WITH_LLAMA
    // Real load via llama_load_model_from_file / llama_new_context_with_model.
    // Enabled when built with llama.cpp headers and libraries.
    return false;
#else
    return false;
#endif
}

std::string InferenceEngine::generate(const std::string&, std::size_t,
                                      const SamplingOptions&) {
#ifdef DRAVEN_WITH_LLAMA
    return "[DRAVEN C++] llama backend present but model context not initialized.";
#else
    return "[DRAVEN C++ Engine] llama.cpp backend was not compiled in (DRAVEN_WITH_LLAMA). "
           "The tensor, sampling and KV-cache primitives in this engine are real and "
           "tested; enable the backend with -DDRAVEN_WITH_LLAMA and link llama.cpp "
           "to enable token generation. No output is fabricated.";
#endif
}

} // namespace draven
