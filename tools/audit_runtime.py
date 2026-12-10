#!/usr/bin/env python3
"""Run a deterministic FCEUX scenario with an isolated configuration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import re

from emulator_process import audit_complete, bind_to_parent, run_emulator

ROOT = Path(__file__).resolve().parents[1]


def mapped_native_shot_step(cart):
    # The call at $ACFD can use a fixed-bank trampoline for the relocated pass.
    gate = 16 + 5 * 8192 + (0xACFD & 8191)
    if cart[gate] != 0x20 or cart[gate + 3:gate + 6] != bytes.fromhex('4c 07 ad'):
        return None
    trampoline = int.from_bytes(cart[gate + 1:gate + 3], 'little')
    offset = 16 + 7 * 8192 + (trampoline & 8191)
    if cart[offset:offset + 6] != bytes.fromhex('a9 02 8d 00 c0 20'):
        return None
    batch = int.from_bytes(cart[offset + 6:offset + 8], 'little')
    offset = 16 + 2 * 8192 + (batch & 8191)
    for index in range(offset, offset + 36):
        driver = cart[index:index + 10]
        if (driver[:3] == bytes.fromhex('a2 01 20')
                and driver[5:8] == bytes.fromhex('a2 00 4c') and driver[3:5] == driver[8:10]):
            owner = int.from_bytes(driver[3:5], 'little')
            return owner + (0xB598 - 0xB50F)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--players', type=int, choices=range(1, 5), default=4)
    parser.add_argument('--scenario', choices=['baseline', 'powerup', 'powerups_each', 'brick', 'forms', 'actions', 'death'], default='baseline')
    parser.add_argument('--tag', default='received')
    parser.add_argument('--profile',action='store_true',help='Measure CPU cycles around native and added calls')
    parser.add_argument('--stack',action='store_true',help='Watch stack use against saved bounding boxes')
    parser.add_argument('--workload',choices=['baseline','enemies'],default='baseline',
                        help='Workload used by benchmark_runtime.lua')
    parser.add_argument('--ppu',choices=['old','new'],default='old')
    parser.add_argument('--fourscore',type=int,choices=[0,1],default=1)
    parser.add_argument('--pal',type=int,choices=[0,1],default=0)
    parser.add_argument('--timeout',type=float,default=60,
                        help='Maximum host seconds for a validation run (default: 60)')
    parser.add_argument('--stall-timeout',type=float,
                        help='Abort after this many seconds without growth in events.txt')
    parser.add_argument('--script',type=Path,default=ROOT/'tests/audit_runtime.lua')
    args = parser.parse_args()
    out = ROOT / 'audit' / '2026-11-12' / f'{args.tag}_{args.players}p_{args.scenario}'
    out.mkdir(parents=True, exist_ok=True)
    (out/'run.json').write_text(json.dumps({
        'rom':str(args.rom.resolve()),'rom_sha256':hashlib.sha256(args.rom.read_bytes()).hexdigest(),
        'script':str(args.script.resolve()),'script_sha256':hashlib.sha256(args.script.read_bytes()).hexdigest(),
        'players':args.players,'scenario':args.scenario,'workload':args.workload,
        'ppu':args.ppu,'pal':args.pal,'fourscore':args.fourscore,'frameskip':0,'overclock':False,'sprite_limit':True
    },indent=2)+'\n')
    profile=out / 'emulator-profile'
    profile.mkdir(exist_ok=True)
    (profile / 'fceux.cfg').write_text(
        'SDL.ShowFrameCount = 0\nSDL.ShowLagCount = 0\nSDL.InputDisplay = 0\n'
        f'SDL.FourScore = {args.fourscore}\nSDL.DisableSpriteLimit = 0\nSDL.Frameskip = 0\n'
        'SDL.PostRenderScanlines = 0\nSDL.VBlankScanlines = 0\nSDL.LuaScript = \n')
    event_path=out / 'events.txt'
    if event_path.exists(): event_path.unlink()
    env = dict(os.environ,
               FCEUX_CONFIG_DIR=str(profile), AUDIT_OUT=str(out), AUDIT_PLAYERS=str(args.players), AUDIT_SCENARIO=args.scenario)
    # The installed Qt build interprets FCEUX_HOME as a home directory and
    # appends /.fceux. FCEUX_CONFIG_DIR selects this exact isolated directory.
    env['AUDIT_WORKLOAD']=args.workload
    if args.stack:env['AUDIT_STACK']='1'
    if args.script.name == 'fireballs_independent.lua':
        native_step = mapped_native_shot_step(args.rom.read_bytes())
        if native_step is not None:
            env['AUDIT_MAPPED_NATIVE_SHOT_ENTRY'] = str(native_step)
        listing = args.rom.with_suffix('.resident-fireballs.lst')
        if listing.exists():
            entry = re.search(r'^([0-9A-Fa-f]+)\s+StepResidentFireball:', listing.read_text(), re.M)
            if entry:
                env['AUDIT_RESIDENT_SHOT_ENTRY'] = str(int(entry[1], 16) & 65535)
    if args.profile:
        cart=args.rom.read_bytes()
        listing=args.rom.with_suffix('.engine.lst')
        symbols={}
        for lst_path in (listing, args.rom.with_suffix('.wram-draw.lst'), args.rom.with_suffix('.wram-terrain.lst')):
            if lst_path.exists():
                for line in lst_path.read_text().splitlines():
                    match=re.match(r'^([0-9A-Fa-f]{5})\s+([A-Za-z][A-Za-z0-9_]*):',line)
                    if match:symbols[int(match[1],16)&65535]=match[2]
        native={0xAE8F:'native_player_logic',0xF0D9:'native_pair_graphics',0xD97C:'native_enemy_collision',
                0xBF04:'native_block_updates',0xC06E:'native_enemy_step',0xB50F:'native_fireballs',
                0x6400:'FastDrawPairA',0x6403:'FastFinishPairB'}
        points=[]
        seen_points=set()
        # Verify fixed-bank JSR targets against actual ROM bytes so post-assembly
        # patches (such as RunResidentPairB replacing SwapPairs) are labeled accurately.
        for line in listing.read_text().splitlines():
            match=re.match(r'^([0-9A-Fa-f]{5})\s+20 ([0-9A-Fa-f]{2}) ([0-9A-Fa-f]{2})\s+JSR\b',line)
            if not match:continue
            address=int(match[1],16)&65535
            if address>=0xE000:
                off=16+7*8192+(address-0xE000)
                if cart[off]!=0x20:continue
                target=cart[off+1]+256*cart[off+2]
            else:
                target=int(match[2],16)+256*int(match[3],16)
            name=symbols.get(target,native.get(target,f'call_{target:04X}'))
            if (address,address+3) not in seen_points:
                seen_points.add((address,address+3))
                points.append((address,address+3,name))
        # Also instrument WRAM JSR call sites (e.g., physical SwapPairs fallbacks and
        # resident Pair-B phases) directly from their assembler listings.
        swap_addr=next((a for a,n in symbols.items() if n=='SwapPairs'),None)
        for lst_path in (args.rom.with_suffix('.wram-draw.lst'), args.rom.with_suffix('.wram-terrain.lst')):
            if not lst_path.exists():continue
            for line in lst_path.read_text().splitlines():
                match=re.match(r'^([0-9A-Fa-f]{5})\s+20 ([0-9A-Fa-f]{2}) ([0-9A-Fa-f]{2})\s+JSR\b',line)
                if not match:continue
                address=int(match[1],16)&65535
                target=int(match[2],16)+256*int(match[3],16)
                name='SwapPairs' if target==swap_addr else symbols.get(target,native.get(target,f'call_{target:04X}'))
                if (address,address+3) not in seen_points:
                    seen_points.add((address,address+3))
                    points.append((address,address+3,name))
        points.extend([(0xACD6,0xACD9,'pair_a_player_2'),(0xACDB,0xACDE,'pair_a_player_1'),
                       (0xAD0B,0xAD0E,'enemy_steps'),(0xAD1B,0xAD1E,'extra_pair_total'),
                       (0xAD1E,0xAD21,'block_updates'),(0xACFF,0xAD02,'pair_a_fireballs_2'),
                       (0xAD04,0xAD07,'pair_a_fireballs_1')])
        points.extend((a,a+3,n) for a,n in [
            (0xB568,'projectile_0'),(0xB56D,'projectile_1'),
            (0xB5DC,'projectile_aux'),(0xB5E9,'projectile_gravity'),
            (0xB5EC,'projectile_move_x'),(0xB5F1,'projectile_offscreen'),
            (0xB5F4,'projectile_relative'),(0xB5F7,'projectile_bbox'),
            (0xB5FA,'projectile_background'),(0xB604,'projectile_enemy_collision'),
            (0xB607,'projectile_sprite_offset')])
        # Both the older per-bubble gate and the batched gate call into the
        # mapped bubble bank here. Time the bubble work separately from B50F.
        points.append((0x848A,0x848D,'water_bubble_work'))
        points.extend((a,a+3,n) for a,n in [
            (0xAF98,'player_movement'),(0xAFBB,'player_offscreen'),
            (0xAFBE,'player_relative'),(0xAFC3,'player_bbox'),
            (0xAFC6,'player_background'),(0xE446,'projectile_tile_probe')])
        points.extend((a,a+3,n) for a,n in [
            (0xDEBF,'head_block_hit'),(0xBCCB,'block_vram_update'),
            (0xBCDE,'block_classify'),(0xBD1B,'block_coordinates'),
            (0xBD4F,'block_object_offset'),(0xBD54,'block_player_distance'),
            (0xBD74,'brick_shatter'),(0xBD7A,'block_bump'),
            (0xBE3B,'brick_coin_above'),(0xBE45,'brick_fragments'),
            (0xBE53,'brick_score'),(0xBBF8,'score_digits'),
            (0xBC00,'score_vram_update'),(0xBE6E,'coin_vram_update')])
        native_bank=args.rom.read_bytes()[16+6*8192]
        points.extend((a,a+3,n,native_bank) for a,n in [
            (0xC949,'enemy_relative'),(0xC94C,'enemy_graphics'),
            (0xC94F,'enemy_bbox'),(0xC952,'enemy_background'),
            (0xC955,'enemy_enemy_collision'),(0xC958,'enemy_player_collision'),
            (0xC95F,'enemy_movement')])
        cart=args.rom.read_bytes()
        firebar_gate=16+4*8192+0xD67
        if cart[firebar_gate:firebar_gate+3]==bytes.fromhex('20 00 d9'):
            points.append((0x8D67,0x8D6A,'firebar_emitter'))
        else:
            points.extend((a,a+3,n,native_bank) for a,n in [
                (0xCE3D,'firebar_pivot'),(0xCE8B,'firebar_segment')])
        (out/'profile-points.lua').write_text('return {'+','.join(
            '{'+','.join(json.dumps(v) for v in point)+'}' for point in points)+'}')
        env['AUDIT_PROFILE']=str(out/'profile-points.lua')
    cmd = ['fceux', '--no-config', '1', '--sound', '0', '--pal', str(args.pal),
           '--newppu',str(int(args.ppu=='new')),
           '--frameskip', '0', '--fourscore', str(args.fourscore), '--loadlua', str(args.script.resolve()),
           str(args.rom.resolve())]
    returncode = run_emulator(cmd, env=env, out=out, timeout=args.timeout,
                              stall_timeout=args.stall_timeout)
    # FCEUX's Qt snapshot request is asynchronous. Capture its live framebuffer
    # directly in Lua, then decode the GD true-colour pixels without resampling.
    from PIL import Image
    for capture in out.glob('*.gd'):
        data=capture.read_bytes()
        if data[:2]!=b'\xff\xfe' or data[6]!=1:raise SystemExit('Unexpected GD format')
        width=int.from_bytes(data[2:4],'big');height=int.from_bytes(data[4:6],'big')
        Image.frombytes('RGB',(width,height),data[11:],'raw','XRGB').save(capture.with_suffix('.png'))
    print(json.dumps({'output': str(out), 'returncode': returncode}, ensure_ascii=False))
    events = out / 'events.txt'
    if events.exists():
        content = events.read_text()
        print(content)
        if 'ERROR' in content or not audit_complete(events):
            raise SystemExit(1)
    else:
        print((out / 'emulator.log').read_text()[-4000:])
        raise SystemExit(1)

if __name__ == '__main__':
    bind_to_parent(os.getppid(), signal.SIGTERM)
    main()
