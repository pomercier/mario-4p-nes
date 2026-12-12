<div align="center">

![Mario 4P cover](docs/media/mario-4p-cover.png)

# Mario 1 NES — 4 Players

**Four players. One screen. Original NES hardware.**

![Release](https://img.shields.io/badge/release-v1.1.3-ffcc55?style=for-the-badge)
![NES](https://img.shields.io/badge/NTSC-NES-8c7af5?style=for-the-badge)
![Validation](https://img.shields.io/badge/FCEUX-64%2F64%20permutations-52b788?style=for-the-badge)
![Hardware](https://img.shields.io/badge/Stock%20NES-hardware%20target-52b788?style=for-the-badge)

[**PLAY — ONLINE ROM PATCHER**](https://pomercier.github.io/mario-4p-nes/) · [**DOWNLOAD XDELTA**](https://github.com/pomercier/mario-4p-nes/releases/latest) · [**BUILD FROM SOURCE**](#build-from-source)

</div>

## v1.1.3 — Redesigned flagpole animations

Toad and Peach now lean into the pole, grip it with their hands and bend their legs into a seated climbing posture. Each character has two dedicated frames for **Small, Super and Fire** forms. Native collision, flag descent and level progression are unchanged.

| Toad — Small / Super / Fire | Peach — Small / Super / Fire |
| :---: | :---: |
| ![Toad's new flagpole descent](docs/media/gameplay/flag-toad-v1.1.3.gif) | ![Peach's new flagpole descent](docs/media/gameplay/flag-peach-v1.1.3.gif) |

Actual FCEUX captures from v1.1.3, at half speed for visibility.

- **Player HUD:** labels, scores and coins follow physical controller order, regardless of the character selected. Unselected fields stay blank.
- **Life screens:** portraits and life counters use the same order. Dedicated CHR banks and neutral portrait palettes keep visible frames stable.
- All earlier vine, Spiny and pause fixes remain included. Physical retest of v1.1.3 is pending.

| Reversed controller order — in game | Reversed controller order — lives |
| :---: | :---: |
| ![Peach, Toad, Luigi and Mario HUD in controller order](docs/media/gameplay/ordered-hud-v1.1.2.png) | ![Peach, Toad, Luigi and Mario portraits in controller order](docs/media/gameplay/ordered-lives-v1.1.2.png) |

## The whole party is invited

Play the original Super Mario Bros. levels together as Mario, Luigi, Toad and Peach. Choose any unique character for each controller. Each player has their own score, coins, lives, power-ups and projectiles.

| Player selection — v1.1.0 | Gameplay — original NES engine |
| :---: | :---: |
| ![All four characters selected in reverse controller order](docs/media/gameplay/character-select-v1.1.png) | ![All four characters in World 1-1](docs/media/gameplay/world-1-1-four-players.png) |

| Features | Validation |
| --- | --- |
| 1–4 simultaneous players and unique character selection | **64/64** ordered assignments in both FCEUX PPU modes |
| Individual scores, coins and lives | **420** active-controller checks including pause and resume |
| Small, Super and Fire forms; animated flag descent | **16/16** solo and two-player assignments without Four Score |
| Stock NTSC speed, original sprite limit | **810** timing scenarios, zero missed updates |
| Four Score optional for 1–2, required for 3–4 | **768** controlled time-bonus awards; no absent-player credit |
| Compatible mapper-26 cartridge or flash cartridge | v1.1.3 emulator-validated; physical retest pending |

## Get the game

**You must supply an original, unmodified Super Mario Bros. (USA) (Rev 1) NES ROM**, with its 16-byte iNES header (40,976 bytes). Catalog filenames may differ; the SHA-256 is authoritative. No ROM is included.

Required original SHA-256:

```text
0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea
```

1. Open the [online ROM patcher](https://pomercier.github.io/mario-4p-nes/).
2. Choose or drop your original ROM. Its exact checksum is verified.
3. Download the verified `Mario_4P.nes`, ready for a compatible emulator or cartridge setup.

The converter runs locally in your browser. Your ROM is never uploaded.

## Gameplay gallery

| Four-player title screen | World 1-1 |
| :---: | :---: |
| ![Title screen](docs/media/gameplay/title-four-players.png) | ![Four players moving](docs/media/gameplay/world-1-1-four-players.png) |

| Mario | Luigi |
| :---: | :---: |
| ![Mario forms](docs/media/gameplay/mario-three-forms.png) | ![Luigi forms](docs/media/gameplay/luigi-three-forms.png) |
| **Toad** | **Peach** |
| ![Toad forms](docs/media/gameplay/toad-three-forms.png) | ![Peach forms](docs/media/gameplay/peach-three-forms.png) |

Original gallery captures from Release 1 in FCEUX; power-up forms were set for the captures. The new selection and [solo Toad HUD capture](docs/media/gameplay/toad-solo-v1.1.png) are from v1.1.0.

## Offline patch

Download [Mario_4P.xdelta](docs/Mario_4P.xdelta). This cumulative patch applies directly to the **original, unmodified ROM**, not an older Mario 4P ROM.

```sh
python3 tools/apply_patch.py original.nes --patch docs/Mario_4P.xdelta
```

Alternatively apply it using xdelta3. The input and output SHA-256 values must match [SHA256SUMS.txt](SHA256SUMS.txt).

## Build from source

Clone this repository and supply your own verified original ROM. Python 3.10+ is required; the builder prepares missing tools as needed. No previous ROM hack, extracted asset pack, or earlier patch is needed.

```sh
python3 build.py original.nes
python3 build.py original.nes --xdelta
python3 build.py original.nes --both
```

The default build now includes character selection and all v1.1.3 corrections. Specify `--output-dir` to choose a destination.

- **Windows:** replace `python3` with `py -3`. Missing ASM6f is downloaded from its pinned upstream release.
- **macOS:** the builder compiles bundled ASM6f source with the system C compiler. Install Command Line Tools if prompted.
- **Linux:** the builder compiles bundled ASM6f; supported distributions can provision missing C tools and xdelta3. Package installation may require network access and sudo.
- **Patch generation:** xdelta3 is prepared when needed. Downloaded archives are checksum-pinned. Each patch is independently decoded and its output verified.

| Artifact | SHA-256 |
| --- | --- |
| Original ROM | `0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea` |
| Mario_4P.xdelta | `f2a0618104b4634e5e2beb45f45b13fd57ba0b375b26e2b0a43c26215def2cdf` |
| Mario_4P.nes | `aa0c46aab861a315d4b7eef22025813e68dc5955a802fc1defda5a4f7d8f6ff9` |

## Developer resources

![Engine architecture](docs/media/engine.png)

- [Architecture and source map](ARCHITECTURE.md)
- [Validation and real NES hardware](docs/HARDWARE_VALIDATION.md)
- [Controls and hardware](HARDWARE.md)
- [Changelog](CHANGELOG.md)
- [Checksums](SHA256SUMS.txt)
- [Contributing](CONTRIBUTING.md) · [Credits and rights](LEGAL.md)

Unofficial project, independent of Nintendo. Original game images are not distributed.
