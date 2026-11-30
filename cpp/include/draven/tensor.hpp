#pragma once
#include <cstdint>
#include <cstddef>
#include <vector>
#include <stdexcept>

namespace draven {

// int8 symmetric quantization with per-row scale.
struct QuantizedMatrix {
    std::size_t rows = 0;
    std::size_t cols = 0;
    std::vector<int8_t> data;
    std::vector<float> scales;

    static QuantizedMatrix from_float(const std::vector<float>& values,
                                      std::size_t r, std::size_t c);
    std::vector<float> to_float() const;
};

// Genuine quantized matrix-vector product: x [cols] -> y [rows].
std::vector<float> matvec(const QuantizedMatrix& w, const std::vector<float>& x);

// Dequantize a q4_k-style nibble payload (two 4-bit weights per byte).
// Returns signed values in [-8, 7] scaled by `scale`.
std::vector<float> dequantize_q4(const std::vector<uint8_t>& payload, float scale);

} // namespace draven
