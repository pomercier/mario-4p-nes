# Mario 4P — Four Players. One Classic Adventure.

![Mario 4P title card with four color-coded controllers for Mario, Luigi, Toad, and Peach](docs/media/mario-4p-cover.png)

**Play Super Mario Bros. together on one screen.** Mario 4P brings local co-op for up to four players to the NES. Mario, Luigi, Toad, and Peach share the same level, enemies, and platforms. Each player has their own controller, power-up state, and lives, and can play in Small, Super, or Fire form.

- **One shared adventure.** Time jumps together, clear pipes and platforms, and fight through the same castles.
- **Built for the NES.** The hardware target is a stock NTSC NES with a Four Score and a compatible VRC6b cartridge. Testing uses the native clock and the original sprite limit.

**[Play in 4 Players — Online ROM Patcher](https://pomercier.github.io/mario-4p-nes/)**

## Pick a controller

| Player 1 | Player 2 | Player 3 | Player 4 |
| :---: | :---: | :---: | :---: |
| **Mario** | **Luigi** | **Toad** | **Peach** |

## V70 playtest

| Stock-clock emulation | Result |
| --- | --- |
| Arcade-style co-op benchmark | 852 scenarios with zero missed updates |
| Solo comparison | 7 replays matched the original on measured fields |
| Stock NTSC NES with Four Score | Physical playtest pending |

## Convert your cartridge image

The online patcher's preview accepts a verified local V70 xdelta. Once the public patch is available, it will load automatically. Your ROM stays in your browser.

You can also use the [local Python patcher](tools/apply_patch.py) with Python 3, xdelta3 on your PATH, and the verified V70 patch in your working directory.

```sh
python tools/apply_patch.py original.nes
```

Both converters verify their input and produce `Mario_4P.nes` with the same SHA-256 as the independently validated source build. The source package and the public patch download remain pending redistribution review.


[Hardware & controls](HARDWARE.md) · [Engine & validation](docs/engine.md) · [Report a finding](CONTRIBUTING.md) · [Credits](LEGAL.md)
