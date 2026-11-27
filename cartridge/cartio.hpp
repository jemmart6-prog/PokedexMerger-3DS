// Cartridge bridge based on TWLSaveTool (TuxSH), GPL-2.0-or-later.
// This is experimental 3DS hardware code; test with expendable carts first.
#pragma once
#include <3ds.h>
#include "TWLCard.h"
#include "dexmerge.hpp"
#include <cstdio>
#include <cstring>
#include <exception>
#include <string>
#include <sys/stat.h>

namespace cartio {
inline void noop_progress(u32, u32) {}

inline std::string card_error(const std::exception& ex) {
    return std::string("Cartridge error: ") + ex.what();
}

inline bool read(dexmerger::Bytes& bytes, std::string& code,
                 std::string& name, std::string& error) {
    try {
        TWLCard card;
        if (!card.isTWL()) { error = "Insert a Nintendo DS cartridge."; return false; }
        if (card.cardType() == NO_CHIP || card.saveSize() != 0x80000) {
            error = "This cartridge is not a supported 512 KiB save."; return false;
        }
        const TWLCard::Header h = card.cardHeader();
        code = h.gameCode;
        name = h.gameTitle;
        bytes.assign(0x80000, 0);
        card.backupSaveFile(bytes.data(), &noop_progress);
        return true;
    } catch (const std::exception& ex) {
        bytes.clear();
        error = card_error(ex);
        return false;
    }
}

// Only call after a fresh preview, while the intended Black 2 cart is inserted.
// Compares the entire current cartridge image to the preview snapshot before writing.
inline bool write(const dexmerger::Bytes& merged, const dexmerger::Bytes& expected,
                  const std::string& expected_code, bool keep_backup,
                  std::string& error) {
    if (merged.size() != 0x80000 || expected.size() != 0x80000) {
        error = "Invalid save length. Nothing written."; return false;
    }
    try {
        TWLCard card;
        if (!card.isTWL() || card.cardType() == NO_CHIP || card.saveSize() != 0x80000 ||
            card.cardHeader().gameCode != expected_code) {
            error = "Wrong cartridge inserted. Nothing written."; return false;
        }
        dexmerger::Bytes current(0x80000);
        card.backupSaveFile(current.data(), &noop_progress);
        if (current != expected) {
            error = "Cartridge changed since preview. Preview again."; return false;
        }

        // Preserve the original in a uniquely named SD file only if enabled.
        if (keep_backup) {
            if (mkdir("sdmc:/pokedexmerger", 0777) != 0) {
                struct stat st;
                if (stat("sdmc:/pokedexmerger", &st) || !S_ISDIR(st.st_mode)) {
                    error = "Cannot create backup folder. Nothing written."; return false;
                }
            }
            bool saved = false;
            for (unsigned i = 0; i < 100; ++i) {
                char filename[128];
                std::snprintf(filename, sizeof(filename),
                              "sdmc:/pokedexmerger/black2_cart_before_%02u.sav", i);
                struct stat st;
                if (stat(filename, &st) == 0) continue;
                FILE* f = std::fopen(filename, "wb");
                if (!f) { error = "Could not open backup. Nothing written."; return false; }
                const bool ok = std::fwrite(current.data(), 1, current.size(), f) == current.size();
                const bool closed = std::fclose(f) == 0;
                if (!ok || !closed) {
                    error = "Backup incomplete. Nothing written."; return false;
                }
                saved = true;
                break;
            }
            if (!saved) { error = "Backup slots full. Nothing written."; return false; }
        }

        // Cartridge flash writes are not atomic. A power loss here can damage the save.
        dexmerger::Bytes write_data = merged;
        card.restoreSaveFile(write_data.data(), &noop_progress);
        dexmerger::Bytes readback(0x80000);
        card.backupSaveFile(readback.data(), &noop_progress);
        if (readback != merged) {
            error = "WARNING: cartridge readback differs! Do not power off.";
            return false;
        }
        return true;
    } catch (const std::exception& ex) {
        error = std::string("Cartridge write may be incomplete: ") + ex.what();
        return false;
    }
}
} // namespace cartio
