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


local immunity={0x798,0x799,0x1B6,0x1B7}
local cases,actors,parties=0,0,0
local function running()
    return rb(0xE2)==1 and rb(0xE3)==3 and rb(0xE4)==0 and rb(0x75C)==0
end
local function kill(actor)
    wb(yPage[actor],2)
    wb(y[actor],220)
end
local function assertMapping(choices)
    for port,actor in ipairs(choices) do
        assert(rb(0x7FF9+actor)==port-1,'controller map changed')
    end
    assert(rb(0x76F)==math.max(unpack(choices))-1,'native identity range changed')
end
local function restore(choices,initial)
    savestate.load(initial)
    for i,actor in ipairs(choices) do place(actor,64+(i-1)*32,0xB0,0) end
    idle(6)
end
local function livesAre(choices,expected)
    for _,actor in ipairs(choices) do if rb(lives[actor])~=expected then return false end end
    return true
end
local function individual(choices,initial,port,form)
    restore(choices,initial)
    local victim=choices[port]
    wb(forms[victim],form)
    local beforeCamera=rb(0x71A)*256+rb(0x71C)
    local beforeCoins=rb(coins[victim])
    local beforeScore=memory.readbyterange(scores[victim],6)
    kill(victim)
    local sawWaiting=false
    local sawJingle=false
    local survivorPort=port==1 and 2 or 1
    local survivor=choices[survivorPort]
    local beforeX=position(survivor)
    for f=1,220 do
        frame({[survivorPort]={right=f<12}})
        assert(running(),'collective reset after individual death')
        assert(rb(0xDF)==0,'global freeze')
        if rb(0xFC)==1 or rb(0x07B1)==1 then sawJingle=true end
        assert(rb(0x71A)*256+rb(0x71C)>=beforeCamera,'camera rolled back')
        if rb(lives[victim])==129 then
            sawWaiting=true
            if f>2 then
                for row=0,7 do
                    assert(rb(0x204+(victim-1)*32+row*4)>=0xEF,'dead actor visible')
                end
            end
        end
        if sawWaiting and rb(lives[victim])==1 then break end
    end
    assert(sawWaiting and rb(lives[victim])==1,'no individual respawn')
    assert(sawJingle,'native death music was never queued')
    assert(rb(forms[victim])==0 and rb(immunity[victim])>0,'wrong form or immunity')
    assert(position(survivor)>beforeX,'survivor did not move')
    assert(rb(coins[victim])==beforeCoins and memory.readbyterange(scores[victim],6)==beforeScore,'reward ownership lost')
    for _,other in ipairs(choices) do if other~=victim then assert(rb(lives[other])==2,'other life lost') end end
    assertMapping(choices)
    local rx=position(victim)
    for _=1,12 do frame({[port]={right=true}}) end
    assert(position(victim)>rx,'respawned actor lost control')
    actors=actors+1;cases=cases+1
end

local function enemyContact(choices,initial,port)
    restore(choices,initial)
    local victim=choices[port]
    for _,other in ipairs(choices) do
        place(other,other==victim and 144 or 64,0xB0,0)
    end
    for j=0,5 do wb(0xF+j,0) end
    local e=0
    wb(0xF+e,1);wb(0x16+e,6);wb(0x26+e,0)
    wb(0x71+e,0);wb(0x8D+e,144);wb(0xA9+e,1);wb(0xC5+e,0xB0)
    wb(0x1E+e,2);wb(0x3F+e,0xF8);wb(0x58+e,0);wb(0x48C+e,0);wb(0x3D9+e,0)
    assert(waitFor(function() return rb(lives[victim])==129 end,30),'enemy death not local for identity '..victim)
    assert(running() and rb(0xDF)==0,'enemy death reset party')
    assert(rb(0xFC)==1 or rb(0x07B1)==1,'enemy death did not queue native jingle')
    for _,other in ipairs(choices) do if other~=victim then assert(rb(lives[other])==2,'other actor killed by contact') end end
    for j=0,5 do wb(0xF+j,0) end
    assert(waitFor(function() return rb(lives[victim])==1 end,220),'no respawn after enemy contact')
    assert(rb(forms[victim])==0 and rb(immunity[victim])>0,'contact respawn form/immunity')
    cases=cases+1
