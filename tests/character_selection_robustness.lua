-- Real production menu, deterministic input stress and VRAM/OAM checks.
local out = assert(os.getenv('AUDIT_OUT'))
local events = assert(io.open(out..'/events.txt', 'w'))
local rb = memory.readbyte
local base = 0x7E80
local function log(s) events:write(s..'\n');events:flush() end
local function frame(keys)
    for p=1,4 do joypad.set(p,keys and keys[p] or {}) end
    emu.frameadvance()
end
local function idle(n) for _=1,n do frame() end end
local function pulse(keys) frame(keys);idle(3) end
local function shot(name)
    local f=assert(io.open(out..'/'..name..'.gd','wb'))
    f:write(gui.gdscreenshot());f:close()
end
local function attempt(count, cold)
    if cold then emu.poweron();idle(140) end
    assert(rb(0xE2)==0 and rb(0xE3)==3)
    for _=1,(count-1-rb(0x76F))%4 do pulse({{select=true}});idle(17) end
    pulse({{start=true}});idle(16)
    assert(rb(base)==count and rb(base+1)==0 and rb(base+2)==0)
end
local function aim(port,slot)
    for _=1,(slot-rb(base+3+port))%4 do pulse({[port]={down=true}}) end
end
local function bit(n,k) return math.floor(n/2^k)%2 end
local function invariants(count)
    assert(rb(base)==count and rb(0x76F)==count-1 and rb(0xE2)==0 and rb(base+3)==0, 'Menu unexpectedly left/reset')
    local ready,taken=rb(base+1),rb(base+2)
    assert(ready<2^count and taken<16)
    local seen=0
    for p=0,count-1 do
        local slot=rb(base+4+p)
        assert(slot<4)
        if bit(ready,p)==1 then
            assert(bit(seen,slot)==0,'Duplicate identity')
            seen=seen+2^slot
        end
    end
    assert(seen==taken,'Ready/ownership mismatch')
end
local rows={0x2151,0x21B1,0x2211,0x2271}
local function visual(count)
    idle(3);invariants(count)
    for p=1,4 do
        for slot,row in ipairs(rows) do
            local at=row+(p-1)*3
            local active=p<=count and rb(base+3+p)==slot-1
            assert(ppu.readbyte(at)==(active and 0x19 or 0x24), 'Missing or ghost port indicator')
            assert(ppu.readbyte(at+1)==(active and p or 0x24), 'Wrong port digit')
            assert(ppu.readbyte(at+2)==(active and (bit(rb(base+1),p-1)==1 and 0xCE or 0x28) or 0x24), 'Wrong status indicator')
        end
    end
    local screen=gui.gdscreenshot()
    for y=224,239 do for x=0,255 do
        local at=12+4*(256*y+x)
        assert(screen:byte(at+1)==0 and screen:byte(at+2)==0 and screen:byte(at+3)==0,'Nonblack bottom of menu')
    end end
    for slot,address in ipairs({0x214,0x234,0x254,0x264}) do
        assert(rb(address)==0x4B+24*(slot-1) and rb(address+3)==65,'Portrait OAM position changed')
    end
end
local function mapping()
    local s={}
    for a=0x7FFA,0x7FFE do s[#s+1]=rb(a) end
    return table.concat(s,',')
end
local watching=false
local countWrites=0
local function forbidden(address)
    if watching then
        countWrites=countWrites+1
        error(string.format('Unexpected RAM write $%04X',address))
    end
end
memory.registerwrite(0x0006,0x00FA,forbidden)
memory.registerwrite(0x0200,0x0600,forbidden)
memory.registerwrite(0x6000,0x1E80,forbidden)
memory.registerwrite(0x7EC0,0x0140,forbidden)
emu.speedmode('maximum')
local noFS=os.getenv('SELECT_NO_FS')=='1'
local maxCount=noFS and 2 or 4
local duration=tonumber(os.getenv('SELECT_FUZZ_FRAMES') or '25000')
local total=0
for count=1,maxCount do
    attempt(count,true)
    local original=mapping()
    watching=true
    visual(count)
    if count==4 then shot('menu-four-initial') end
    for p=1,count do aim(p,0) end
    local all={}
    for p=1,count do all[p]={A=true} end
    pulse(all);invariants(count)
    assert(rb(base+1)==1 and rb(base+2)==1,'Simultaneous confirmation order')
    local selects={}
    for p=1,count do selects[p]={select=true} end
    pulse(selects);visual(count)
    if count>1 then
        pulse({{start=true}})
        invariants(count)
        assert(rb(base+1)==1,'Premature Start altered selection')
    end
    if count==4 then shot('menu-shared-hover') end
    for p=1,count do all[p]={B=true} end
    pulse(all);assert(rb(base+1)==0)
    for _=1,6 do pulse(all) end
    visual(count)
    local rng=17239+count*1217
    local seed=rng
    local buttonNames={'up','down','A','B','select'}
    local inputs={}
    local function random()
        rng=(rng*48271)%2147483647
        return rng
    end
    for t=1,duration do
        for p=1,4 do
            if not inputs[p] or random()%4==0 then
                local value=random()%32
                local keys={}
                for k,name in ipairs(buttonNames) do keys[name]=bit(value,k-1)==1 end
                -- Reject simultaneous up/down as on a normal D-pad.
                if keys.up and keys.down then keys.down=false end
                inputs[p]=keys
            end
        end
        frame(inputs)
        invariants(count)
        assert(mapping()==original,'Changed committed controller mapping')
        if t%1000==0 then
            visual(count)
            log('seed='..seed..' players='..count..' frame='..t..' ready='..rb(base+1))
            inputs={}
        end
    end
    total=total+duration
    for p=1,count do all[p]={B=true} end
    pulse(all)
    for p=1,count do aim(p,noFS and (p==1 and 3 or 2) or count-p) end
    for p=1,count do all[p]={A=true} end
    pulse(all);visual(count)
    assert(rb(base+1)==2^count-1)
    if count==4 then shot('menu-four-confirmed') end
    watching=false
    if noFS then
        pulse({{start=true}})
        for _=1,400 do
            if rb(0xe2)==1 and rb(0xe3)==3 then break end
            frame()
        end
        assert(rb(0xe2)==1 and rb(0xe3)==3)
        assert(rb(0x7FFD)==0 and rb(0x1AF)==2,'Peach did not map to P1')
        if count==2 then assert(rb(0x7FFC)==1 and rb(0x1AE)==2,'Toad did not map to P2') end
        log('no_fourscore_gameplay='..count)
    else
        for _=1,30 do frame({{start=true,select=true}}) end
        idle(175)
        assert(rb(0xE2)==0 and rb(0xE3)==3,'Title return failed')
        attempt(count%4+1,false)
    end
end
log('menu_frames='..total..' unauthorized_writes='..countWrites)
log('complete');events:close()
emu.pause();while true do emu.frameadvance() end
