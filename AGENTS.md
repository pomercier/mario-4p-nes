# Mario 4P development

Use `python build.py original.nes` from the checked-out source. Use the exact unmodified cartridge fingerprint in `SHA256SUMS.txt`. Python and ASM6f are required. The two patch modes additionally require xdelta3.

Build and test against a stock NTSC timing model, mapper 26 and Four Score. Keep game binaries, input files, emulator states and captures local. Publish only the qualified cumulative patch with its matching manifest and checksum list.

Read `ARCHITECTURE.md` for source responsibilities. Describe releases and commits in English.