end
local function simultaneous(choices,initial,stagger)
    restore(choices,initial)
    for f=1,240 do
        if stagger then
            for i,actor in ipairs(choices) do if f==1+2*(i-1) then kill(actor) end end
        elseif f==1 then for _,actor in ipairs(choices) do kill(actor) end end
        frame()
        assert(running(),'collective restart despite available safe ground')
        if livesAre(choices,1) then break end
    end
    assert(livesAre(choices,1),'all actors did not recover')
    for _,actor in ipairs(choices) do assert(rb(forms[actor])==0,'simultaneous wrong form') end
    assertMapping(choices);cases=cases+1
end
local function elimination(choices,initial,port)
    restore(choices,initial)
    local victim=choices[port]
    wb(lives[victim],0);kill(victim)
    idle(70)
    assert(running() and rb(lives[victim])==255,'last life not permanently eliminated')
    for _,actor in ipairs(choices) do if actor~=victim then assert(rb(lives[actor])==2,'other actor lost life') end end
    for row=0,7 do assert(rb(0x204+(victim-1)*32+row*4)>=0xEF,'eliminated actor visible') end
    assertMapping(choices);cases=cases+1
end
local function gameover(choices,initial)
    restore(choices,initial)
    for _,actor in ipairs(choices) do wb(lives[actor],0);kill(actor) end
    assert(waitFor(function() return rb(0xE2)==3 end,180),'missing terminal Game Over')
    assert(livesAre(choices,255),'Game Over revived actor')
    cases=cases+1
