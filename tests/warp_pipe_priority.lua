-- Exercise physical controller assignments against native Warp Zone pipes.
-- Fixtures load a genuine area checkpoint and position the actors above
-- the pipe. Down, contact, descent, drawing and warp are executed by the ROM.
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

local zones={
    {name='1-2',world=0,page=11,selector=4,destinations={4,3,2}},
    {name='4-2-vine',world=3,page=3,room=0x2f,selector=6,destinations={8,7,6}},
    {name='4-2-roof',world=3,page=10,roof=true,selector=5,destinations={5}},
}
local cases, samples, frames=0,0,0
local function compareGameState(choices, destination, retained, tag)
    assert(waitFor(function()
        return ready(choices,destination-1,0)
    end,900),tag..' did not reach playable destination')
    verifyIdentity(choices)
    for _,actor in ipairs(choices) do
        local original=retained[actor]
        assert(rb(forms[actor])==original.form and rb(coins[actor])==original.coins
            and memory.readbyterange(scores[actor],6)==original.score,tag..' lost form or rewards')
        assert(AND(rb(attr[actor]),0x20)==0,tag..' priority retained past warp')
    end
end

local function descend(choices, zone, pipe, form, pair)
    local dest=zone.destinations[pipe]
    local tag=zone.name..'→'..dest..' '..table.concat(choices,'-')..' form '..form..' pair '..pair
    local xx=zone.roof and 0xD68 or zone.page*256+0x28+0x40*(pipe-1)
    local keys,descended,retained,entering={},{},{},{}
    for port,actor in ipairs(choices) do
        local actorPair=math.floor((actor-1)/2)
        if actorPair==pair then
            place(actor,xx,0x70,form)
            keys[port]={down=true}
            entering[#entering+1]=actor
        else
            place(actor,xx+24,0xB0,form)
        end
        retained[actor]={form=form,coins=rb(coins[actor]),score=memory.readbyterange(scores[actor],6)}
    end
    local sawEntry=false
    local rendered={}
    for _=1,160 do
        frame(keys)
        if sawEntry and rb(0xE3)==0 then break end
        if rb(0xE4)==dest-1 and rb(0xE3)==3 then
            assert(rb(0x6D3)==zone.selector,tag..' missing native warp selector')
            sawEntry=true
            frames=frames+1
            for _,actor in ipairs(choices) do
                if rb(tasks[actor])==3 then
                    local yy=rb(y[actor])
                    if descended[actor] then
                        assert(yy>=descended[actor],tag..' actor moved upward')
                    end
                    descended[actor]=yy
                    local at=0x204+32*(actor-1)
                    for sprite=0,7 do
                        local address=at+4*sprite
                        if rb(address)<0xef and rb(address+1)~=0xfc then
                            assert(AND(rb(address+2),0x20)~=0,
                                tag..' sprite in front of pipe: actor '..actor..' row '..sprite)
                            samples=samples+1
                            rendered[actor]=(rendered[actor] or 0)+1
                        end
                    end
                end
            end
        end
    end
    assert(sawEntry and rb(0xE3)==0,tag..' never finished descent')
    for _,actor in ipairs(entering) do
        assert(descended[actor] and descended[actor]>=0x90 and (rendered[actor] or 0)>=8,
            tag..' actor not visibly descending: '..actor..' y '..tostring(descended[actor]))
    end
    compareGameState(choices,dest,retained,tag)
    cases=cases+1
end

local function run(choices)
    boot(choices)
    local titleRun=savestate.create();savestate.save(titleRun)
    local pairs={}
    for _,actor in ipairs(choices) do pairs[math.floor((actor-1)/2)]=true end
    for _,zone in ipairs(zones) do
        savestate.load(titleRun)
        loadLevel(choices,zone.world,1,zone.page,zone.room)
        if zone.roof then
            -- Run over the actual ceiling to activate the native scroll
            -- marker and reveal the World 5 pipe.
            local right={}
            for port,actor in ipairs(choices) do
                place(actor,0xA70,0,0)
                right[port]={right=true,B=true}
            end
            for _=1,490 do
                if rb(0x6D3)==zone.selector then break end
                frame(right)
            end
        end
        assert(rb(0x6D3)==zone.selector,zone.name..' fixture did not load the native warp zone')
        local checkpoint=savestate.create();savestate.save(checkpoint)
        for pipe in ipairs(zone.destinations) do
            for form=0,2 do
                for pair=0,1 do
                    if pairs[pair] then
                        savestate.load(checkpoint)
                        descend(choices,zone,pipe,form,pair)
                    end
                end
            end
        end
    end
    log(table.concat(choices,'-')..' PASS '..cases..' cumulative descents')
end

local function enumerate(n,choices,used)
    if #choices==n then run(choices);return end
    for actor=1,4 do
        if not used[actor] then
            choices[#choices+1]=actor;used[actor]=true
            enumerate(n,choices,used)
            choices[#choices]=nil;used[actor]=nil
        end
    end
end

emu.speedmode('maximum')
local focus=os.getenv('WARP_PIPE_PARTY')
if focus then
    local choices={}
    for actor in focus:gmatch('[1-4]') do choices[#choices+1]=tonumber(actor) end
    run(choices)
else
    for n=1,maxPorts do enumerate(n,{},{}) end
    assert(cases==(maxPorts==4 and 120 or 24)*21)
end
log(string.format('pipe_descents=%d frames=%d priority_samples=%d',cases,frames,samples))
log('complete');events:close();emu.pause();while true do frame() end
