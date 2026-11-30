#include "draven/tensor.hpp"
#include <algorithm>
#include <cmath>

namespace draven {

QuantizedMatrix QuantizedMatrix::from_float(const std::vector<float>& values,
                                             std::size_t r, std::size_t c) {
    if (values.size() != r * c) throw std::invalid_argument("value count mismatch");
    QuantizedMatrix q;
    q.rows = r;
    q.cols = c;
    q.data.resize(r * c);
    q.scales.resize(r);
    for (std::size_t i = 0; i < r; ++i) {
        float max_abs = 0.0f;
        for (std::size_t j = 0; j < c; ++j)
            max_abs = std::max(max_abs, std::abs(values[i * c + j]));
        const float scale = max_abs / 127.0f;
        q.scales[i] = scale;
        for (std::size_t j = 0; j < c; ++j) {
            float v = scale > 0 ? values[i * c + j] / scale : 0.0f;
            q.data[i * c + j] = static_cast<int8_t>(
                std::max(-127, std::min(127, static_cast<int>(std::lround(v)))));
        }
    }
    return q;
}

std::vector<float> QuantizedMatrix::to_float() const {
    std::vector<float> out(rows * cols);
    for (std::size_t i = 0; i < rows; ++i)
        for (std::size_t j = 0; j < cols; ++j)
            out[i * cols + j] = static_cast<float>(data[i * cols + j]) * scales[i];
    return out;
}

std::vector<float> matvec(const QuantizedMatrix& w, const std::vector<float>& x) {
    if (x.size() != w.cols) throw std::invalid_argument("vector dimension mismatch");
    std::vector<float> y(w.rows, 0.0f);
    for (std::size_t i = 0; i < w.rows; ++i) {
        float acc = 0.0f;
        const std::size_t base = i * w.cols;
        for (std::size_t j = 0; j < w.cols; ++j)
            acc += static_cast<float>(w.data[base + j]) * x[j];
        y[i] = acc * w.scales[i];
    }
    return y;
}

std::vector<float> dequantize_q4(const std::vector<uint8_t>& payload, float scale) {
    std::vector<float> out;
    out.reserve(payload.size() * 2);
    for (uint8_t byte : payload) {
        int lo = static_cast<int>(byte & 0x0F) - 8;
        int hi = static_cast<int>((byte >> 4) & 0x0F) - 8;
        out.push_back(static_cast<float>(lo) * scale);
        out.push_back(static_cast<float>(hi) * scale);
    }
    return out;
}

} // namespace draven
