# Release notes

## v1.2.3 — Cloud bonus areas: moving platform & bonus exit (2026-12-21)

- Activate the right-moving cloud lift (`$2A`) when Toad or Peach stands on it, matching Mario and Luigi (`$3F,X = $10`) and carrying all passengers across World 2-1, 3-1, 5-2 and 6-2 sky bonus zones.
- Preserve native cloud bonus exits (`$0743 != 0`, timer not expired) instead of intercepting pit falls as multiplayer deaths. Keep horizontal scrolling unlocked while teammates remain on the cloud, then coordinate a clean fall-from-sky return (`EntranceType = $03`) for all living players once every living actor exits the bottom.
- Verify all 15 non-empty character combinations plus reversed controller orders in World 2-1, all four cloud bonus zones (2-1, 3-1, 5-2, 6-2), ordinary non-cloud pit deaths, 64/64 warp-vine cases, 20/20 Starman/Fire Flower cases, v1.2.1 death audio, and 9/9 Python unit tests. Physical retest pending.
- Publish a new cumulative Xdelta and updated browser patcher metadata. The local IPS generator remains available.

## v1.2.2 — Star mode & Fire Flower flashing for all four characters (2026-12-21)

- Preserve Starman and Fire Flower palette cycling for Toad and Peach instead of unconditionally forcing sprite palette 2 during rendering.
- Keep Toad and Peach on sprite palette 2 during normal play, room entry, individual respawns, and non-star partner draws (including when their partner holds a Star), while saving 8 CPU cycles per normal frame on the resident WRAM draw path.
- Verify all 16 `(star_player, flower_player)` permutations across Mario, Luigi, Toad and Peach, Small/Super/Fire forms, partner palette preservation, clean normal-palette restoration after Star expiration, v1.2.1 death audio, 9 Python unit tests, and stock-NTSC timing with zero missed updates. Physical retest pending.
- Publish a new cumulative Xdelta and updated browser patcher metadata. The local IPS generator remains available.

## v1.2.1 — Correct native death audio (2026-12-15)

- Replace the incorrect pipe-entry sound at individual multiplayer death with the native death melody (event music $01). The original sound engine and note data are unchanged.
- Allow the full shared three-second melody to finish while the remaining actors continue; overlapping fatalities do not retrigger it in a loop. Restore the area music through its native queue after the melody, without overriding a new area cue.
- Verify exact APU note-write traces against the original cartridge, overworld/underground/water/castle music restoration, all 2,448 death/respawn scenarios, 810 stock-NTSC timing scenarios with zero missed updates, solo traces and checkpoint/warp handling. Physical retest pending.
- Publish a new cumulative Xdelta and browser patch metadata. The local IPS generator remains available.

## v1.2.0 — Individual multiplayer respawns (2026-12-14)

- Keep surviving players in the current area when another selected character dies. Charge exactly one life, remove the waiting actor from native collision, camera and sprite processing, then respawn Small on a safe visible site near the party with the original hurt immunity.
- Keep eliminated actors out of play and preserve their controller identity, score and coins. Restart at the native checkpoint only when all actors are inactive and no safe spawn is available; TIME UP remains a collective event. The ordinary single-player death sequence is unchanged.
- Validate 64 ordered assignments on each FCEUX PPU and 16 without Four Score (2,448 death/respawn scenarios), native enemy and firebar contact, pause, water, castle, checkpoint fallback and level transitions. All 810 stock-NTSC timing scenarios pass without missed updates. Physical retest is pending.
- Provide a cumulative Xdelta and updated local-browser patcher for the original USA Rev 1 ROM, plus a source-only local IPS generator.

## v1.1.4 — Warp Zone pipe entry (2026-12-13)

- Preserve NES sprite background priority from the first frame of vertical pipe entry. Mario and Luigi disappear behind the pipe rim throughout the descent.
- Check the current living pair when accepting Down at a pipe. A lone player in either pair can trigger the warp in a mixed party.
- Verify all seven destinations in the World 1-2 and World 4-2 Warp Zones, all ordered controller assignments and all three common party forms. The online patcher and cumulative Xdelta use the unmodified USA Rev 1 ROM.

## v1.1.3 — Dedicated seated flagpole grips (2026-12-12)

- Redraw Small, Super and Fire flagpole frames for Toad and Peach: seated posture, bent knees, alternating hands and feet.
- Bind the twelve new frames only during native scripted descent. Preserve normal movement, score ownership, level transitions and the stock NES sprite limit.
- Keep four collision-safe CHR layouts per character and both static portrait banks; alias unreachable Fire-small movement art without removing reachable poses.
- Retain ordered HUD and portraits, pause, warp-vine and Spiny corrections.
- Validate 432 flag descents, 26,316 mapped CHR observations, 192 next-level transitions, all ordered player assignments and 810 stock-clock timing scenarios without missed updates.
- Publish actual emulator animation captures and a cumulative Xdelta for the unmodified original USA Rev 1 ROM. Physical retest pending.

## v1.1.2 — Ordered HUD, stable portraits and flagpole animation (2026-12-12)

- Bind HUD destinations to physical controller order while preserving native character-owned scores and coins.
- Display life portraits and life counts in controller order.
- Reserve two immutable portrait CHR banks and neutral intermission palettes; restore each Fire palette during normal gameplay.
- Animate Toad and Peach during native flagpole descent in all three forms, preserving the original simulation and hardware sprite limit.
- Retain all v1.1.1 vine and Spiny fixes. Verify all 64 assignments, standard controllers and stock NTSC timing.
- Publish a cumulative Xdelta for the verified original USA Rev 1 ROM. Physical retest is pending.

## v1.1.1 — Warp vine and Spiny graphics (2026-12-11)

- Initialize the shared vine once per room and coordinate the exit across both identity pairs. Preserve all selected actors, lives and controller routing.
- Restore the four native Spiny animation tiles from the original ROM, removing obsolete preview graphics that contaminated gameplay CHR variants.
- Use the existing ascending OAM allocator in World 4-1 on low-origin frames to avoid periodic enemy sprite overwrites. Preserve NTSC timing and the physical eight-sprite scanline limit.
- Validate 64 ordered parties in both FCEUX PPUs and 16 without Four Score, plus 192 form-specific warp tests and 810 matched stock-clock timing scenarios without missed updates.
- Publish a cumulative Xdelta and browser patcher for the original USA Rev 1 ROM. Physical retest of the new cartridge is pending.

## v1.1.0 — Character selection & hardware feedback (2026-12-10)

- Enable character selection by default for all build and patch modes.
- Correct Toad preview CHR banks, physical controller rising edges and pause/resume.
- Suppress absent HUD slots; correctly attribute points, coins and time bonuses.
- Restore the shared timer and native death animation for extra-only parties.
- Clarify English selection controls within the CRT-safe area.
- Verify 64 ordered assignments in both FCEUX PPUs, 16 without Four Score and 810 timing scenarios without missed updates. The maintainer reports a successful physical NES playtest.
- Provide a reproducible cumulative Xdelta for the required unmodified original ROM.

## v1.0

Initial public source-only release, playable by up to four people with the original game as input. Earlier development notes are available in the repository history.

[Validation record](docs/HARDWARE_VALIDATION.md) · [Checksums](SHA256SUMS.txt)
