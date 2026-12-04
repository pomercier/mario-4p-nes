# Mario 4P

![Four color-coded NES controllers for Mario, Luigi, Toad and Peach](docs/media/mario-4p-cover.png)

Play Super Mario Bros. together on one screen. Mario, Luigi, Toad and Peach share the level, enemies and platforms. Each player keeps their own controller, power-up state and lives.

**[Play in 4 Players — Online ROM Patcher](https://pomercier.github.io/mario-4p-nes/)** · **[Download Xdelta Patch](https://github.com/pomercier/mario-4p-nes/releases/latest/download/Mario_4P.xdelta)** · **[Build from Source](#build-from-source)**

| Player 1 | Player 2 | Player 3 | Player 4 |
| :---: | :---: | :---: | :---: |
| Mario | Luigi | Toad | Peach |

## Play in 4 Players

Supply your own compatible original NES ROM to the browser patcher. The browser verifies it, applies the hosted patch and downloads `Mario_4P.nes`. The ROM stays in the browser.

For offline patching, download `Mario_4P.xdelta` and run:

```sh
python tools/apply_patch.py original.nes
```

## Build from Source

With Python 3.10 or later, run from the repository root:

```sh
python build.py original.nes
python build.py original.nes --xdelta
python build.py original.nes --both
```

Use `--output-dir` to choose the destination. The modes produce the ROM, the cumulative patch, or both. The builder checks the original cartridge SHA-256 before assembly.

When ASM6f is missing, the builder compiles the bundled [ASM6f 1.6 (+ f003) source](https://github.com/freem/asm6f/tree/122c370183d3db267debea2f46985ce12743a5fb) once and caches it locally. CachyOS, Arch, Debian, Ubuntu and Fedora use their package manager to install a missing C compiler or xdelta3. Package installation can require network access and prompt for `sudo`. xdelta3 is only needed for patch operations. Release 1 used xdelta3 3.2.2.

## Hardware

The target is a stock NTSC NES, a Four Score and a compatible VRC6b cartridge. Emulator validation uses the native clock and hardware sprite limit. A physical NES playtest is pending.

[SHA-256 checksums](SHA256SUMS.txt) · [Controls](HARDWARE.md) · [Architecture](ARCHITECTURE.md) · [Physical NES checklist](docs/HARDWARE_VALIDATION.md) · [Credits and rights](LEGAL.md) · [Browser decoder notices](docs/vendor/rom-patcher/README.md)
