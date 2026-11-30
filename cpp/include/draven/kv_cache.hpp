#pragma once
#include <cstddef>
#include <vector>

namespace draven {

// Real bounded KV cache with sequence positions and reuse prefix tracking.
class KVCache {
public:
    explicit KVCache(std::size_t max_tokens, std::size_t dim);

    void append(std::size_t position, const std::vector<float>& key,
                const std::vector<float>& value);
    // Return the longest prefix that can be reused for the given position.
    std::size_t reusable_prefix(std::size_t position) const;
    void truncate(std::size_t length);
    void clear();

    std::size_t size() const { return length_; }
    std::size_t capacity() const { return max_tokens_; }
    const std::vector<float>& keys() const { return keys_; }
    const std::vector<float>& values() const { return values_; }

private:
    std::size_t max_tokens_;
    std::size_t dim_;
    std::size_t length_ = 0;
    std::vector<std::size_t> positions_;
    std::vector<float> keys_;
    std::vector<float> values_;
};

} // namespace draven
