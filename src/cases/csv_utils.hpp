#pragma once
// SPDX-License-Identifier: MIT

#include <filesystem>
#include <fstream>
#include <stdexcept>

// Close the stream and fail loudly if any write, or the close itself, failed.
// Without this a short write (e.g. a full disk) would still exit 0.
inline void finish_csv(std::ofstream& ofs, const std::filesystem::path& path) {
    ofs.close();
    if (ofs.fail()) {
        throw std::runtime_error("Failed while writing CSV: " + path.string());
    }
}
