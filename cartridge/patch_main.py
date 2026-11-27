from pathlib import Path
p = Path('source/main.cpp')
s = p.read_text()

def replace(needle, replacement):
    global s
    n = s.count(needle)
    if n != 1:
        raise RuntimeError(f'expected one occurrence, found {n}: {needle[:100]!r}')
    s = s.replace(needle, replacement, 1)

replace('#include "savewrite.hpp"', '#include "savewrite.hpp"\n#include "cartio.hpp"')
replace('bool keep_backup = false;', '''bool source_is_cart = false, target_is_cart = false;
std::string target_card_code;
bool keep_backup = false;''')
replace('POKEDEX MERGER  v0.3', 'POKEDEX MERGER  v0.4')
replace('line(19, "TAP a location to open it");', 'line(19, "[L]  Use inserted DS cartridge", GREEN);\n        line(21, "Tap a location or press L");')
replace('if (role == Role::Source) source_path = path;\n    else target_path = path;', '''if (role == Role::Source) { source_path = path; source_is_cart = false; }
    else { target_path = path; target_is_cart = false; }''')
replace('void preview_merge() {', '''void choose_inserted_cartridge() {
    Bytes buffer;
    std::string code, title, error;
    if (!cartio::read(buffer, code, title, error)) {
        status = error;
        screen = Screen::Main;
        return;
    }
    if (role == Role::Source) {
        if (!validate_platinum(buffer, error) && !validate_black(buffer, error)) {
            status = "Cartridge isn't supported Platinum or Black.";
            screen = Screen::Main;
            return;
        }
        source_bytes.swap(buffer); // Source remains cached while cartridges are swapped.
        source_is_cart = true;
        source_path = "CARTRIDGE: " + title;
    } else {
        if (!validate_black2(buffer, error)) {
            status = "Target cartridge must be Black 2/White 2.";
            screen = Screen::Main;
            return;
        }
        target_card_code = code;
        target_is_cart = true;
        target_path = "CARTRIDGE: " + title;
    }
    status = "Cartridge selected. Preview with X.";
    analyzed = false;
    screen = Screen::Main;
}
bool load_current_target(Bytes& bytes) {
    if (!target_is_cart) return read_save(target_path, bytes);
    std::string code, title, error;
    if (!cartio::read(bytes, code, title, error)) { status = error; return false; }
    if (code != target_card_code) {
        status = "Wrong target cartridge. Insert original Black 2.";
        return false;
    }
    return true;
}
void preview_merge() {''')
replace('} else if (source_path == target_path) {', '} else if (!source_is_cart && !target_is_cart && source_path == target_path) {')
replace('} else if (!read_save(source_path, source_bytes)) {', '} else if (!source_is_cart && !read_save(source_path, source_bytes)) {')
replace('} else if (!read_save(target_path, target_bytes)) {\n        status = "Target must be a raw 512 KiB save.";', '''} else if (!load_current_target(target_bytes)) {
        if (!target_is_cart) status = "Target must be a raw 512 KiB save.";''')
replace('''    Bytes src_now, dest_now;
    if (!read_save(source_path, src_now) || src_now != source_bytes ||
        !read_save(target_path, dest_now) || dest_now != target_bytes) {
        status = "Files changed since preview. Preview again.";
        analyzed = false;
    } else {
        WriteStatus result = replace_target(target_path, target_bytes, preview.output, keep_backup);
        status = result.message;
        analyzed = false;
    }''', '''    Bytes src_now, dest_now;
    if (source_is_cart) src_now = source_bytes;
    else if (!read_save(source_path, src_now)) src_now.clear();
    if (!load_current_target(dest_now) || src_now != source_bytes ||
        dest_now != target_bytes) {
        status = "Target/source changed since preview. Preview again.";
        analyzed = false;
    } else if (target_is_cart) {
        std::string error;
        if (cartio::write(preview.output, target_bytes, target_card_code,
                          keep_backup, error)) {
            status = "Cartridge updated and verified!";
        } else status = error;
        analyzed = false;
    } else {
        WriteStatus result = replace_target(target_path, target_bytes, preview.output, keep_backup);
        status = result.message;
        analyzed = false;
    }''')
replace('void choose_quick_location(u32 button) {\n    if (button & KEY_A)', 'void choose_quick_location(u32 button) {\n    if (button & KEY_L) choose_inserted_cartridge();\n    else if (button & KEY_A)')
replace('else if (y >= 120 && y < 152) down |= KEY_Y;\n        else if (y >= 192)', 'else if (y >= 120 && y < 152) down |= KEY_Y;\n        else if (y >= 152 && y < 192) down |= KEY_L;\n        else if (y >= 192)')
replace('int main() {\n    gfxInitDefault();', 'int main() {\n    pxiDevInit();\n    gfxInitDefault();')
replace('(KEY_A | KEY_B | KEY_X | KEY_Y | KEY_SELECT)) {', '(KEY_A | KEY_B | KEY_X | KEY_Y | KEY_SELECT | KEY_L)) {')
replace('    gfxExit();\n    return 0;', '    gfxExit();\n    pxiDevExit();\n    return 0;')
replace('line(20, "Keep the game closed while saving.");', 'line(20, target_is_cart ? "Cartridge write is not atomic!" :\n                                "Keep the game closed while saving.", RED);')
p.write_text(s)
