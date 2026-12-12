-- Native flagpole regression: real selector, original area/checkpoint loader,
-- real collision and descent. Fixtures specify position and character form only.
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
local nextLevel = os.getenv('FLAG_NEXT_LEVEL') == '1'
local capture = os.getenv('FLAG_CAPTURE') == '1'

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

local function shot(name)
    local f = assert(io.open(out .. '/' .. name .. '.gd', 'wb'))
    f:write(gui.gdscreenshot())
    f:close()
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
local function loadLevel(choices,world,level,page)
    local extra=(world==0 or world==1 or world==3 or world==6) and level>0 and 1 or 0
    local area=level+extra
    local pointer=rb(0x9A8D+rb(0x9A85+world)+area)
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
local function place(slot,x,yy)
 wb(xhi[slot],math.floor(x/256));wb(xlo[slot],x%256)
 wb(y[slot],yy);wb(yPage[slot],1);wb(vx[slot],0);wb(vy[slot],0xFC);wb(floats[slot],1)
end


local portraitHashes={2344533354,1326970286,3129784449,180104944}
local portraitFrames, nextScreens=0,0
local function verifyNextLevel(choices, tag)
    assert(waitFor(function()
        return rb(0x73C)==7 and rb(0xE3)==1 and rb(0x75C)==1
    end,1200),tag..' did not reach next native area')
    local seen=false
    for f=1,240 do
        if rb(0x73C)~=7 or rb(0xE3)~=1 then break end
        local screen=gui.gdscreenshot()
        local worldVisible=false
        for col=88,127 do
            for row=80,88 do
                local at=12+4*(256*row+col)
                if screen:byte(at+1)~=0 or screen:byte(at+2)~=0 or screen:byte(at+3)~=0 then worldVisible=true;break end
            end
        end
        if worldVisible then
            for port=1,4 do
                local actor=choices[port]
                local hash=5381
                local colored=false
                for row=105+32*(port-1),120+32*(port-1) do
                    local at=12+4*(256*row+96)
                    for j=0,15 do
                        local i=at+4*j
                        for b=0,3 do hash=(hash*33+screen:byte(i+b))%4294967296 end
                        if screen:byte(i+1)~=0 or screen:byte(i+2)~=0 or screen:byte(i+3)~=0 then colored=true end
                    end
                end
                assert(colored==(actor~=nil),tag..' wrong next-level portrait slot '..port)
                if actor then
                    assert(hash==portraitHashes[actor],tag..' next-level portrait instability '..actor)
                    portraitFrames=portraitFrames+1
                end
            end
            seen=true
        end
        frame()
    end
    assert(seen,tag..' missing next-level intermission')
    nextScreens=nextScreens+1
    waitForPlay(choices,1)
    verifyIdentity(choices)
    idle(8)
    for _,actor in ipairs(choices) do
        local current=rb(forms[actor])
        if actor==1 then
            assert(ppu.readbyte(0x3F11)==(current==2 and 0x16 or 0x18) and
                ppu.readbyte(0x3F12)==(current==2 and 0x37 or 0x16),tag..' Mario gameplay palette not restored')
        elseif actor==2 then
            assert(ppu.readbyte(0x3F15)==0x19 and
                ppu.readbyte(0x3F16)==(current==2 and 0x37 or 0x30),tag..' Luigi gameplay palette not restored')
        end
    end
end

