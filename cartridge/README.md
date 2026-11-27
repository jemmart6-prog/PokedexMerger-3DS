# Experimental direct DS cartridge mode (v0.4 prototype)

This branch adds physical NDS cartridge read/write support to the existing 3DS Pokédex Merger. It uses TWLSaveTool's SPI implementation by TuxSH under GPL-2.0-or-later; the upstream source and license are included in `cartridge/upstream`.

## Intended workflow
1. Open **Choose Source**, then **L: Use inserted DS cartridge** with Pokémon Platinum or Pokémon Black inserted.
2. The source Pokédex is read and cached in memory.
3. Insert Black 2, open **Choose Target**, then **L: Use inserted DS cartridge**.
4. Preview the merge (X), then save (Y), confirm (A).
5. Swap to another source to add the next game's Pokédex.

Existing SD save browsing remains supported. On an SD save target, the app still writes to the exact selected path.

## Important
**EXPERIMENTAL, UNTESTED WITH HARDWARE**. Cartridge writes may be interrupted by power loss or save-chip errors, which can corrupt the game save. First test on a nonessential cartridge save. Turn on optional backups before writing if you want to retain a copy of the pre-merge cartridge data in `sdmc:/pokedexmerger/`.

The app checks the 512 KiB save size, verifies the destination cartridge's game code and save content before writing, and reads back the cartridge after writing to detect errors. These checks reduce mistakes but cannot make a flash write atomic.

Source cartridge data is cached in RAM only; exiting loses the selected source. Hot-swapping behavior and DS save hardware compatibility must be verified on the actual console. **Do not use this experimental build for your primary save yet.**
