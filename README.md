# Mario 4P

**Four players. One screen. One Mushroom Kingdom.**

Play the original Super Mario Bros. levels side by side as Mario, Luigi, Toad, and Peach. Everyone has their own controller, lives, and power-ups.

[![Play in 4 Players — open the online ROM patcher](docs/media/online-patcher.svg)](https://pomercier.github.io/mario-4p-nes/)

**[Play in 4 Players — Online ROM Patcher](https://pomercier.github.io/mario-4p-nes/)** · [Download the Xdelta patch](https://github.com/pomercier/mario-4p-nes/releases/latest/download/Mario_4P.xdelta) · [Build from source](#build-from-source)

![Original illustration of four color-coded controllers](docs/media/mario-4p-cover.png)

## Get your four-player ROM

1. Open the [online ROM patcher](https://pomercier.github.io/mario-4p-nes/).
2. Choose or drop your compatible original Super Mario Bros. NES ROM. The patcher checks its SHA-256.
3. Download `Mario_4P.nes` and load it with a compatible emulator or cartridge setup.

The converter runs in your browser. Your ROM stays on your device, and there is no account to create.

## Patch offline

Download [`Mario_4P.xdelta`](https://github.com/pomercier/mario-4p-nes/releases/latest/download/Mario_4P.xdelta) into the repository root and run:

```sh
python3 tools/apply_patch.py original.nes
```

## Build from Source

With Python 3.10 or later, run from the repository root. On Windows, replace `python3` with `py -3` in these commands and in the offline patching command.

```sh
python3 build.py original.nes
python3 build.py original.nes --xdelta
python3 build.py original.nes --both
```

Use `--output-dir` to choose the destination. The modes produce the ROM, the cumulative patch, or both. The builder checks the original cartridge SHA-256 before assembly.

- **Windows** — missing ASM6f is downloaded from the [upstream release](https://github.com/freem/asm6f/releases/tag/v1.6_f03) and cached for your account.
- **macOS** — the builder compiles the bundled ASM6f source on Intel and Apple silicon. If Apple Command Line Tools are missing, finish the macOS installation prompt and rerun the build.
- **Linux** — the builder compiles the bundled ASM6f source. On CachyOS, Arch, Debian, Ubuntu and Fedora, it uses the system package manager for a missing C compiler or xdelta3. This can require network access and `sudo`.

Patch operations on Windows and macOS download and cache xdelta3 when needed. Downloaded archives are checked against pinned SHA-256 hashes. The default ROM build uses ASM6f only. Release 1 used xdelta3 3.2.2.

## Hardware

The target is a stock NTSC NES, a Four Score and a compatible VRC6b cartridge. Emulator validation uses the native clock and hardware sprite limit. The maintainer reports that the ROM works on a physical NES. The [hardware test record](docs/HARDWARE_VALIDATION.md) documents the scope of that confirmation.

[SHA-256 checksums](SHA256SUMS.txt) · [Controls](HARDWARE.md) · [Architecture](ARCHITECTURE.md) · [Physical NES checklist](docs/HARDWARE_VALIDATION.md) · [Credits and rights](LEGAL.md) · [Browser decoder notices](docs/vendor/rom-patcher/README.md)
