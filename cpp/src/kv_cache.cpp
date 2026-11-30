#include "draven/kv_cache.hpp"
#include <algorithm>
#include <stdexcept>

namespace draven {

KVCache::KVCache(std::size_t max_tokens, std::size_t dim)
    : max_tokens_(max_tokens), dim_(dim) {
    keys_.reserve(max_tokens * dim);
    values_.reserve(max_tokens * dim);
    positions_.reserve(max_tokens);
}

void KVCache::append(std::size_t position, const std::vector<float>& key,
                     const std::vector<float>& value) {
    if (key.size() != dim_ || value.size() != dim_)
        throw std::invalid_argument("KV dimension mismatch");
    if (length_ >= max_tokens_) {
        // Evict oldest entry (true bounded behavior).
        std::copy(keys_.begin() + dim_, keys_.end(), keys_.begin());
        std::copy(values_.begin() + dim_, values_.end(), values_.begin());
        keys_.resize((max_tokens_ - 1) * dim_);
        values_.resize((max_tokens_ - 1) * dim_);
        positions_.erase(positions_.begin());
        --length_;
    }
    positions_.push_back(position);
    keys_.insert(keys_.end(), key.begin(), key.end());
    values_.insert(values_.end(), value.begin(), value.end());
    ++length_;
}

std::size_t KVCache::reusable_prefix(std::size_t position) const {
    // Cached positions must form a contiguous prefix from 0; a request
    // beginning at `position` can reuse all of them that precede it.
    std::size_t n = 0;
    while (n < length_ && positions_[n] == n) ++n;
    return std::min(n, position);
}

void KVCache::truncate(std::size_t length) {
    if (length >= length_) return;
    length_ = length;
    positions_.resize(length);
    keys_.resize(length * dim_);
    values_.resize(length * dim_);
}

void KVCache::clear() {
    length_ = 0;
    positions_.clear();
    keys_.clear();
    values_.clear();
}

} // namespace draven
