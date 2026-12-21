-- Comprehensive regression test for cloud bonus areas (2-1, 3-1, 5-2, 6-2):
-- 1. Cloud lift ($2A) activation and horizontal carry for all characters (Pair A & Pair B).
-- 2. Cloud bonus pit exit (no death, no life loss, ScrollLock stays open while teammates
--    remain on screen, clean fall-from-sky return to the parent level once all living
--    actors exit).
-- 3. Ordinary pit death in non-cloud areas remains intact.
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
local vx = {0x3D, 0x3E, 0x178, 0x179}
local vy = {0x56, 0x57, 0x17A, 0x17B}
local floats = {0x24, 0x25, 0x176, 0x177}

local function log(s)
    events:write(s .. '\n')
    events:flush()
end

local function frame(inp)
    for p = 1, 4 do joypad.set(p, inp and inp[p] or {}) end
    emu.frameadvance()
end

local function idle(n)
    for _ = 1, n do frame() end
end

local function pulse(inp)
    frame(inp)
    idle(4)
end

local function press(port, btn)
    pulse({[port] = {[btn] = true}})
end

local function title()
    for _ = 1, 540 do
        if rb(0xE2) == 0 and rb(0xE3) == 3 then return end
        frame()
    end
    error('Title never became playable')
end

local function boot(choices)
    emu.poweron()
    title()
    for _ = 1, #choices - 1 do
        press(1, 'select')
        idle(17)
    end
    assert(rb(0x76F) == #choices - 1, 'Wrong player count')
    press(1, 'start')
    idle(10)
    for port, slot in ipairs(choices) do
        for _ = 1, (slot - 1 - rb(0x7E83 + port)) % 4 do press(port, 'down') end
    end
    local confirms = {}
    for port in ipairs(choices) do confirms[port] = {A = true} end
    pulse(confirms)
    press(1, 'start')
    for _ = 1, 700 do
        local ready = rb(0xE2) == 1 and rb(0xE3) == 3 and rb(0xE4) == 0 and rb(0x75C) == 0
        for _, slot in ipairs(choices) do ready = ready and rb(tasks[slot]) == 8 end
        if ready then
            idle(10)
            return
        end
        frame()
    end
    error('Selected party did not become playable')
end

local function enterCloudArea(choices, world, level, areaNum, cloudPtr)
    wb(0xE4, world)
    wb(0x75C, level)
    wb(0x761, areaNum)
    wb(0x750, cloudPtr)
    wb(0x0A, 1)
    wb(0x74E, 0)
    wb(0x752, 2); wb(0x753, 2); wb(0x1AC, 2); wb(0x1AD, 2)
    wb(0x758, 8)
    wb(0x757, 1)
    wb(0xE3, 0)
    wb(0x769, 1)
    for _ = 1, 500 do
        frame()
        local ready = rb(0xE2) == 1 and rb(0xE3) == 3 and rb(0x758) == 0
        for _, s in ipairs(choices) do ready = ready and rb(tasks[s]) == 8 end
        if ready then
            idle(10)
            return
        end
    end
    error(string.format('Failed to enter cloud area %02X for world %d-%d', cloudPtr, world + 1, level + 1))
end

local function findCloudPlatform()
    for s = 0, 5 do
        if rb(0x0F + s) ~= 0 and rb(0x16 + s) == 0x2A then
            return s
        end
    end
    return nil
end

local function verifyCloudCase(choices, world, level, areaNum, cloudPtr, expectedReturnArea, label)
    enterCloudArea(choices, world, level, areaNum, cloudPtr)
    assert(rb(0x743) == 3, label .. ': CloudTypeOverride ($0743) should be 3, got ' .. rb(0x743))
    assert(rb(0x759) == 0, label .. ': timer expired flag should be 0')
    assert(rb(0x750) == expectedReturnArea,
        string.format('%s: expected return area %02X, got %02X', label, expectedReturnArea, rb(0x750)))

    -- Walk right until the $2A cloud platform spawns and is well inside the screen
    local keys = {}
    for port in ipairs(choices) do keys[port] = {right = true} end
    local plat = nil
    for _ = 1, 160 do
        frame(keys)
        plat = findCloudPlatform()
        if plat then
            local cam = 256 * rb(0x71A) + rb(0x71C)
            local pxNow = 256 * rb(0x71 + plat) + rb(0x8D + plat)
            if pxNow < cam + 180 then break end
        end
    end
    assert(plat ~= nil, label .. ': $2A cloud platform never spawned')
    assert(rb(0x3F + plat) == 0, label .. ': $2A platform should start stationary')

    -- Place ALL active characters on the cloud platform with zero horizontal velocity
    local px = 256 * rb(0x71 + plat) + rb(0x8D + plat)
    local py = rb(0xC5 + plat)
    for _, s in ipairs(choices) do
        wb(xhi[s], math.floor((px + 12) / 256))
        wb(xlo[s], (px + 12) % 256)
        wb(yPage[s], 1)
        wb(y[s], py - 32)
        wb(vx[s], 0)
        wb(vy[s], 0)
        wb(floats[s], 0)
    end

    -- Verify platform activates ($3F,X = $10) and advances right, carrying all passengers
    local startPlatX = px
    local startPlayerX = {}
    for _, s in ipairs(choices) do startPlayerX[s] = 256 * rb(xhi[s]) + rb(xlo[s]) end
    for f = 1, 60 do
        frame()
        if f == 2 then
            assert(rb(0x3F + plat) == 0x10,
                string.format('%s: $2A platform failed to activate (vx=%02X)', label, rb(0x3F + plat)))
        end
    end
    local endPlatX = 256 * rb(0x71 + plat) + rb(0x8D + plat)
    local platDx = endPlatX - startPlatX
    assert(platDx >= 55 and platDx <= 62,
        string.format('%s: $2A platform moved %d px in 60 frames (expected ~59)', label, platDx))
    for _, s in ipairs(choices) do
        local pDx = (256 * rb(xhi[s]) + rb(xlo[s])) - startPlayerX[s]
        assert(pDx >= 50,
            string.format('%s: player %d not carried by $2A platform (dx=%d)', label, s, pDx))
    end

    -- Now test staggered cloud bonus exit: drop players one by one into the bottom!
    local livesBefore = {}
    for _, s in ipairs(choices) do livesBefore[s] = rb(lives[s]) end

    for idx, s in ipairs(choices) do
        wb(yPage[s], 1)
        wb(y[s], 0xE8)
        wb(vy[s], 2)
        wb(floats[s], 1)
        if idx < #choices then
            -- Wait 100 frames while teammates remain on the cloud:
            -- fallen player must NOT die, must NOT lose a life, ScrollLock must stay 0!
            for _ = 1, 100 do
                frame()
                assert(rb(lives[s]) == livesBefore[s],
                    string.format('%s: player %d died during cloud bonus exit (lives %02X -> %02X)',
                        label, s, livesBefore[s], rb(lives[s])))
                assert(rb(0x62D1) == 0,
                    string.format('%s: local death pending (%02X) during cloud exit', label, rb(0x62D1)))
                assert(rb(0x723) == 0,
                    string.format('%s: ScrollLock ($0723) locked while teammate still on cloud', label))
                assert(rb(0x743) == 3,
                    string.format('%s: exited cloud bonus prematurely before all players jumped', label))
            end
        end
    end

    -- After the last living player drops off, the cloud bonus must end cleanly and return to parent area
    local returned = false
    for _ = 1, 450 do
        frame()
        for _, s in ipairs(choices) do
            assert(rb(lives[s]) == livesBefore[s],
                string.format('%s: player %d lost a life on cloud exit (lives %02X -> %02X)',
                    label, s, livesBefore[s], rb(lives[s])))
        end
        assert(rb(0x62D1) == 0, label .. ': local death triggered during cloud exit')
        if rb(0x743) == 0 and rb(0xE4) == world and rb(0x75C) == level and rb(0xE2) == 1 and rb(0xE3) == 3 then
            local allReady = true
            for _, s in ipairs(choices) do
                if rb(tasks[s]) ~= 8 then allReady = false end
            end
            if allReady then
                returned = true
                break
            end
        end
    end
    assert(returned, string.format('%s: failed to return to parent level %d-%d (cloud=%d area=%02X mode=%d task=%d)',
        label, world + 1, level + 1, rb(0x743), rb(0x750), rb(0xE2), rb(0xE3)))

    -- Wait a few frames and verify all characters land/play normally with no deaths
    idle(40)
    for _, s in ipairs(choices) do
        assert(rb(lives[s]) == livesBefore[s], label .. ': lost life after returning to parent area')
        assert(rb(tasks[s]) == 8, label .. ': player ' .. s .. ' not playable after return')
    end
    log(string.format('PASS %s (plat_dx=%d return=%02X)', label, platDx, rb(0x750)))
end

-- All 15 non-empty character subsets in World 2-1 cloud bonus ($2B -> returns to $28)
local allSubsets = {
    {1}, {2}, {3}, {4},
    {1, 2}, {1, 3}, {1, 4}, {2, 3}, {2, 4}, {3, 4},
    {1, 2, 3}, {1, 2, 4}, {1, 3, 4}, {2, 3, 4},
    {1, 2, 3, 4},
    -- Also reversed controller orderings
    {4, 3, 2, 1}, {3, 1},
}

local passed = 0
for _, choices in ipairs(allSubsets) do
    local name = '2-1_' .. table.concat(choices, '-')
    boot(choices)
    verifyCloudCase(choices, 1, 0, 0, 0x2B, 0x28, name)
    passed = passed + 1
end

-- Also test ALL other similar cloud bonus zones in SMB1 across representative 1P/2P/4P parties:
-- World 3-1 ($34 -> $24), World 5-2 ($2B -> $31), World 6-2 ($34 -> $23)
local otherZones = {
    {world = 2, level = 0, area = 0, cloud = 0x34, ret = 0x24, tag = '3-1'},
    {world = 4, level = 1, area = 1, cloud = 0x2B, ret = 0x31, tag = '5-2'},
    {world = 5, level = 1, area = 1, cloud = 0x34, ret = 0x23, tag = '6-2'},
}
local zoneParties = {{3}, {3, 4}, {1, 3}, {1, 2, 3, 4}}
for _, choices in ipairs(zoneParties) do
    boot(choices)
    for _, z in ipairs(otherZones) do
        local name = z.tag .. '_' .. table.concat(choices, '-')
        verifyCloudCase(choices, z.world, z.level, z.area, z.cloud, z.ret, name)
        passed = passed + 1
    end
end

-- Regression check: ordinary pit death in World 2-1 main area ($0743 == 0) still kills individually in 2P+
boot({1, 3})
wb(0xE4, 1); wb(0x75C, 0); wb(0x761, 0); wb(0x750, 0x28)
wb(0x0A, 1); wb(0x74E, 0); wb(0x752, 0); wb(0x753, 0); wb(0x758, 0); wb(0x757, 1); wb(0xE3, 0); wb(0x769, 1)
for _ = 1, 400 do
    frame()
    if rb(0xE2) == 1 and rb(0xE3) == 3 and rb(tasks[1]) == 8 and rb(tasks[3]) == 8 then break end
end
idle(10)
assert(rb(0x743) == 0, 'Expected non-cloud area for pit regression')
local l3 = rb(lives[3])
wb(yPage[3], 1); wb(y[3], 0xE8); wb(vy[3], 2); wb(floats[3], 1)
local died = false
for _ = 1, 60 do
    frame()
    if rb(lives[3]) == (0x80 + l3 - 1) and rb(0x62D1) ~= 0 then
        died = true
        break
    end
end
assert(died, 'Ordinary pit death in non-cloud 2-1 stopped triggering individual death')
passed = passed + 1
log('PASS non_cloud_pit_death_regression')

log(string.format('ALL %d CLOUD BONUS CASES PASSED', passed))
log('complete')
events:close()
