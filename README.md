# Mario 4P — Four Players. One Classic Adventure.

![Mario 4P title card with four color-coded controllers for Mario, Luigi, Toad, and Peach](docs/media/mario-4p-cover.png)

**Play Super Mario Bros. together on one screen.** Mario 4P brings local co-op for up to four players to the NES. Mario, Luigi, Toad, and Peach share the same level, enemies, and platforms. Each player has their own controller, power-up state, and lives, and can play in Small, Super, or Fire form.

- **One shared adventure.** Time jumps together, clear pipes and platforms, and fight through the same castles.
- **Built for the NES.** The hardware target is a stock NTSC NES with a Four Score and a compatible VRC6b cartridge. Testing uses the native clock and the original sprite limit.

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

The V70 source build and cumulative xdelta produce the same ROM from a verified NTSC cartridge image. The source package, patch, and online patcher are pending redistribution review.

```sh
python build.py original.nes
```

The source builder uses Python 3 and ASM6f and creates `Mario_4P.nes`.


[Hardware & controls](HARDWARE.md) · [Engine & validation](docs/engine.md) · [Report a finding](CONTRIBUTING.md) · [Credits](LEGAL.md)
