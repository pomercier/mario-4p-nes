# Mario 4P

![Four color-coded NES controllers for Mario, Luigi, Toad and Peach](docs/media/mario-4p-cover.png)

Play Super Mario Bros. together on one screen. Mario, Luigi, Toad and Peach share the level, enemies and platforms. Each player keeps their own controller, power-up state and lives.

**[Play in 4 Players — Online ROM Patcher](https://pomercier.github.io/mario-4p-nes/)** · **[Download Xdelta Patch](https://github.com/pomercier/mario-4p-nes/releases/latest/download/Mario_4P.xdelta)** · **[Build from Source](#build-from-source)**

| Player 1 | Player 2 | Player 3 | Player 4 |
| :---: | :---: | :---: | :---: |
| Mario | Luigi | Toad | Peach |

## Play in 4 Players

Supply your own compatible original NES ROM to the browser patcher. The browser verifies it, applies the hosted patch and downloads `Mario_4P.nes`. The ROM stays in the browser.

For offline patching, download `Mario_4P.xdelta`, install xdelta3 and run:

```sh
python tools/apply_patch.py original.nes
```

## Build from Source

Install Python 3.10 or later and [ASM6f](https://github.com/freem/asm6f) on your PATH. The patch-producing modes also require xdelta3.

Release 1 was verified with ASM6f **1.6 (+ f003)** and xdelta3 **3.2.2**. To install ASM6f on Linux, build its upstream source with `make`, put the resulting `asm6f` executable on PATH, and check its version with `asm6f -?`.

```sh
python build.py original.nes
python build.py original.nes --xdelta
python build.py original.nes --both
```

Use `--output-dir` to choose the destination. The modes produce the ROM, the cumulative patch, or both. The builder checks the original cartridge SHA-256 before assembly.

## Hardware

The target is a stock NTSC NES, a Four Score and a compatible VRC6b cartridge. Emulator validation uses the native clock and hardware sprite limit. A physical NES playtest is pending.

[SHA-256 checksums](SHA256SUMS.txt) · [Controls](HARDWARE.md) · [Architecture](ARCHITECTURE.md) · [Physical NES checklist](docs/HARDWARE_VALIDATION.md) · [Credits and rights](LEGAL.md) · [Browser decoder notices](docs/vendor/rom-patcher/README.md)
