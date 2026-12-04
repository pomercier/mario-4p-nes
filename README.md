# Mario 4P

![Mario 4P title card with four color-coded NES controllers](docs/media/mario-4p-cover.png)

Play Super Mario Bros. together on one screen. Mario, Luigi, Toad, and Peach share the level, enemies, and platforms. Each player has a controller, power-up state, and lives.

**[Play in 4 Players — Online ROM Patcher](https://pomercier.github.io/mario-4p-nes/)** · **[Download the Xdelta Patch](#download-the-xdelta-patch)** · **[Build from Source](#build-from-source)**

### Local co-op

| Player 1 | Player 2 | Player 3 | Player 4 |
| :---: | :---: | :---: | :---: |
| Mario | Luigi | Toad | Peach |

The target is a stock NTSC NES with Four Score and a compatible VRC6b cartridge. The game has been validated at the native clock in emulation. A physical NES playtest is pending.

## Play in 4 Players

Open the [online patcher](https://pomercier.github.io/mario-4p-nes/) and choose or drop your original NES ROM. The browser checks the original, fetches the patch from the site, then verifies the downloaded `Mario_4P.nes`. Your ROM stays in the browser. Conversion will be available when the public patch is hosted.

## Download the Xdelta Patch

The cumulative patch applies directly to the compatible original ROM. The public Release 1 download is pending redistribution clearance.

With the verified patch already available locally, use xdelta3 or the [Python patch applicator](tools/apply_patch.py).

```sh
python tools/apply_patch.py original.nes
```

## Build from Source

The [build entry point](build.py), [release staging tool](tools/prepare_release.py), and [emulator process runner](tools/emulator_process.py) are available. Building requires the complete engine source package, which is pending clearance for the separate historical four-player patch. See the [provenance record](LEGAL.md).

With the complete package, install Python 3 and ASM6f. Patch generation additionally requires xdelta3.

```sh
python build.py original.nes
python build.py original.nes --xdelta
python build.py original.nes --both
```

Commands create `Mario_4P.nes`, `Mario_4P.xdelta`, or both. Use your own compatible Super Mario Bros. cartridge image.

[SHA-256 checksums](SHA256SUMS.txt) · [Hardware and controls](HARDWARE.md) · [Physical NES checklist](docs/HARDWARE_VALIDATION.md) · [Engine and validation](docs/engine.md) · [Contributing](CONTRIBUTING.md) · [Credits and rights](LEGAL.md) · [Browser decoder licenses](docs/vendor/rom-patcher/README.md)
