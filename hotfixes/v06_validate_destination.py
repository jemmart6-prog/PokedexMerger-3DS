#!/usr/bin/env python3
"""v0.6: validate the destination save family, not only Black 2."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def edit(relative, old, new):
    file = ROOT / relative
    text = file.read_text()
    if text.count(old) != 1:
        raise RuntimeError(f"{relative}: expected exactly one occurrence, got {text.count(old)}")
    file.write_text(text.replace(old, new, 1))

edit("core/savewrite.cpp",
     '#include "savewrite.hpp"',
     '#include "savewrite.hpp"\n#include "compat.hpp"')
edit("core/savewrite.cpp",
     '''    std::string error;
    if (!validate_black2(original, error) || !validate_black2(merged, error)) {
        status.message = "Invalid save checksum. Nothing written.";
        return status;
    }''',
     '''    // Validate the actual selected destination format instead of assuming
    // every merge must target Black 2 (the v0.5 write-layer regression).
    const SaveFamily original_family = detect_save(original);
    if (original_family == SaveFamily::Unknown) {
        status.message = "Original save format/checksum invalid. Nothing written.";
        return status;
    }
    if (detect_save(merged) != original_family) {
        status.message = "Merged save format/checksum invalid. Nothing written.";
        return status;
    }''')
edit("core/savewrite.cpp",
     '!validate_black2(verify, error)',
     'detect_save(verify) != original_family')
edit("source/main.cpp",
     'Keep the game closed while saving.',
     'Do not power off or remove SD card.')
edit("source/main.cpp",
     'POKEDEX MERGER  v0.5',
     'POKEDEX MERGER  v0.6')
edit("core/savewrite.hpp",
     "Keep the source game closed and don't remove the SD card during writes.",
     "Do not power off the console or remove the SD card during writes.")
edit("Makefile",
     'core/dexmerge.cpp core/savewrite.cpp tests/test_savewrite.cpp -o /tmp/test_pokedex_savewrite',
     'core/dexmerge.cpp core/compat.cpp core/savewrite.cpp tests/test_savewrite.cpp -o /tmp/test_pokedex_savewrite')

p = ROOT / "tests/test_savewrite.cpp"
s = p.read_text()
s = s.replace('#include "savewrite.hpp"', '#include "savewrite.hpp"\n#include "compat.hpp"', 1)
needle = 'static void write_file('
if s.count(needle) != 1:
    raise RuntimeError("Unexpected savewrite test structure")
helpers = """
static void u32(Bytes& d, std::size_t i, std::uint32_t v) {
    for (int k=0;k<4;++k) d[i+k] = static_cast<std::uint8_t>(v >> (8*k));
}
static Bytes valid_g4(SaveFamily f, int species) {
    Bytes b(0x80000, 0);
    const std::size_t len = f==SaveFamily::Platinum ? 0xCF2C :
        f==SaveFamily::HeartGoldSoulSilver ? 0xF628 : 0xC100;
    const std::size_t dex = f==SaveFamily::Platinum ? 0x1328 :
        f==SaveFamily::HeartGoldSoulSilver ? 0x12B8 : 0x12DC;
    const std::size_t base=0x40000;
    const int bit=species-1;
    b[base+dex+4+bit/8] |= 1u << (bit%8);
    b[base+dex+4+0x40+bit/8] |= 1u << (bit%8);
    u32(b,base+len-12,static_cast<std::uint32_t>(len));
    u32(b,base+len-8,0x20060623);
    u16(b,base+len-2,crc16_ccitt(b.data()+base,
        len-(f==SaveFamily::HeartGoldSoulSilver ? 0x10:0x14)));
    assert(detect_save(b)==f);
    return b;
}
static Bytes valid_bw(int species) {
    Bytes b(0x80000, 0);
    const int bit=species-1;
    b[0x21600+0x08+bit/8] |= 1u << (bit%8);
    b[0x21600+0x5C+bit/8] |= 1u << (bit%8);
    const auto crc=crc16_ccitt(b.data()+0x21600,0x4D4);
    u16(b,0x21AD6,crc);u16(b,0x23F6E,crc);
    u16(b,0x23F9A,crc16_ccitt(b.data()+0x23F00,0x8C));
    assert(detect_save(b)==SaveFamily::BlackWhite);
    return b;
}
"""
s = s.replace(needle, helpers+needle,1)
needle = '    std::cout << "Same-path save replacement'
if s.count(needle) != 1:
    raise RuntimeError("Unexpected test insertion point")
regression = """
    // v0.5 regression: other game families must save as their OWN format.
    for(const SaveFamily family: {SaveFamily::DiamondPearl, SaveFamily::Platinum,
                                  SaveFamily::HeartGoldSoulSilver,
                                  SaveFamily::BlackWhite, SaveFamily::Black2White2}) {
        Bytes target=family==SaveFamily::Black2White2 ? valid_b2() :
                     family==SaveFamily::BlackWhite ? valid_bw(25) : valid_g4(family,25);
        Bytes source=family==SaveFamily::Black2White2 || family==SaveFamily::BlackWhite ?
                     valid_bw(201) : valid_g4(SaveFamily::HeartGoldSoulSilver,201);
        auto combined=merge_compatible(source,target);
        assert(combined.ok && detect_save(combined.output)==family);
        write_file(f,target);
        const auto result=replace_target(f,target,combined.output,false);
        assert(result.ok && read_file(f)==combined.output);
        assert(detect_save(read_file(f))==family);
        std::remove(f.c_str());
    }
    Bytes platinum=valid_g4(SaveFamily::Platinum,25);
    write_file(f,platinum);
    // Never turn a Platinum file into Black 2 or accept a bad checksum.
    assert(!replace_target(f,platinum,valid_b2(),false).ok);
    auto invalid=platinum;
    invalid[0x40000+0x1328+4] ^= 1;
    assert(!replace_target(f,platinum,invalid,false).ok);
    assert(read_file(f)==platinum);
    std::remove(f.c_str());
"""
s = s.replace(needle,regression+needle,1)
p.write_text(s)
readme = ROOT/"README.md"
readme.write_text(readme.read_text()+"""

## v0.6 correction
The v0.5 writer wrongly validated all destinations as Black 2. The corrected
writer uses detected destination format for both pre-write and post-write
validation, so HeartGold -> Platinum and other same-generation merges can
be saved. The warning now says not to power off/remove the SD card during
file writes. Regression tests cover each supported Gen 4/5 destination.
""")
print("v0.6 hotfix and regression suite applied.")
