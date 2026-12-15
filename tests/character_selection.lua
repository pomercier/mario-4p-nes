-- Exercise the production selector via controller inputs on all 64 assignments.
local out = assert(os.getenv('AUDIT_OUT'))
local events = assert(io.open(out .. '/events.txt', 'w'))
local rb = memory.readbyte
local xlo = {0x8B, 0x8C, 0x17E, 0x17F}
local xhi = {0x6F, 0x70, 0x17C, 0x17D}
local y = {0xC3, 0xC4, 0x182, 0x183}
local yPage = {0xA7, 0xA8, 0x180, 0x181}
local tasks = {0x0C, 0x0D, 0x170, 0x171}
local lives = {0x75A, 0x75B, 0x1AE, 0x1AF}
local forms = {0xE5, 0xE6, 0x184, 0x185}
local coins = {0x75E, 0x75F, 0x1B0, 0x1B1}
local hudCoins = {0x204C, 0x2058, 0x206C, 0x2078}
local scoreDigits = {0x7DD, 0x7E3, 0x7CB, 0x7D1}
local shotSlots = {0x2C, 0x2E, 0x6000, 0x6002}
local markers = {0x2151, 0x21B1, 0x2211, 0x2271}
local captures = {['4'] = true, ['3'] = true, ['3-1'] = true, ['4-3-2-1'] = true}
local byBoot, byRoute, byFixtures, byActor = 0, 0, 0, 0
local runFixtures = os.getenv('SELECTOR_FIXTURES') == '1'
local maxPorts = tonumber(os.getenv('SELECTOR_MAX_PORTS') or '4')
local expectedHashes = {2344533354,1326970286,3129784449,180104944}
local expectedPortraits
local referencePath=os.getenv('SELECTOR_PORTRAIT_REFERENCE')
if referencePath then
    local reference=assert(io.open(referencePath,'rb'))
    expectedPortraits=reference:read('*a'); reference:close()
