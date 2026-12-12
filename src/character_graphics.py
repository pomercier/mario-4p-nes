"""NES-native 2-bit character art and animation banks for the two extra players.

Every pose contains eight independent tiles in physical row/column order.
Indices 0..25 follow the original engine's graphics-frame indices. Fire poses
use a separate set of banks, rather than borrowing Mario's tile identities.
"""
from pathlib import Path

TOAD_SMALL = [
    '.....222222.....', '...2222222222...', '..221122221122..',
    '.22111122111122.', '.22111122111122.', '2221122222211222',
    '.22222222222222.', '..222222222222..', '...3333333333...',
    '...3331331333...', '....33333333....', '..331133331133..',
    '..331122221133..', '....22222222....', '...1122222211...',
    '..1111....1111..',
]
TOAD_BIG = [
    '.....222222.....', '...2222222222...', '..221122221122..',
    '.22111122111122.', '2221111221111222', '2211112222111122',
    '2211112222111122', '2221122222211222', '.22222222222222.',
    '..222222222222..', '...3333333333...', '..333313313333..',
    '..333313313333..', '...3333333333...', '....33333333....',
    '.....333333.....', '...1133333311...', '..331133331133..',
    '.33311333311333.', '.33311222211333.', '..331122221133..',
    '...1122222211...', '....22222222....', '...2222222222...',
    '...2222222222...', '...2222..2222...', '...3333..3333...',
    '...3333..3333...', '...3333..3333...', '..11111..11111..',
    '..11111..11111..', '..11111..11111..',
]
PEACH_SMALL = [
    '.....3.3.3......', '.....33333......', '....1111111.....',
    '...111133311....', '...111331333....', '...111333333....',
    '....1113333.....', '....112223......', '...11322233.....',
    '...13322223.....', '....112221......', '....2222222.....',
    '...222222222....', '..22222222222...', '..22111111122...',
    '....11...11.....',
]
PEACH_BIG = [
    '.....3.3.3......', '.....33333......', '....1111111.....',
    '...111111111....', '...111133311....', '...111331333....',
    '...111331333....', '...111333333....', '....1113333.....',
    '....111133......', '...11122223.....', '...111222233....',
    '...113322233....', '...133322223....', '...133222223....',
    '....11222221....', '.....122221.....', '....22222222....',
    '....22222222....', '...2222222222...', '...2222222222...',
    '..222222222222..', '..222222222222..', '..222222222222..',
    '.22222222222222.', '.22222222222222.', '.22222222222222.',
    '.22122222222122.', '.22112222221122.', '.22211111111222.',
    '..222222222222..', '....11....11....',
]

ACTION = [
    'walk0','walk1','walk2','skid','jump','swim0','swim1','swim2',
    'climb0','climb1','crouch','throw','walk0','walk1','walk2','skid',
    'jump','swim0','swim1','swim2','climb0','climb1','dead','idle',
    'grow','idle',
]

# Preview poses predate the current gameplay animation. They share their
# sprite pages with native enemies. Source: the project's original
# legacy/antigravity-smb1/generate_toad_peach_sprites.py.
MENU_TOAD = (
    '......2222......', '....22222222....', '..211122221112..', '.22111211211122.',
    '.22112111121122.', '1122221111222211', '1112221111222111', '1112222112222111',
    '.22133.33.33122.', '.3..33333333..3.', '333.333..333.333', '3333113333113333',
    '..111133331111..', '...2222222222...', '.11122222222111.', '111111....111111',
)
MENU_PEACH = (
    '...3.33.3.......', '...333333.......', '..11111111......', '.1111111111.....',
    '.1111333311.....', '.111331333......', '.111333333......', '..1113313.......',
    '..111133........', '..112223........', '..3322233.......', '....111.........',
    '...22222........', '..2222222.......', '.221111122......', '..111111........',
)

def matrix(rows):
    assert len(rows) in (16,32)
    assert all(len(row)==16 and set(row)<=set('.123') for row in rows)
    return [[0 if c=='.' else int(c) for c in row] for row in rows]

