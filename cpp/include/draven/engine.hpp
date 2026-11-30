#pragma once
#include <cstddef>
#include <string>
#include <vector>

namespace draven {

struct SamplingOptions {
    float temperature = 0.8f;
    float top_p = 0.9f;
    unsigned seed = 42;
};

// Numerically stable softmax over logits.
std::vector<float> softmax(const std::vector<float>& logits, float temperature = 1.0f);

// Apply nucleus (top-p) filtering, zeroing tokens outside the cumulative mass.
void apply_top_p(std::vector<float>& probs, float top_p);

// Deterministic sampler — real, reproducible token selection.
std::size_t sample(const std::vector<float>& probs, unsigned seed);

// Single-head scaled dot-product attention: q,k,v [seq][dim] flattened.
std::vector<float> attention(const std::vector<float>& q,
                             const std::vector<float>& k,
                             const std::vector<float>& v,
                             std::size_t seq, std::size_t dim);

struct EngineInfo {
    bool llama_backend = false;
    std::string model_path;
    std::string description;
};

class InferenceEngine {
public:
    explicit InferenceEngine(std::string model_path);
    ~InferenceEngine();
    EngineInfo info() const;
    bool load();
    // Stream real tokens through the llama.cpp C API when built with it.
    // Otherwise returns an explicit error — never fabricated output.
    std::string generate(const std::string& prompt, std::size_t max_tokens,
                         const SamplingOptions& options);

private:
    struct Impl;
    Impl* impl_;
};

} // namespace draven
