from pathlib import Path
p=Path('Makefile')
s=p.read_text()
s=s.replace('-fno-exceptions', '-fexceptions')
s=s.replace('-I$(CTRULIB)/include -Icore', '-I$(CTRULIB)/include -Icore -Icartridge -Icartridge/upstream/include')
s=s.replace('source/main.cpp core/dexmerge.cpp core/dexmerge.hpp core/savewrite.cpp core/savewrite.hpp',
            'source/main.cpp core/dexmerge.cpp core/dexmerge.hpp core/savewrite.cpp core/savewrite.hpp cartridge/cartio.hpp cartridge/upstream/source/TWLCard.cpp cartridge/upstream/source/SPI.cpp')
s=s.replace('source/main.cpp core/dexmerge.cpp core/savewrite.cpp -o $@',
            'source/main.cpp core/dexmerge.cpp core/savewrite.cpp cartridge/upstream/source/TWLCard.cpp cartridge/upstream/source/SPI.cpp -o $@')
p.write_text(s)
