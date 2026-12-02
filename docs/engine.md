# Engine notes

## Player ownership

Four Score serial input feeds four physical player contexts. Form, lives, score and persistent collision rectangles stay with their owners. Wave 4D holds more movement, terrain, drawing and contact work in resident routines as the four players interact with one shared world. Some native adapters still exchange state in exceptional paths. A complete inventory of those paths remains open.

V68 runs the shared native spring handler in the owning players' context when an extra player has an active spring contact. The same cold compatibility path resumes the native world loop for large platforms. The five measured suites record 156 full exchanges and 34 partial block-bump exchanges across 93,945 logical updates. Of the full exchanges, 116 occur in the native terrain path, 36 in pit fallback and phase completion, two in render fallback, and two in native enemy contacts. The 13-byte block-bump adapter takes 249 cycles per call in these samples. During the continuous replay, 14 block strikes by small Toad or Peach read both players' movement states. The only observed write among the exchanged fields changes the striking player's vertical velocity. Super and fire cases remain to be traced.

## Resident coin digits

The controller reader keeps pause edges in each physical slot. The simulation still has independent previous action buttons so a jump or shot belongs to the correct player. Coin digits stay at the owner's addresses between awards. The display reads the extra pair's digits in cartridge RAM, and the rare award retains the native decimal carry. A test in 1-2 checks every owner, four simultaneous pickups, and the extra life for the hundredth coin.

## Resident projectiles

Each player can maintain two fireballs. Mario and Luigi use the console’s internal RAM for their four slots. Toad and Peach use four cartridge-RAM slots. The second pair’s cartridge RAM holds projectile state throughout flight. Motion and enemy box scans run in a single mapped program bank, and actual hits still trigger the shared reaction and scoring code. The physical-owner V68 fixture matches V66 on 49,152 Toad and Peach projectile updates across crowded and camera-edge cases. The crowded matrix matches 2,803 enemy contacts in order.

## Frame budget

The CPU receives an interrupt at vertical blank. The game prepares scroll and sprite data in time for the display and interleaves the simulation with input and sound service. A missed update is a frame where the previous engine update is still working. Sprite contention is a separate issue: a stock PPU can show only eight sprite records per scanline. The hardware tests keep that limit enabled.

## Comparing builds

The performance benchmark enters each of the 32 levels in three forms and runs two controller patterns per form. Compare total misses and the longest run of consecutive misses only when actor trajectories, duration and measured enemy and projectile workload match. An additional 48 cases stagger each controller’s inputs and compare every recorded enemy and projectile record alongside the actors. The V55 comparison covers eight areas and reduces missed updates from 1,024 to 909. Runs stop after the logical update and the video interrupt finish, including the update that causes a death. Short, controlled scenarios test interactions such as an award pending during death, while full controller replays cover transitions under normal input.

## Physical verification

The 192-scene comparison uses NTSC emulation. Record cold boot, reset and Four Score inputs on a stock console, and check the exact build fingerprint before reporting hardware behavior. [Hardware checklist](../HARDWARE.md)

## V56 and V57

Enemy preparation now computes screen-relative coordinates and exact visibility together. The collision rectangle setup reuses the visibility bits. Both player pairs share a gravity and integer projectile movement routine. The extra pair keeps a single PRG window open across its last draw pass, input and star updates, and state exchange.

## V58

The 100-coin tally stays at its physical address. Coin collection updates that owner’s counter directly, and the original life and sound queue still run on rollover.

## V59

The full-pose renderer writes the same OAM records directly. Firebar amplitude tables replace repeated coordinate folding, and the emitter keeps its bank mapped across all segments. An ordinary castle-floor contact can complete inside the terrain worker. Projectile allocation and ordinary firebar injuries use the extra pair’s physical storage.

## V60

Firebar tables store the signed coordinates for each phase. The bubble update passes the final Y position directly to clipping and drawing. Each path reproduces its V59 runtime state and sprite data in 4,096 cases.

## V61 and V62

Enemy clipping derives from a single camera-relative position. Enemies with ordinary visible positions skip the retirement margin calculation. The sprite worker prepares shared coordinates before emitting tiles. Spring countdowns, launch impulses and horizontal subpixels stay with the physical player. Player motion selects the appropriate storage at its two native entries.


## V63

Player and bubble clipping reuse camera-relative positions. The terrain worker classifies a shared contact tile once when both foot samples agree. A firebar prepares its player contact geometry once and still checks each segment in order. The extra pair prepares projectile rectangles on the same update phase as the native enemy collision pass. Movement, bounce, drawing, and hit reactions retain their existing order.


