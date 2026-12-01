# Changelog

## Wave 2C (in progress)

- Eliminate remaining Pair-B platform, low-ceiling, and false-victory fallbacks, fix boot WRAM copy timing, and continue reducing `SwapPairs` context swapping toward zero missed updates.

## Wave 2B (experimental prototype)

- Introduce an experimental WRAM-resident Pair-B 4-player engine executing Toad and Peach natively at their physical addresses for physics, terrain, projectiles/bubbles, enemy pre-filtering, rendering, and post-draw services, substantially reducing `SwapPairs` swapping in normal gameplay.
- Record **89 missed updates** across the 192-scene NTSC main benchmark (-98.0% vs V41's 4,426; -91.1% vs V66's 999; -48.6% vs Wave 1D's 173), with 175/192 scenes at 0 misses, 48,248 logical updates, max streak **11**, mean **15,158.56 cy** (-4,527.74 cy vs V66, -2,419.64 cy vs Wave 1D), median **14,370 cy**, P95 **22,412 cy**, P99 **26,455 cy**, max **40,319 cy**, and 0 trajectory/load divergences.
- Record **28 missed updates** on the 48-scene staggered world benchmark (-94.3% vs 495 in V66), with 43/48 scenes at 0 misses, 0 regressions vs V66, and 48/48 world-state identical.
- **Prototype caveat (not a frozen stable V68 release):** Wave 2B still shows 8 local regressions relative to Wave 1D (3 relative to V66), mostly in 7-4 (46/89 remaining misses, driven by Pair-B platform fallbacks) plus 5-1 super, 8-2, 6-2 fire, and 1-2 super.

## Wave 1D (clean benchmark reference)

- Combine WRAM-resident unified player rendering (`wram-fast-draw`) and WRAM-resident geometry/terrain (`wram-fast-terrain`).
- Record **173 missed updates** across 192 matched NTSC scenes (-82.7% vs V66, -96.1% vs V41), with 175/192 scenes at 0 misses, max consecutive streak **9**, mean **17,578.20 cy**, P95 **24,732 cy**, P99 **28,116 cy**, max **35,599 cy**, and **0 regressions vs V66**.
- Reduce the 48-scene staggered world benchmark to **136 misses** (down from 495 in V66) and preserve **7/7** solo fidelity matching the original reference (`ready_after_start=160`).

## Wave 1BC (intermediate checkpoint)

- Enable WRAM-resident unified player rendering (`--wram-fast-draw`), cutting missed updates to **368** on 192 scenes and **186** on the 48-scene staggered world benchmark.

## V67

- Run both native Mario and Luigi projectile owners and their unrolled descending enemy scan inside one mapped PRG bank.
- Resolve ordinary nonwrapped bounding-box overlap checks before the native wrap-around cases, preserving return registers and carry across 41,472 verified combinations.
- Tail-call the player visibility check directly from the native enemy contact entry, preserving all 4,608 tested collision responses.
- Record 949 missed updates across 192 matched scenes (down 50 from V66, with 20 scenes improved and zero regressions). The longest streak falls from 31 to 29, and the 8-1 main-set streak falls from 23 to 19.

## V66

- Share the camera and clipping tables across both projectile implementations. Mario and Luigi prepare their rectangles on the collision update while preserving native movement, terrain contacts, and impact order.
- Write ordinary bubble sprite data directly from the existing slot pass, using the native allocator.
- Generate fixed amplitude lookups for each firebar radius, preserving segment order and contact handling.
- Record 999 missed updates across 192 matched scenes. The longest streak falls from 41 to 31, and the 7-2 streak falls from 41 to 19.

## V65

- Batch the two ordinary second-pair input and palette updates and keep the native service for star and unusual vertical states.
- Generate a descending resident projectile scan with fixed native enemy slots and the existing collision and impact code.
- Record 1,034 missed updates across 192 matched scenes and reduce the longest streak in 5-4 from 43 to 31.

## V64

- Keep the vertical position fractions in physical player storage. Player gravity, swimming, and jump reset use the appropriate fraction.
- Draw the second pair through a gameplay entry that shares the native renderer and preserves finish transitions and the post-draw service.
- Record 1,076 missed updates in 192 matched scenes. The maximum streak is 43.

## V63

- Reuse camera-relative coordinates in player and bubble clipping, and classify an identical floor tile once.
- Share player contact geometry across firebar segments and calculate resident projectile boxes on the native enemy-collision phase.
- Record 1,142 missed updates across 192 matched scenes and a maximum streak of 43. Seven solo replays match the measured original behavior.

## V62

- Keep horizontal subpixels with the physical player and select their storage directly in player movement.
- Record 1,210 misses and a longest streak of 47 across 192 matched scenes.

## V61

- Share relative enemy geometry and batch enemy sprite writes.
- Keep spring launch impulses and countdowns resident and simplify horizontal movement.
- Record 1,230 misses across 192 matched scenes.

## V60

- Precompute signed coordinates for firebars and reuse the final position when drawing bubbles.
- Record 1,438 misses and a longest streak of 48 across 192 matched scenes. Eight scenes improve from V59 and 184 retain the same count.

## V59

- Emit full player poses directly and keep the existing partial-pose path.
- Prepare and check firebar segments in one bank and keep shot allocation with each owner.
- Resolve ordinary castle floor without the generic terrain fallback.
- Record 1,456 misses and a longest streak of 51 across 192 matched scenes.

## V58

- Keep each player’s 100-coin life tally in physical storage.
- Verify the tally, HUD, extra life and queued 1-Up cue for each player.
- Record 1,776 missed updates in the 192-scene comparison.

## V57

- Group the second pair’s drawing, player service, and context exchange in one bank mapping.
- Reuse the existing visibility mask when preparing enemy collision rectangles.
- Record 1,814 missed updates, with 46 of 192 scenarios improving over V55.

## V56

- Fuse enemy-relative geometry and clipping and speed up player edge calculations.
- Share fixed projectile movement across both player pairs.
- Record 1,861 missed updates with matching player trajectories and workloads.

## V55

- Keep coin digits and the Four Score pause edges in physical player storage.
- Continue batching empty enemy slots after the first native update. Stream consecutive custom sprite tiles through their rows.
- Record 2,053 missed updates. The repeated V54 run records 2,324 when both builds finish each final update.

## V54

- Keep enemy box scans in the resident projectile bank and call the native reaction on contact.
- Reduce the repeated player checks for each firebar point.
- Record 2,323 missed updates and a longest streak of 55 across the 192-scene comparison.

## V53

- Update Toad and Peach’s fireballs directly in cartridge RAM.
- Use exact lookup tables for the underwater bubble masks.
- Record 2,426 missed updates in the same comparison.

## V52

- Connect bubble geometry directly to the sprite stage and shorten the shared frame path.
- Record 3,245 missed updates and improve 31 of 192 scenes against V50.

## V51

- Make the common underwater and projectile paths cheaper.
- Restore the solo title-demo camera and the extra-life cue for an award recovered during a death.
- Record 3,305 missed updates in the same benchmark.

## V50

- Group an expensive player pose into one banked draw and reuse shared underwater checks.
- Record 3,389 missed updates in 192 matched scenarios, down from 3,873 in V49.
- Replay five consecutive levels with all four players and confirm the 2-2 exit in a separate three- and four-player fixture.

## V49

- Keep each player's collision rectangle resident across pair switches.
- Settle earned points and extra lives before an overlapping death reloads the area.

## V47–V48

- Route underwater bubble work through a single bank change per pass.
- Correct the intermission HUD and restore the original solo Game Over task.

## Earlier checkpoints

See the illustrated [timeline](README.md#development-timeline) for the path from the original four-player prototypes to the measured releases.