end
-- Focused special cases supplement the exhaustive identity matrix.
local function edgeCases(choices,initial)
    local victim,survivor=choices[1],choices[2]
    restore(choices,initial)
    kill(victim)
    assert(waitFor(function() return rb(lives[victim])==129 end,8),'missing waiting state')
    press(2,'start')
    assert(AND(rb(0x76B),1)==1,'survivor cannot pause')
    local timer=rb(0x62D1+victim)
    idle(70)
    assert(rb(0x62D1+victim)==timer and rb(lives[victim])==129,'waiting runs while paused')
    press(2,'start')
    assert(waitFor(function() return rb(lives[victim])==1 end,220),'no respawn after unpause')
    local function shot(name)
        if not os.getenv('RESPAWN_CAPTURE') then return end
        local file=assert(io.open(out..'/'..name..'.gd','wb'))
        file:write(gui.gdscreenshot());file:close()
    end
    shot('respawn')
    assert(rb(immunity[victim])>0,'no immunity after pause')
    -- An overlapping live enemy must not consume a life during the
    -- original hurt-timer window.
    for f=1,12 do
        for j=0,5 do wb(0xF+j,0) end
        wb(0xF,1);wb(0x16,6);wb(0x26,0)
        wb(0x71,rb(xhi[victim]));wb(0x8D,rb(xlo[victim]))
        wb(0xA9,1);wb(0xC5,rb(y[victim]));wb(0x1E,2)
        wb(0x3F,0xF8);wb(0x58,0);wb(0x48C,0);wb(0x3D9,0)
        frame()
        assert(rb(lives[victim])==1 and rb(immunity[victim])>0,'contact penetrated respawn immunity')
    end
    for j=0,5 do wb(0xF+j,0) end

    assert(waitFor(function() return rb(immunity[victim])==0 end,240),'immunity never expires')
    assert(rb(lives[victim])==1,'unexpected additional death')
    log('pause and immunity expiry PASS');cases=cases+1

    restore(choices,initial)
    for _,actor in ipairs(choices) do kill(actor) end
    for f=1,200 do
        -- No ground exists in any on-screen candidate column.
        for address=0x500,0x69F do wb(address,0) end
        frame()
        if rb(0xE3)~=3 then break end
    end
    assert(rb(0xE3)~=3,'all-inactive unsafe fallback missing')
    assert(waitFor(function() return running() and livesAre(choices,1) end,900),'checkpoint fallback double-charged or failed')
    log('unsafe all-inactive checkpoint PASS');cases=cases+1

    restore(choices,initial)
    kill(victim)
    assert(waitFor(function() return rb(lives[victim])==129 end,8),'missing waiting state before timeout')
    wb(0x7F8,0);wb(0x7F9,0);wb(0x7FA,0);wb(0x77E,0)
    assert(waitFor(function() return rb(0xE3)~=3 end,900),'collective timer expiry stalled')
    assert(waitFor(function() return running() end,900),'time-up restart stalled')
    assert(livesAre(choices,1),'timeout double-charged or skipped survivor')
    log('collective timer expiry with waiting actor PASS');cases=cases+1

    for _,stage in ipairs({{1,1},{0,3}}) do
        restore(choices,initial)
        loadLevel(choices,stage[1],stage[2],0)
        -- Preserve the real ground at the castle entrance; unlike the
        -- open water fixture, x=112 is already above its first lava pit.
        if stage[1]~=0 then
            for i,actor in ipairs(choices) do place(actor,80+(i-1)*32,0x90,0) end
        end
        kill(victim)
        assert(waitFor(function() return rb(lives[victim])==129 end,12),'stage death did not queue')
        assert(waitFor(function() return rb(lives[victim])==1 end,240),'stage respawn failed '..stage[1]..'-'..stage[2])
        assert(rb(forms[victim])==0 and rb(immunity[victim])>0,'stage respawn form/immunity')
        log('stage respawn '..(stage[1]+1)..'-'..(stage[2]+1)..' PASS');cases=cases+1
    end
    restore(choices,initial)
    wb(lives[victim],0);kill(victim);idle(60)
    assert(rb(lives[victim])==255,'elimination failed')
    local remaining={}
    for _,actor in ipairs(choices) do if actor~=victim then remaining[#remaining+1]=actor end end
    loadLevel(remaining,0,1,0)
    idle(120)
    assert(rb(lives[victim])==255,'eliminated actor returned next stage')
    shot('eliminated-next-stage')
    log('elimination persists across native level loading PASS');cases=cases+1

    restore(choices,initial)
    kill(victim)
    assert(waitFor(function() return rb(lives[victim])==129 end,8),'missing waiting state before transition')
    loadLevel(remaining,0,1,0)
    assert(waitFor(function() return rb(lives[victim])==1 end,300),'waiting actor lost on next level')
    assertMapping(choices)
    log('waiting actor survives native level loading PASS');cases=cases+1

    restore(choices,initial)
    for _,actor in ipairs(choices) do
        if actor~=victim then wb(lives[actor],0) end
        kill(actor)
    end
    assert(waitFor(function() return rb(lives[victim])==1 end,240),'last waiting actor did not recover')
    for _,actor in ipairs(choices) do
        if actor~=victim then assert(rb(lives[actor])==255,'final elimination was undone') end
    end
    assert(running(),'premature Game Over with a waiting life')
    log('last waiting actor recovers, other actors remain eliminated PASS');cases=cases+1

    restore(choices,initial)
    -- Controlled unobstructed ground: verify the first valid site is
    -- upstream, not merely a new position anywhere on the screen.
    for _,actor in ipairs(choices) do place(actor,160,0xB0,0) end
    for j=0,5 do wb(0xF+j,0) end
    kill(victim)
    assert(waitFor(function() return rb(lives[victim])==1 end,220),'open-ground respawn failed')
    local distance=position(survivor)-position(victim)
    assert(distance>=16 and distance<=48,'open-ground respawn not behind teammate: '..distance)
    log('open-ground upstream spawn distance PASS');cases=cases+1


end

local function firebarCases(choices)
    loadLevel(choices,0,3,0)
    local base=savestate.create();savestate.save(base)
    local target, form, injected
    memory.registerexec(0xD900,function()
        if injected or not target or rb(0xC000)~=0xAD or rb(0xDF)~=0 then return end
        local px,py=rb(0x03AE),rb(0x03B9)
        if px<16 or px>224 or py<64 or py>192 then return end
        local world=rb(0x71A)*256+rb(0x71C)+px-12
        place(target,world,py-24,form)
        injected=true
    end)
    for _,actor in ipairs(choices) do
        for f=0,2 do
            savestate.load(base);target=actor;form=f;injected=false
            for _,other in ipairs(choices) do place(other,40,0xB0,0) end
            -- Real rotating firebar object, native collision and damage.
            local e=0
            wb(0xF+e,1);wb(0x16+e,0x1B);wb(0x26+e,0)
            wb(0x71+e,0);wb(0x8D+e,96);wb(0xA9+e,1);wb(0xC5+e,0x90)
            wb(0x1E+e,2);wb(0x3F+e,0);wb(0x58+e,0);wb(0x48C+e,0);wb(0x3D9+e,0)
            assert(waitFor(function() return injected end,40),'no firebar pivot')
            assert(rb(forms[actor])==0,'firebar damage did not reach actor '..actor)
            if f==0 and #choices>1 then
                assert(rb(lives[actor])==129 and rb(0xDF)==0,'firebar death not local '..actor)
            elseif f==0 then
                assert(rb(tasks[actor])==11 and rb(0xDF)>0,'solo firebar death changed')
            else
                assert(rb(lives[actor])==2 and rb(tasks[actor])==10 and rb(immunity[actor])>0,'native shrink changed')
            end
            cases=cases+1
        end
    end
    target=nil
    log('firebar lethal and shrink contacts PASS')
end

local function pendingPipe(choices)
    local victim=choices[1]
    loadLevel(choices,0,1,11)
    local keys={}
    for port,actor in ipairs(choices) do
        place(actor,11*256+0x28,0x70,0)
        if port==1 then kill(actor) else keys[port]={down=true} end
    end
    local waiting=false
    for i=1,180 do
        frame(keys)
        if rb(lives[victim])==129 then waiting=true end
        if rb(0xE4)==3 and rb(0xE3)==0 then break end
    end
    assert(waiting,'victim never entered waiting state')
    assert(rb(0xE4)==3,'pending death prevented native pipe warp')
    assert(waitFor(function() return ready(choices,3,0) and rb(lives[victim])==1 end,1200),'pending actor lost or blocked destination')
    assert(rb(lives[victim])==1,'pending actor charged twice')
    assertMapping(choices)
    log('actual warp with pending actor PASS')
    cases=cases+1
end

local function run(choices)
    boot(choices)
    local initial=savestate.create();savestate.save(initial)
    if os.getenv("RESPAWN_PIPE") then
        pendingPipe(choices)
    elseif os.getenv("RESPAWN_FIREBAR") then
        firebarCases(choices)
    elseif os.getenv("RESPAWN_EDGE") and #choices>1 then
        edgeCases(choices,initial)
    elseif #choices==1 then
        kill(choices[1])
        assert(waitFor(function() return rb(lives[choices[1]])==1 end,600),'solo life not deducted')
        assert(waitFor(function() return rb(0x73C)==7 and rb(0xE3)==1 end,600),'solo intermission changed')
        waitForPlay(choices,0)
        cases=cases+1
    else
        for port in ipairs(choices) do
            for form=0,2 do individual(choices,initial,port,form) end
            elimination(choices,initial,port)
            enemyContact(choices,initial,port)
        end
        simultaneous(choices,initial,false)
        simultaneous(choices,initial,true)
        gameover(choices,initial)
    end
    parties=parties+1
    log(table.concat(choices,'-')..' PASS cases='..cases)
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
local focus=os.getenv('RESPAWN_PARTY')
if focus then
    local choices={}
    for actor in focus:gmatch('[1-4]') do choices[#choices+1]=tonumber(actor) end
    run(choices)
else
    for n=1,maxPorts do enumerate(n,{},{}) end
    assert(parties==(maxPorts==4 and 64 or 16))
end
log('parties='..parties..' scenarios='..cases..' actor_forms='..actors)
log('complete');events:close();emu.pause();while true do frame() end