## V64

Vertical position fractions stay at the physical player addresses. Player-only gravity, swimming, and jump reset select the appropriate fraction. Enemies and platforms retain the common native movement entry. The second pair uses the native renderer through a dedicated gameplay entry, with the existing palette, level-finish, and post-draw services available on their corresponding paths.


## V65

The common post-draw path for Toad and Peach batches the two players' input and palette writes. Stars and unusual vertical pages keep the native routine. The resident projectile scan uses generated code for the five fixed enemy slots. Each test reads live state in descending order, and contact still enters the original impact routine.

## V66 projectile and hazard updates

The native Mario and Luigi flight pass shares the clipping tables with the resident Toad and Peach pass. Each rectangle used by enemy collision is prepared on that collision update. Bubble rendering writes directly through the existing allocator. The firebar tables use fixed entries for each segment radius, preserving draw and contact order.

## V67 grouped native shots and contact checks

Mario and Luigi's projectile and bubble dispatch now executes in one mapped bank using an unrolled descending enemy-slot scan, switching back to the shared world bank only on an actual hit. The shared bounding-box overlap routine handles ordinary nonwrapped bounds before the wrapped branches, and the enemy-contact entry inlines the player visibility check while preserving native register and flag contracts.

## Native resident 4-player engine (Wave 1BC – Wave 3D-A)

Experimental Waves 1–3 move beyond per-subroutine bank optimizations toward a true **native resident 4-player NES engine** on stock NTSC hardware (Four Score, VRC6b mapper 26, stock clock, no frameskip, 8-sprite scanline limit), drastically reducing `SwapPairs` context switching toward zero avoidable swaps and a pair-free 4P architecture:

- **Wave 1BC (`--wram-fast-draw`) and Wave 1D (`wram-fast-terrain`)**: Place unified player rendering and geometry/terrain classification in cartridge WRAM. Wave 1D reaches **173 misses** on 192 main scenes (175/192 zero-miss, 0 regressions vs V66, max streak 9), **136 misses** on 48 world staggered, and **7/7** solo parity (`ready_after_start=160`).
- **Wave 2B – Wave 2D (full 192-scene resident Pair-B progression)**: Execute Toad and Peach natively at their physical addresses for physics, terrain, projectiles/bubbles, enemy pre-filtering, rendering, and post-draw services, eliminating the Wave 2B platform/ceiling fallbacks in **Wave 2C** (**36 misses** on 192 main scenes, 180/192 zero-miss, 26 world staggered) and reaching **35 misses** on the full 192-scene benchmark in **Wave 2D** (180/192 zero-miss, mean 14,963.73 cy, P99 25,666 cy, max 35,213 cy, max streak 3, 2,465 instrumented `SwapPairs` calls, 27 misses on 48 world staggered).
- **Wave 3C2 and Wave 3D-A (210-scene targeted residual + staggered verification — not yet full 192-scene)**: Introduce unified Bank-1 Mario/Luigi physics, inline walking Goomba handling, and Bank-2/3 cold terrain/clip handlers while further eliminating `SwapPairs` fallbacks:
  - **Wave 3C2**: **19 misses** on the 66 targeted residual scenes (covering all 11 remaining non-zero Wave 2D stages), plus **13** world / **6** holdout / **0** unseen = **38 total misses across 210 scenes**; **4,096/4,096** firebar oracle equivalence; **7/7** solo match (0 diffs).
  - **Wave 3D-A (latest verified experimental prototype)**: **10 misses** on the 66 targeted residual scenes (61/66 zero-miss: 8-1 fire 3, 3-2 super 3, 5-4 fire 2, 3-1 fire 1, 7-2 fire 1), **9** world staggered (45/48 zero-miss, 48/48 `world_state_identical=True`), **4** holdout staggered (47/48 zero-miss, 48/48 `world_state_identical=True`), and **0** unseen staggered (48/48 zero-miss, 48/48 `world_state_identical=True`) = **23 total misses across 210 measured scenes**, **7/7** solo vs `smb.nes` = 0 diffs (`ready_after_start=160`), and **−83.3%** `SwapPairs` calls vs Wave 3C2 on the heaviest residual stages (293 → 49).
- **Open work**: Eliminate the last 23 misses (12 pure-CPU firebar/projectile/enemy frames + ~11 remaining swap fallbacks), confirm full 192-scene and 336-scene benchmarks for Release Candidate 1.0, consolidate toward a pair-free 4P engine, extend continuous replay coverage to all 32 levels, and perform **real physical NTSC NES + Four Score + VRC6b hardware testing** (all results so far are emulator-verified only).
