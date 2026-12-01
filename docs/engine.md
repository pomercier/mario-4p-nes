# Engine notes

## Player ownership

Four Score serial input feeds four logical controllers. Two pairs run through the shared world in a fixed order. A player's form, life and score belong to the controller that earned them. Persistent collision rectangles stay in player-owned storage. Pair switching adapts the remaining state to routines shared by the four characters.

## Resident coin digits

The controller reader keeps pause edges in each physical slot. The simulation still has independent previous action buttons so a jump or shot belongs to the correct player. Coin digits stay at the owner's addresses between awards. The display reads the extra pair's digits in cartridge RAM, and the rare award retains the native decimal carry. A test in 1-2 checks every owner, four simultaneous pickups, and the extra life for the hundredth coin.

## Resident projectiles

Each player can maintain two fireballs. Mario and Luigi use the console’s internal RAM for their four slots. Toad and Peach use four cartridge-RAM slots. The second pair’s cartridge RAM holds projectile state throughout flight. Motion and enemy box scans run in a single mapped program bank, and actual hits still trigger the shared reaction and scoring code. The paired contact fixture compares 2,803 ordered hits with V52.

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

## WRAM-resident architecture (Wave 1BC – Wave 2C)

Subsequent WRAM-resident engine waves move beyond per-subroutine bank optimizations toward a true resident 4-player NES engine on stock NTSC hardware (Four Score, VRC6b mapper 26, stock clock, no frameskip, 8-sprite scanline limit):

- **Wave 1BC (`--wram-fast-draw`) and Wave 1D (`wram-fast-terrain`)**: Place unified player rendering and geometry/terrain classification in cartridge WRAM. Wave 1D is the latest clean main-benchmark reference with **173 misses** on 192 scenes (0 regressions vs V66, max streak 9, mean 17,578.20 cy, P95 24,732 cy, P99 28,116 cy, max 35,599 cy), **136 misses** on the 48-scene staggered world, and **7/7** solo sequence parity (`ready_after_start=160`).
- **Wave 2B (experimental prototype, not a frozen V68 release)**: Adds a **WRAM-resident Pair-B engine** executing Toad and Peach natively at their physical addresses for physics, terrain, projectiles/bubbles, enemy pre-filtering, rendering, and post-draw services. This substantially reduces `SwapPairs` context swapping in normal gameplay, cutting 192-scene misses to **89** (mean 15,158.56 cy, median 14,370 cy, P95 22,412 cy, P99 26,455 cy, max 40,319 cy, max streak 11) and 48-scene staggered misses to **28** (43/48 scenes at 0 misses, 48/48 world-state identical). However, 8 local regressions vs Wave 1D remain (3 vs V66), concentrated in 7-4 (46/89 remaining misses from Pair-B platform fallbacks) plus 5-1 super, 8-2, 6-2 fire, and 1-2 super.
- **Wave 2C (in progress)**: Targets the remaining platform, low-ceiling, and false-victory fallbacks, boot WRAM copy timing, and further `SwapPairs` removal toward zero missed updates. Physical hardware validation on a real NTSC NES remains open / pending; all benchmark timings are emulator-verified in FCEUX.
