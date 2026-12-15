-- Exercise individual death and respawn through native terrain and contact.
-- Only fixture positions/forms/lives are written; the cartridge handles death,
-- waiting, immunity, placement and game-over.
local out = assert(os.getenv('AUDIT_OUT'))
local events = assert(io.open(out .. '/events.txt', 'w'))
local rb, wb = memory.readbyte, memory.writebyte
local xlo = {0x8B, 0x8C, 0x17E, 0x17F}
local xhi = {0x6F, 0x70, 0x17C, 0x17D}
local y = {0xC3, 0xC4, 0x182, 0x183}
local yPage = {0xA7, 0xA8, 0x180, 0x181}
local tasks = {0x0C, 0x0D, 0x170, 0x171}
local lives = {0x75A, 0x75B, 0x1AE, 0x1AF}
local forms = {0xE5, 0xE6, 0x184, 0x185}
local coins = {0x75E, 0x75F, 0x1B0, 0x1B1}
local scores = {0x7DD, 0x7E3, 0x7CB, 0x7D1}
local maxPorts = tonumber(os.getenv('SELECTOR_MAX_PORTS') or '4')

local function log(message)
    events:write(message .. '\n')
    events:flush()
end

local function frame(input)
    for p = 1, 4 do
        joypad.set(p, input and input[p] or {})
    end
    emu.frameadvance()
end

local function idle(n)
    for _ = 1, n do frame() end
end

local function pulse(input)
    frame(input)
    idle(4)
end

local function press(port, button)
    pulse({[port] = {[button] = true}})
end

local function openMenu(count)
    assert(rb(0xE2) == 0 and rb(0xE3) == 3, 'Expected the normal title')
    for _ = 1, count - 1 do
        press(1, 'select')
        idle(17)
    end
    assert(rb(0x76F) == count - 1, 'Wrong title player count')
    press(1, 'start')
    idle(10)
    assert(rb(0x7E80) == count and rb(0x7E81) == 0 and rb(0x7E82) == 0,
        'Selector did not start with fresh state')
end

local function aim(port, slot)
    for _ = 1, (slot - 1 - rb(0x7E83 + port)) % 4 do press(port, 'down') end
    assert(rb(0x7E83 + port) == slot - 1, 'Cursor did not follow port ' .. port)
end

