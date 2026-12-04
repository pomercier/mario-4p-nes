# NTSC hardware validation

The marker-free V70 build has NTSC emulation results at stock speed with
the hardware sprite limit enabled and zero frameskip. Use SHA-256
`93d390a353e0f72a3226ee3e6febbdadcd7ce5e27d70ded3f7af69d920df31dd`.
Physical confirmation requires a stock NTSC NES with Four Score and a
cartridge supporting mapper 26, 64 KiB PRG and 256 KiB CHR.

1. Cold boot and reset. Cycle the four menu selections, verify pose spacing, and check the first intermission and scrolling HUD.
2. In 1-1, move four players past enemies, activate multiple projectiles, and check input response during concurrent explosions and a death.
3. Collect coins with all four players and check the HUD counters. Listen for the 100-coin extra-life cue when a collector's counter rolls over. Check the 1-Up sound and attribution when another player falls during the pickup.
4. In 2-1, launch Toad and Peach individually and together. Try both ordinary and boosted bounces. Verify the 2-2 pipe into the exit area and moving platforms with players spread across the screen.
5. In 4-1 and a busy castle, observe Lakitu, Spiny, fire bars, and player visibility. Record any persistent clipping, missing object, cadence change, or audio break.
6. Swim and fire with all four players in 2-2 and 7-2. Compare sustained movement and pauses with V65 using the same route and inputs.
7. In 5-4, run four fire players through the crowded firebar section. Watch the scroll line and projectile motion while players jump at different times.
8. In 8-1, move four fire players through the crowded ground section. Watch the enemy sprites, horizontal positioning and response to jumps while firing.

Log the exact SHA-256, hardware and mapper configuration, controller mode, inputs, level, and location with each result. See the [current fingerprint and emulator results](engine.md).

| Report field | Value |
| --- | --- |
| Version and SHA-256 | |
| Console, cartridge and controller mode | |
| Level, position and player forms | |
| Inputs and observed result | |
| Frequency and photo or video | |