end
local pauseChecks = 0
local portraitFrameChecks = 0
local intermissionChecks = 0
local function portraitPixels(screen, slot, lifeScreen)
    local pixels = {}
    local top = lifeScreen and 105+32*(slot-1) or 76+24*(slot-1)
    local left = lifeScreen and 96 or 65
    for row = top, top+15 do
        local at=12+4*(256*row+left)
        pixels[#pixels+1] = screen:sub(at,at+63)
    end
    return table.concat(pixels)
end
local function verifyMenu()
    local screen = gui.gdscreenshot()
    for slot=1,4 do
        local pixels=portraitPixels(screen,slot)
        local hash=5381
        for i=1,#pixels do hash=(hash*33+pixels:byte(i))%4294967296 end
        assert(hash==expectedHashes[slot], 'Menu portrait checksum mismatch, identity '..slot)
        if expectedPortraits then
            assert(pixels==portraitPixels(expectedPortraits,slot),'Menu portrait mismatch, identity '..slot)
        end
    end
end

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

-- Every visible intermission frame must match the corresponding menu
-- portrait, not merely contain some colored pixels at the right location.
local function verifyLifeScreen(choices, context, capture)
    local seen = false
    local addresses = {0x21CD,0x224D,0x22CD,0x234D}
    for _ = 1, 240 do
        if rb(0x73C) ~= 7 or rb(0xE3) ~= 1 then break end
        local screen = gui.gdscreenshot()
        local worldVisible = false
        for row=80,88 do
            for col=88,127 do
                local at=12+4*(256*row+col)
                if screen:byte(at+1)~=0 or screen:byte(at+2)~=0 or screen:byte(at+3)~=0 then
                    worldVisible = true
                    break
                end
            end
        end
        if worldVisible then
            for port=1,4 do
                local identity = choices[port]
                local alive = identity and rb(lives[identity])<128
                local pixels=portraitPixels(screen,port,true)
                local hash=5381
                local colored=false
                for i=1,#pixels do hash=(hash*33+pixels:byte(i))%4294967296 end
                for i=1,#pixels,4 do
                    if pixels:byte(i+1)~=0 or pixels:byte(i+2)~=0 or pixels:byte(i+3)~=0 then colored=true;break end
                end
                assert(colored==(alive==true),'Wrong ordered portrait '..context..' port '..port)
                if alive then
                    assert(hash==expectedHashes[identity],'Unstable life portrait '..context..' port '..port..' identity '..identity..' hash '..hash)
                    portraitFrameChecks=portraitFrameChecks+1
                end
                local address=addresses[port]
                assert(ppu.readbyte(address+2)==(alive and 0x29 or 0x24),'Wrong ordered life multiplier '..context..' port '..port)
                local digit=alive and math.min(rb(lives[identity])+1,99)%10 or 0x24
                assert(ppu.readbyte(address+5)==digit,'Wrong ordered life digit '..context..' port '..port)
            end
            if capture and not seen then shot(capture) end
            seen=true
        end
        frame()
    end
    assert(seen,'No visible intermission '..context)
    intermissionChecks=intermissionChecks+1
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

local spriteReferences = {}
local spriteChecks=0
local function verifySprite(slot, context, canonical)
    local base = 0x204+(slot-1)*32
    local pattern={}
    local chrBase=AND(rb(0x76D),8)~=0 and 0x1000 or 0
    local nonblank=0
    for addr=base,base+28,4 do
        local tile=rb(addr+1)
        if rb(addr)<240 and tile~=0xFC then
            local bytes={}
            for byte=0,15 do bytes[#bytes+1]=string.char(ppu.readbyte(chrBase+16*tile+byte)) end
            local bitmap=table.concat(bytes)
            if bitmap~=string.rep(string.char(0),16) then
                nonblank=nonblank+1
                pattern[#pattern+1]=string.char(AND(rb(addr+2),3))..bitmap
            end
        end
    end
    assert(nonblank>=2,'Missing gameplay sprite '..context..' slot '..slot)
    if canonical then
        local key=slot..':'..rb(forms[slot])
        local signature=table.concat(pattern)
        if spriteReferences[key] then
            assert(spriteReferences[key]==signature,'Gameplay sprite bitmap changed '..context..' slot '..slot)
        else spriteReferences[key]=signature end
    end
    spriteChecks=spriteChecks+1
end

local function verifyMotion(choices)
    local initial = savestate.create()
    savestate.save(initial)
    for port, slot in ipairs(choices) do
        savestate.load(initial)
        verifySprite(slot,'initial motion',true)
        local origin = {}
        for s = 1, 4 do origin[s] = position(s) end
        local startY, jumped = rb(y[slot]), false
        for _ = 1, 18 do
            frame({[port] = {right = true, A = true}})
            jumped = jumped or rb(y[slot]) < startY
        end
        verifySprite(slot,'jump',false)
        assert(position(slot) > origin[slot] and jumped, 'Movement/jump routed to the wrong character')
        for _, other in ipairs(choices) do
            if other ~= slot then
                assert(position(other) == origin[other], 'A second character answered this controller')
            end
        end
    end
    savestate.load(initial)
end

local function score(slot)
    local number = 0
    for digit = 0, 5 do number = number * 10 + rb(scoreDigits[slot] + digit) end
    return number
end

local function verifyHud(choices, context)
    local active = {}
    for _,slot in ipairs(choices) do active[slot]=true end
    local compact = rb(0x76F)>=2
    local labels = {0x2041,compact and 0x204F or 0x2061,0x2061,0x206F}
    local widths = compact and {13,12,13,12} or {14,14}
    local glyphs = {0x16,0x15,0x1D,0x19}
    for port,width in ipairs(widths) do
        local addr = labels[port]
        local slot = choices[port]
        if slot then
            assert(ppu.readbyte(addr)==glyphs[slot], 'HUD label '..context..' slot '..slot)
            local scoreBase=addr+(compact and 1 or 2)
            local display=0
            for i=0,5 do
                local digit=ppu.readbyte(scoreBase+i)
                assert(digit<=9,'HUD score non-digit '..context..' slot '..slot..' digit '..i..' value '..digit)
                display=display*10+digit
            end
            assert(display==10*score(slot),'HUD score '..context..' slot '..slot..' displayed '..display..' expected '..(10*score(slot)))
            local coinBase=compact and hudCoins[port] or 0x204D+(port-1)*32
            local value=ppu.readbyte(coinBase)*10+ppu.readbyte(coinBase+1)
            assert(value==rb(coins[slot]),'HUD coins '..context..' slot '..slot..' displayed '..value..' expected '..rb(coins[slot]))
        else
            for i=0,width-1 do
                assert(ppu.readbyte(addr+i)==0x24,'Absent HUD field '..context..' port '..port..' at '..string.format('%04x',addr+i))
            end
        end
    end
    for slot=1,4 do
        if not active[slot] then assert(score(slot)==0 and rb(coins[slot])==0,'Absent actor credited '..context..' slot '..slot) end
    end
end

local function verifyTimer(choices,label)
    local initial=savestate.create()
    savestate.save(initial)
    local function value() return 100*rb(0x7F8)+10*rb(0x7F9)+rb(0x7FA) end
    local address=rb(0x76F)>=2 and 0x207B or 0x207A
    local function display() return 100*ppu.readbyte(address)+10*ppu.readbyte(address+1)+ppu.readbyte(address+2) end
    local before=value()
    assert(display()==before,'Timer HUD stale at start '..label)
    idle(60)
    assert(before-value()>=2 and before-value()<=3,'Timer did not run at native rate '..label)
    assert(display()==value(),'Timer HUD stale during play '..label)
    savestate.load(initial)
end

local function verifyPause(choices,label)
    local initial=savestate.create()
    savestate.save(initial)
    for port=1,maxPorts do
        savestate.load(initial)
        press(port,'start')
        if port<=#choices then
            assert(AND(rb(0x76B),1)==1,'Pause rejected '..label..' port '..port)
            local timer={rb(0x7F8),rb(0x7F9),rb(0x7FA)}
            local pos={}
            for _,slot in ipairs(choices) do pos[slot]=position(slot) end
            for _=1,50 do frame({[port]={start=true,right=true,A=true}}) end
            assert(AND(rb(0x76B),1)==1,'Held Start unpaused '..label..' port '..port)
            for _,slot in ipairs(choices) do assert(position(slot)==pos[slot],'Motion while paused '..label) end
            assert(timer[1]==rb(0x7F8) and timer[2]==rb(0x7F9) and timer[3]==rb(0x7FA),'Timer while paused '..label)
            idle(5)
            press(port,'start')
            assert(AND(rb(0x76B),1)==0,'Resume rejected '..label..' port '..port)
            pauseChecks=pauseChecks+1
        else
            assert(AND(rb(0x76B),1)==0,'Inactive port paused '..label)
        end
    end
    savestate.load(initial)
end

local function waitFor(condition, limit)
    for _ = 1, limit do
        if condition() then return true end
        frame()
    end
    return condition()
end

local function verifyFixtures(choices, label)
    local wb = memory.writebyte
    local initial = savestate.create()
    savestate.save(initial)
    for port, slot in ipairs(choices) do
        savestate.load(initial)
        for _, other in ipairs(choices) do
            wb(xlo[other], other == slot and 96 or 24 + 12 * other)
        end
        idle(4)
        local context = label .. ' P' .. port .. ' character ' .. slot
        local tileX, tileY = rb(xlo[slot]), rb(y[slot]) + 24
        local tile = 0x500 + (rb(xhi[slot]) % 2) * 0xD0
            + (math.floor(tileY / 16) - 2) * 16 + math.floor(tileX / 16)
        local before = rb(coins[slot])
        local scoreBefore = score(slot)
        wb(tile, 0xC2)
        assert(waitFor(function() return rb(coins[slot]) == before + 1 end, 12), 'Coin ownership: ' .. context)
        idle(8)
        local coinField = rb(0x76F) < 2 and (0x204D + (port - 1) * 0x20) or hudCoins[port]
        local hud = ppu.readbyte(coinField + 1)
        assert(hud == before + 1, 'HUD ownership: ' .. context .. ' displayed ' .. hud)
        assert(score(slot) > scoreBefore, 'Score ownership: ' .. context)
        verifyHud(choices,context..' coin')
        for s=1,4 do if s~=slot then assert(score(s)==0 and rb(coins[s])==0,'Score or coin leaked '..context..' slot '..s) end end
        for _, other in ipairs(choices) do
            if other ~= slot then assert(rb(coins[other]) == 0, 'Coin leaked to a second actor: ' .. context) end
        end
        for _, kind in ipairs({0, 1}) do
            -- Introduce an emerged power-up at this character. The game
            -- owns contact, scoring, the transformation, and the animation.
            local powerup = {
                [0x14] = 1, [0x1B] = 0x2E, [0x2B] = 0x80, [0x141] = kind,
                [0x76] = rb(xhi[slot]), [0x92] = rb(xlo[slot]), [0xCA] = rb(y[slot]) + 8,
                [0xAE] = 1, [0x3DE] = 0, [0x485] = 0, [0x491] = 9, [0x3CA] = 0,
            }
            for address, value in pairs(powerup) do wb(address, value) end
            assert(waitFor(function() return rb(forms[slot]) == kind + 1 end, 24), 'Power-up ownership: ' .. context)
            assert(waitFor(function() return rb(tasks[slot]) == 8 end, 140), 'Transformation stalled: ' .. context)
            idle(4)
            verifySprite(slot,context..' form '..kind,false)
            verifyHud(choices,context..' form '..kind)
            for _, other in ipairs(choices) do
                if other ~= slot then assert(rb(forms[other]) == 0, 'Power-up leaked to a second actor: ' .. context) end
            end
        end
        press(port, 'B')
        local base = shotSlots[slot]
        assert(rb(base) ~= 0 or rb(base + 1) ~= 0, 'Wrong projectile owner: ' .. context)
        for _, other in ipairs(choices) do
            if other ~= slot then
                local otherBase = shotSlots[other]
                assert(rb(otherBase) == 0 and rb(otherBase + 1) == 0, 'Projectile leaked to a second actor: ' .. context)
            end
        end
        -- Also exercise intermissions after a fire-form death when requested.
        if os.getenv('SELECTOR_DEATH_FORM') ~= 'fire' then savestate.load(initial) end
        wb(yPage[slot], 2)
        wb(y[slot], 220)
        assert(waitFor(function() return rb(lives[slot]) == 1 end, 560), 'Death/life ownership: ' .. context)
        if #choices==1 then
            assert(waitFor(function() return rb(0x73C)==7 and rb(0xE3)==1 end,600),
                'Solo death intermission did not appear '..context)
            verifyLifeScreen(choices,context..' after death',label=='4' and 'lives-after-death' or nil)
            waitForPlay(choices, 0)
        else
            assert(rb(0xE2)==1 and rb(0xE3)==3 and rb(0xDF)==0,
                'Individual death reset or froze the party '..context)
            idle(8)
            verifyHud(choices,context..' after individual respawn')
        end
        assert(rb(lives[slot]) == 1 and rb(forms[slot]) == 0, 'Wrong respawn: ' .. context)
        for _, other in ipairs(choices) do
            if other ~= slot then assert(rb(lives[other]) == 2, 'Life lost by a second actor: ' .. context) end
        end
        assert(rb(0x7FF9 + slot) == port - 1, 'Mapping lost at respawn: ' .. context)
        byActor = byActor + 1
    end
    savestate.load(initial)
    byFixtures = byFixtures + 1
end

local function menuRules()
    emu.poweron()
    title()
    openMenu(1)
    press(4, 'A')
    press(1, 'start')
    assert(rb(0x7E81) == 0 and rb(0xE2) == 0, 'Inactive pad or invalid Start changed the menu')
    press(1, 'up')
    assert(rb(0x7E84) == 3, 'Up did not wrap to Peach')
    press(1, 'B')
    assert(rb(0x7E80) == 1 and rb(0x7E84) == 3 and rb(0x7E83) == 0, 'Unconfirmed B left menu')
    pulse({{start=true, select=true}})
    idle(140)
    title()
    openMenu(4)
    aim(2, 1)
    aim(3, 1)
    aim(4, 1)
    pulse({{A = true}, {A = true}, {A = true}, {A = true}})
    assert(rb(0x7E81) == 1 and rb(0x7E82) == 1, 'Simultaneous confirm should award Mario to P1')
    press(4, 'start')
    assert(rb(0x7E81) == 1 and rb(0xE2) == 0, 'Start accepted an incomplete party')
    pulse({{B = true}, {A = true}})
    assert(rb(0x7E81) == 2 and rb(0x7E82) == 1, 'Same-frame release did not free Mario for P2')
    press(2, 'B')
    assert(rb(0x7E81) == 0 and rb(0x7E82) == 0, 'Cancel did not unreserve Mario')
    log('menu_rules=ok')
end

local function gameOverAndRestart()
    local wb = memory.writebyte
    emu.poweron()
    title()
    openMenu(2)
    choose({4,3})
    press(1,'start')
    waitForPlay({4,3},0)
    idle(20)
    for _,slot in ipairs({4,3}) do
        wb(lives[slot],0)
        wb(yPage[slot],2)
        wb(y[slot],220)
    end
    assert(waitFor(function() return rb(0xE2)==3 end,700),'Game Over did not follow both final deaths')
    for _,slot in ipairs({4,3}) do assert(rb(lives[slot])==255,'Defeated actor retained lives') end
    idle(220)
    press(1,'start')
    title()
    for _=1,(4-rb(0x76F))%4 do press(1,'select');idle(17) end
    openMenu(1)
    choose({2})
    press(1,'start')
    waitForPlay({2},0)
    idle(20)
    verifyIdentity({2})
    verifyMotion({2})
    log('game_over_restart=ok')
end

local function gameplay(choices)
    local label = table.concat(choices, '-')
    emu.poweron()
    title()
    if label == '4-3-2-1' then shot('title') end
    openMenu(#choices)
    choose(choices)
    verifyMenu()
    if label == '4-3-2-1' then
        for slot, address in ipairs(markers) do
            address = address + 3 * (4 - slot)
            assert(ppu.readbyte(address) == 0x19 and ppu.readbyte(address + 1) == 5 - slot
                and ppu.readbyte(address + 2) == 0xCE, 'Marker alignment/ownership')
        end
        shot('selection-reversed')
    end
    press(#choices, 'start')
    assert(waitFor(function() return rb(0x73C)==7 and rb(0xE3)==1 end,260),'Life screen did not render '..label)
    verifyLifeScreen(choices,label..' start',captures[label] and 'lives-'..label or nil)
    waitForPlay(choices, 0)
    idle(20)
    verifyIdentity(choices)
    verifyHud(choices,label..' boot')
    verifyTimer(choices,label)
    verifyPause(choices,label)
    byBoot = byBoot + 1
    if captures[label] then shot('world-' .. label) end
    verifyMotion(choices)
    byRoute = byRoute + 1
    if runFixtures then verifyFixtures(choices, label) end
    log(label .. ' start=ok identities=ok lives=ok controls=ok' .. (runFixtures and ' fixtures=ok' or ''))
end

local function enumerate(count, choices, used)
    if #choices == count then gameplay(choices); return end
    for slot = 1, 4 do
        if not used[slot] then
            choices[#choices + 1], used[slot] = slot, true
            enumerate(count, choices, used)
            choices[#choices], used[slot] = nil, nil
        end
    end
end

local function runBonusFixtures()
    local bonusCount, before, currentParty, awarded = 0,nil,nil,{}
    local observing=false
    memory.registerexec(0xD3AA,function()
     if not observing or rb(0xD3AA)~=0x4C or rb(0xD3AB)~=0x80 then return end
     before={}
     for slot=1,4 do before[slot]=score(slot) end
    end)
    memory.registerexec(0xD3C5,function()
     if not observing or not before then return end
     local total=0
     for slot=1,4 do
      local diff=score(slot)-before[slot]
      assert(diff==0 or diff==5,'Unexpected bonus arithmetic')
      if diff~=0 then
       assert(currentParty[slot],'Bonus to absent identity '..slot)
       awarded[slot]=(awarded[slot] or 0)+1
      end
      total=total+diff
     end
     assert(total==5,'Incorrect total bonus '..total)
     bonusCount=bonusCount+1;before=nil
    end)
    local function testBonus(choices)
     local label=table.concat(choices,'-')
     emu.poweron();title();openMenu(#choices);choose(choices);press(1,'start')
     waitForPlay(choices,0);idle(20)
     verifyHud(choices,label..' initial')
     currentParty={};for _,slot in ipairs(choices) do currentParty[slot]=true end
     bonusCount=0;awarded={};before=nil
     local wb=memory.writebyte
     -- Introduce the native castle flag object (ID $31) at the countdown
     -- phase captured in a normal end-of-stage run. No score or HUD writes.
     local scene={
      [0x0F]=1,[0x16]=0x31,[0x740]=0,[0x746]=2,
      [0x71]=0,[0x8D]=200,[0xA9]=1,[0xC5]=128,
      [0x7F8]=0,[0x7F9]=3,[0x7FA]=0,
     }
     for a,v in pairs(scene) do wb(a,v) end
     observing=true
     assert(waitFor(function() return bonusCount>=12 end,60),'Native countdown not dispatched '..label..' ticks '..bonusCount)
     observing=false
     wb(0x746,5)
     idle(8)
     assert(bonusCount==12,'Unexpected bonus count')
     for _,slot in ipairs(choices) do
      assert(awarded[slot]==12/#choices,'Unequal bonus ownership '..label..' slot '..slot)
     end
     verifyHud(choices,label..' time bonus')
     byBoot=byBoot+1
     log(label..' native_bonus_ticks='..bonusCount..' HUD=ok')
    end
    local function all(n,choices,used)
     if #choices==n then testBonus(choices);return end
     for slot=1,4 do
      if not used[slot] then
       choices[#choices+1]=slot;used[slot]=true
       all(n,choices,used)
       choices[#choices]=nil;used[slot]=nil
      end
     end
    end

    for n=1,maxPorts do all(n,{}, {}) end
    assert(byBoot==(maxPorts==4 and 64 or 16))
    log('native_bonus_assignments='..byBoot)
end

emu.speedmode('maximum')
if os.getenv('SELECTOR_BONUS_ONLY')=='1' then
    runBonusFixtures()
else
if maxPorts==4 then menuRules() end
if os.getenv("SELECTOR_GAME_OVER")=="1" then gameOverAndRestart() end
for count = 1, maxPorts do enumerate(count, {}, {}) end
local expected = maxPorts==4 and 64 or 16
assert(byBoot == expected and byRoute == expected, 'Incomplete permutation enumeration')
log('starts=' .. byBoot .. ' routed=' .. byRoute .. ' pause_ports='..pauseChecks..' sprite_checks='..spriteChecks..' intermissions='..intermissionChecks..' portrait_frames='..portraitFrameChecks)
if runFixtures then log('fixture_assignments=' .. byFixtures .. ' actor_checks=' .. byActor) end
end
log('complete')
events:close()
emu.pause()
while true do emu.frameadvance() end