local function choose(choices)
    for port, slot in ipairs(choices) do aim(port, slot) end
    local confirms = {}
    for port in ipairs(choices) do confirms[port] = {A = true} end
    pulse(confirms)
    local wanted = 0
    for _, slot in ipairs(choices) do wanted = wanted + 2 ^ (slot - 1) end
    assert(rb(0x7E81) == 2 ^ #choices - 1 and rb(0x7E82) == wanted, 'Wrong ready/identity mask')
end

local function title()
    for _ = 1, 540 do
        if rb(0xE2) == 0 and rb(0xE3) == 3 then return end
        frame()
    end
    error('Title never became playable')
end

local function waitForPlay(choices, level)
    for _ = 1, 700 do
        local ready = rb(0xE2) == 1 and rb(0xE3) == 3 and rb(0xE4) == 0 and rb(0x75C) == level
        for _, slot in ipairs(choices) do ready = ready and rb(tasks[slot]) == 8 end
        if ready then return end
        frame()
    end
    error('Selected party did not become playable')
end

local function verifyIdentity(choices)
    local portForSlot = {}
    for port, slot in ipairs(choices) do portForSlot[slot] = port - 1 end
    for slot, address in ipairs(lives) do
        local port = portForSlot[slot]
        assert(rb(0x7FF9 + slot) == (port or 4), 'Wrong inverse mapping for character ' .. slot)
        assert(rb(address) == (port and 2 or 255), 'Wrong initial lives for character ' .. slot)
    end
end

local function position(slot)
    return 256 * rb(xhi[slot]) + rb(xlo[slot])
end

local function waitFor(condition, limit)
    for _ = 1, limit do
        if condition() then return true end
        frame()
    end
    return condition()
end

local function ready(choices,world,level)
    if rb(0xE4)~=world or rb(0x75C)~=level or rb(0xE2)~=1 or rb(0xE3)~=3 then return false end
    for _,s in ipairs(choices) do if rb(tasks[s])~=8 then return false end end
    return true
end
local function loadLevel(choices,world,level,page,room)
    local extra=(world==0 or world==1 or world==3 or world==6) and level>0 and 1 or 0
    local area=level+extra
    local pointer=room or rb(0x9A8D+rb(0x9A85+world)+area)
    wb(0xE4,world);wb(0x75C,level);wb(0x761,area);wb(0x750,pointer)
    wb(0x0A,math.floor(AND(pointer,0x60)/32));wb(0x752,0);wb(0x753,0);wb(0x758,0);wb(0x757,1);wb(0xE3,0);wb(0x769,1)
    if page then wb(0x74E,page) end
    assert(waitFor(function() return ready(choices,world,level) end,1200),'native loader failed')
    idle(20)
end
local function boot(choices)
 emu.poweron();title();openMenu(#choices);choose(choices);press(1,'start');waitForPlay(choices,0);idle(20)
end

local vx={0x3d,0x3e,0x178,0x179}
local vy={0x56,0x57,0x17a,0x17b}
local floats={0x24,0x25,0x176,0x177}
local attr={0x3c3,0x3c4,0x18c,0x18d}
local function place(slot,x,yy,form)
    wb(xhi[slot],math.floor(x/256));wb(xlo[slot],x%256)
    wb(y[slot],yy);wb(yPage[slot],1)
    wb(vx[slot],0);wb(vy[slot],0);wb(floats[slot],1)
    wb(forms[slot],form)
end



-- Observe the native event buffer and actual APU note writes, not merely the queue.
local native=os.getenv('ORIGINAL_SOUND_REFERENCE')=='1'
local partyText=os.getenv('AUDIO_PARTY') or '4321'
local party={};for a in partyText:gmatch('[1-4]') do party[#party+1]=tonumber(a) end
local trace=assert(io.open(out..'/jingle.csv','w'))
trace:write('frame,register,value\n')
local active=false
local currentFrame=0
local startFrame
local intervals=0
local cueWrites=0
local pipeRequests=0
memory.registerwrite(0x07B1,function(_,_,value)
    if not active then return end
    if value==1 then
        if not startFrame then startFrame=currentFrame end
        intervals=intervals+1
    end
end)
memory.registerwrite(0xFC,function(_,_,value) if active and value==1 then cueWrites=cueWrites+1 end end)
memory.registerwrite(0xFF,function(_,_,value) if active and AND(value,0x10)~=0 then pipeRequests=pipeRequests+1 end end)
for _,reg in ipairs({0x4002,0x4003,0x4006,0x4007,0x400A,0x400B}) do
    local a=reg
    memory.registerwrite(a,function(_,_,value)
        if active and startFrame and rb(0x07B1)==1 then
            trace:write((currentFrame-startFrame)..','..string.format('%04X',a)..','..string.format('%02X',value)..'\n')
        end
    end)
end
emu.speedmode('maximum')
if native then
    emu.poweron()
    idle(120);press(1,'start')
    assert(waitFor(function() return rb(0x770)==1 and rb(0x772)==3 and rb(0x0E)==8 end,900),'original startup failed')
    idle(30)
    wb(0xB5,2);wb(0xCE,220)
else
    boot(party)
    local stage=os.getenv('AUDIO_STAGE')
    if stage then
        local w,l=stage:match('([1-8])-([1-4])')
        loadLevel(party,tonumber(w)-1,tonumber(l)-1,0)
    else
        for i,a in ipairs(party) do place(a,64+(i-1)*32,0xB0,0) end
    end
    for j=0,5 do wb(0xF+j,0) end
    idle(5)
    local victim=party[1]
    wb(yPage[victim],2);wb(y[victim],220)
end
local previousArea=rb(0xF4)
log('initial area '..previousArea)
assert(previousArea~=0,'no background music before death')
active=true
local finishFrame=nil
local sawResume=false
for f=1,500 do
    currentFrame=f
    if os.getenv('AUDIO_OVERLAP')=='1' and f==24 then
        local a=party[2]
        wb(yPage[a],2);wb(y[a],220)
    end
    frame()
    if startFrame and rb(0x07B1)~=1 and not finishFrame then
        finishFrame=f
        log('death jingle duration '..(finishFrame-startFrame)..' frames')
    end
    if not native then
        if f< (finishFrame or 501) then
            assert(rb(0xE2)==1 and rb(0xE3)==3 and rb(0xDF)==0,'survivors interrupted during native jingle')
        end
        if finishFrame and rb(0xF4)==previousArea and rb(0x62E3)==0 then sawResume=true end
    end
    if finishFrame and f>finishFrame+16 then break end
end
active=false
trace:close()
assert(startFrame and finishFrame,'native death jingle not played to completion')
assert(intervals==1,'native jingle reloaded unexpectedly: '..intervals)
assert(pipeRequests==0,'pipe sound queued by death')
if not native then
    assert(sawResume,'background music was not restored')
    if os.getenv('AUDIO_OVERLAP')=='1' then
        assert(rb(lives[party[2]])==1,'overlapping fatality did not respawn')
    end
end
log('native event $01 verified; queue writes '..cueWrites..'; pipe requests '..pipeRequests..'; area resumed '..tostring(sawResume))
log('complete');events:close();emu.pause();while true do frame() end