def pose(character, action, small=False, fire=False):
    # Peach's alternate grip shares the lifted left-hand jump silhouette.
    # Reuse that pose to keep four collision-free CHR layouts per identity.
    if character == 'peach' and action == 'climb1':
        action = 'jump'
    source = (TOAD_SMALL if small else TOAD_BIG) if character=='toad' else (PEACH_SMALL if small else PEACH_BIG)
    p=matrix(source)
    height=len(p)
    # Move the silhouette, not just its shoes. Walking alternates arms and feet;
    # jumping raises arms, swimming changes torso angle/legs, climbing alternates
    # the gripping hand, and crouching uses a compact, bottom-aligned silhouette.
    phase={'walk0':0,'walk1':1,'walk2':2,'walk3':1,'swim0':0,'swim1':1,'swim2':2,
           'climb0':0,'climb1':2}.get(action,0)
    if action.startswith('walk') and phase:
        shoe_y=height-2
        if character=='toad':
            # Keep the small torso/pants intact. Previously five rows were
            # erased but only four redrawn, detaching the head and feet.
            if small:
                first=height-2
                for y in range(first,height):p[y]=[0]*16
                for x in (*range(3,7),*range(9,13)):p[first][x]=1
                for x in (*range(1,7),*range(10,13)):p[first+1][x]=1
            else:
                first=height-6
                for y in range(first,height):p[y]=[0]*16
                for y in (first,first+1):
                    for x in (*range(3,7),*range(9,13)):p[y][x]=3
                for x in (*range(2,6),*range(10,14)):p[first+2][x]=3
                for x in (*range(2,6),*range(11,15)):p[first+3][x]=1
                for x in (*range(1,7),*range(12,15)):p[first+4][x]=1
                for x in range(1,7):p[first+5][x]=1
            # The lifted rear shoe remains connected and has real height.
            # Mirroring the stride leaves the mushroom/head/torso unchanged.
            if phase==2:
                for y in range(first,height):p[y].reverse()
        else:
            p[-1]=[0]*16
            for x in (range(3,9) if phase==1 else range(7,13)):p[-1][x]=1
            p[-3]=([0]+p[-3][:-1]) if phase==1 else (p[-3][1:]+[0])
    if action in ('jump','swim0','swim1','swim2','climb0','climb1','throw'):
        arm_y=10 if small else 17
        if character=='toad':
            for y in range(arm_y, min(arm_y+3,height)):
                for x in (range(0,3) if phase!=2 else range(13,16)):p[y][x]=3
        else:
            arm_y=8 if small else 12
            for y in range(arm_y,arm_y+2):
                for x in (range(0,6) if action == 'jump' else range(10,16)):p[y][x]=3
        if action=='jump':
            p[-1]=[0]*16
            if character=='toad':
                p[-2]=[0]*16
                for x in range(2,7):p[-3][x]=1
                for x in range(9,14):p[-3][x]=1
    if action in ('crouch','grow') and not small:
        compact=matrix(TOAD_SMALL if character=='toad' else PEACH_SMALL)
        # Keep a 24-pixel crouched shape within the original 32-pixel OAM rows.
        p=[[0]*16 for _ in range(8)] + compact[:8] + [r[:] for r in compact[8:] for _ in range(2)]
    if action=='skid':
        for y in range(height-4,height):p[y]=p[y][2:]+[0,0]
    if action=='dead':
        for y in range(5 if small else 11,7 if small else 13):
            for x in (6,9):p[y][x]=1
    if fire:
        for y,row in enumerate(p):
            for x,v in enumerate(row):
                if character=='toad' or y>=16:
                    if v in (1,2):row[x]=3-v
                elif character=='peach' and y<2 and v==3:row[x]=2
    return p

def tiles(p):
    result=bytearray()
    for y0 in range(0,len(p),8):
        for x0 in (0,8):
            for plane in (0,1):
                for y in range(y0,y0+8):
                    result.append(sum(((p[y][x]>>plane)&1)<<(7-(x-x0)) for x in range(x0,x0+8)))
    return bytes(result).ljust(128,b'\x00')

def install(rom):
    chr_offset=16+65536
    # Each dynamic bank starts from the same original sprite page. Preserve all
    # unrelated enemy tiles while reserving eight custom tiles per character.
    for character,base,source_bank,slot in [('toad',8,2,0x140),('peach',72,3,0)]:
        template=bytes(rom[chr_offset+source_bank*1024:chr_offset+(source_bank+1)*1024])
        for fire in (False,True):
            for index,action in enumerate(ACTION):
                small=(12<=index<=23)
                bank=base+index+(26 if fire else 0)
                off=chr_offset+bank*1024
                rom[off:off+1024]=template
                rom[off+slot:off+slot+128]=tiles(pose(character,action,small,fire))
                if character=='peach':rom[off+0x3C0:off+0x3D0]=b'\x00'*16
        off=chr_offset+(base+52)*1024
        rom[off:off+1024]=template
        rom[off+slot:off+slot+128]=tiles(pose(character,'throw',False,True))
        if character=='peach':rom[off+0x3C0:off+0x3D0]=b'\x00'*16

def preview(output):
    from PIL import Image,ImageDraw
    pal=[(92,148,252),(188,48,20),(255,255,255),(252,188,100)]
    image=Image.new('RGB',(640,300),(27,30,40));draw=ImageDraw.Draw(image)
    for row,(small,fire,name) in enumerate([(True,False,'Petit'),(False,False,'Grand'),(False,True,'Feu')]):
        draw.text((8,row*100+8),name,fill='white')
        for col,(character,action) in enumerate([('toad','idle'),('toad','walk1'),('toad','jump'),('peach','idle'),('peach','walk1'),('peach','jump')]):
            p=pose(character,action,small,fire);x0=72+col*88;y0=row*100+12+(32-len(p))*2
            for y,line in enumerate(p):
                for x,v in enumerate(line):
                    if v:draw.rectangle((x0+x*2,y0+y*2,x0+x*2+1,y0+y*2+1),fill=pal[v])
            draw.text((x0-4,row*100+82),action,fill='white')
    image.save(output)

if __name__=='__main__':
    preview(Path(__file__).resolve().parents[1]/'build/character-preview.png')
