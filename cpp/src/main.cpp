#include "draven/engine.hpp"
#include "draven/kv_cache.hpp"
#include "draven/tensor.hpp"
#include <cmath>
#include <iostream>
#include <string>
#include <vector>

static bool close(float a, float b, float eps = 1e-3f) { return std::fabs(a - b) < eps; }

int main(int argc, char** argv) {
    std::cout << "DRAVEN Inference Engine — real tensor / cache verification\n";

    // Real int8 quantization round-trip.
    std::vector<float> w = {0.1f, -0.4f, 0.7f, 0.2f, 1.2f, -0.9f};
    auto q = draven::QuantizedMatrix::from_float(w, 2, 3);
    auto back = q.to_float();
    float max_err = 0.0f;
    for (std::size_t i = 0; i < w.size(); ++i) max_err = std::max(max_err, std::fabs(w[i] - back[i]));
    std::cout << "quantization max error: " << max_err << "\n";
    if (max_err > 0.01f) return 1;

    // Real dequantized matvec.
    auto y = draven::matvec(q, {1.0f, 2.0f, 3.0f});
    std::cout << "quantized matvec: " << y[0] << ", " << y[1] << "\n";

    // Real KV cache behavior.
    draven::KVCache cache(4, 2);
    cache.append(0, {1, 0}, {0, 1});
    cache.append(1, {0, 1}, {1, 0});
    std::cout << "KV prefix reusable at pos 2: " << cache.reusable_prefix(2) << "\n";
    if (cache.reusable_prefix(2) != 2) return 2;
    cache.append(2, {1, 1}, {1, 1});
    cache.append(3, {1, 0}, {0, 1});
    cache.append(4, {0, 1}, {1, 0}); // evicts oldest
    std::cout << "KV size after eviction: " << cache.size() << "\n";
    if (cache.size() != 4) return 3;

    // Real attention and sampling.
    auto attended = draven::attention({1, 0}, {1, 0, 0, 1}, {1, 2, 3, 4}, 2, 2);
    std::cout << "attention output: " << attended[0] << ", " << attended[1] << "\n";
    auto probs = draven::softmax({1.0f, 2.0f, 3.0f});
    draven::apply_top_p(probs, 0.9f);
    std::cout << "top-p sampled token: " << draven::sample(probs, 42) << "\n";

    std::string model = argc > 1 ? argv[1] : "";
    draven::InferenceEngine engine(model);
    auto info = engine.info();
    std::cout << "llama backend compiled in: " << (info.llama_backend ? "yes" : "no") << "\n";
    std::cout << engine.generate("hello", 16, {}) << "\n";
    return 0;
}