local phaseHashes = {
    [3] = {
        [0] = {2248964824,563564415}, [1] = {765286750,1522156776}, [2] = {1324266590,4062469096},
    },
    [4] = {
        [0] = {3154336245,1045751019}, [1] = {3991962412,785691985}, [2] = {2788205300,3948194841},
    },
}
local liveCase, form, active, lastY, lastFrame, phaseSeen, descents
local observed, cases, extraCases = 0, 0, 0
local tag = ''
-- After the split applies the resolved CHR mapping, compare the actual
-- PPU page to the two expected animation poses, not only a RAM pose index.
memory.registerexec(0xFF44,function()
    if not active then return end
    local frameNumber=emu.framecount()
    for _,actor in ipairs(liveCase) do
        if rb(tasks[actor])==4 and rb(floats[actor])==3 and rb(y[actor])<0x9E
            and lastFrame[actor]~=frameNumber then
            lastFrame[actor]=frameNumber
            local yy=rb(y[actor])
            if lastY[actor] and yy>lastY[actor] then
                descents[actor]=descents[actor]+1
                if actor>=3 then
                    local bank=rb(0x1C6+actor-3)
                    local first=(actor==3 and 0 or 64)+2*form
                    local phase=bank-first+1
                    assert(phase==1 or phase==2,tag..' invalid flag pose '..bank)
                    local tile=rb(0x6246+actor-3)
                    local hash=5381
                    for k=0,127 do hash=(hash*33+ppu.readbyte(tile*16+k))%4294967296 end
                    assert(hash==phaseHashes[actor][form][phase],tag..' CHR differs for '..actor..' phase '..phase..' hash '..hash)
                    phaseSeen[actor][phase]=true
                    observed=observed+1
                end
            end
            lastY[actor]=yy
        end
    end
end)

local function run(choices)
    local label=table.concat(choices,'-')
    boot(choices)
    loadLevel(choices,0,0,12)
    assert(rb(0x14)~=0 and rb(0x1B)==0x30,'Expected genuine flagpole from area loader')
    local initial=savestate.create();savestate.save(initial)
    for kind=0,2 do
        savestate.load(initial)
        form,liveCase,tag=kind,choices,label..' form '..kind
        lastY,lastFrame,phaseSeen,descents={},{},{},{}
        for i,actor in ipairs(choices) do
            wb(forms[actor],kind)
            place(actor,0xC55,0x42+(i-1)*4)
            wb(vy[actor],0)
            phaseSeen[actor]={}
            descents[actor]=0
        end
        active=true
        local contacted={}
        local success=false
        for f=1,230 do
            local keys={}
            for port,actor in ipairs(choices) do keys[port]={right=not contacted[actor]} end
            frame(keys)
            local finished=true
            for _,actor in ipairs(choices) do
                if rb(tasks[actor])==4 then contacted[actor]=true end
                if not contacted[actor] or rb(tasks[actor])<5 then finished=false end
            end
            if (label=='3' or label=='4' or label=='3-4') and f==12 then shot('flag-'..label..'-'..kind..'-phase1') end
            if (label=='3' or label=='4' or label=='3-4') and f==20 then shot('flag-'..label..'-'..kind..'-phase2') end
            if capture and f<=65 then
                shot(string.format('anim-%s-%d-%03d',label,kind,f))
            end
            if finished then success=true;break end
        end
        active=false
        assert(success,tag..' native flag descent never completed')
        for _,actor in ipairs(choices) do
            assert(contacted[actor] and descents[actor]>=10,tag..' insufficient descending frames '..actor..' '..descents[actor])
            assert(rb(lives[actor])==2,tag..' actor lost a life')
            if actor>=3 then
                assert(phaseSeen[actor][1] and phaseSeen[actor][2],tag..' missing animation phase '..actor)
                extraCases=extraCases+1
            end
        end
        if nextLevel then verifyNextLevel(choices,tag) end
        cases=cases+1
        log(tag..' PASS native contact, descent, both extra poses and exit')
    end
end
local function walk(n,choices,used)
    if #choices==n then run(choices);return end
    for slot=1,4 do
        if not used[slot] then
            choices[#choices+1]=slot;used[slot]=true
            walk(n,choices,used)
            used[slot]=nil;choices[#choices]=nil
        end
    end
end
emu.speedmode('maximum')
if capture then
    -- Focused visual evidence: one actual descent for each character/form.
    run({3});run({4});assert(cases==6)
else
    for count=1,maxPorts do walk(count,{},{});end
    assert(cases==(maxPorts==4 and 192 or 48))
end
log('flag_cases='..cases..' extra_actor_cases='..extraCases..' CHR_observations='..observed..' next_screens='..nextScreens..' portrait_frames='..portraitFrames)
log('complete');events:close();emu.pause();while true do emu.frameadvance() end
