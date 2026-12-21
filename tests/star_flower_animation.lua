-- Verify Star mode and Fire Flower palette animation across all 16 (star, flower)
-- player permutations, all 3 forms, and non-star partner palette preservation.
local out = assert(os.getenv('AUDIT_OUT'))
local events = assert(io.open(out .. '/events.txt', 'w'))
local rb, wb = memory.readbyte, memory.writebyte
local xlo = {0x8B, 0x8C, 0x17E, 0x17F}
local xhi = {0x6F, 0x70, 0x17C, 0x17D}
local y = {0xC3, 0xC4, 0x182, 0x183}
local tasks = {0x0C, 0x0D, 0x170, 0x171}
local forms = {0xE5, 0xE6, 0x184, 0x185}
local stars = {0x79A, 0x79B, 0x1B8, 0x1B9}
local normal_pal = {0, 1, 2, 2}
local names = {'Mario', 'Luigi', 'Toad', 'Peach'}

local function log(m)
    events:write(m .. '\n')
    events:flush()
end

local function frame(input)
    for p = 1, 4 do joypad.set(p, input and input[p] or {}) end
    emu.frameadvance()
end
local function idle(n) for _ = 1, n do frame() end end
local function pulse(input) frame(input); idle(4) end
local function press(port, btn) pulse({[port] = {[btn] = true}}) end

-- Boot to 4P play
for _ = 1, 540 do
    if rb(0xE2) == 0 and rb(0xE3) == 3 then break end
    frame()
end
for _ = 1, 3 do press(1, 'select'); idle(17) end
press(1, 'start'); idle(10)
pulse({[1]={A=true}, [2]={A=true}, [3]={A=true}, [4]={A=true}})
press(1, 'start')
for _ = 1, 700 do
    if rb(0xE2) == 1 and rb(0xE3) == 3 and rb(0x0C) == 8 then break end
    frame()
end
idle(10)
log(string.format('BOOTED: E2=%02X E3=%02X 0C=%02X x=%02X,%02X,%02X,%02X y=%02X,%02X,%02X,%02X',
    rb(0xE2), rb(0xE3), rb(0x0C), rb(xlo[1]), rb(xlo[2]), rb(xlo[3]), rb(xlo[4]),
    rb(y[1]), rb(y[2]), rb(y[3]), rb(y[4])))
wb(xlo[1], 0x30); wb(xlo[2], 0x60); wb(xlo[3], 0x90); wb(xlo[4], 0xC0)
for p = 1, 4 do wb(forms[p], 1) end
for e = 0, 4 do wb(0x0F + e, 0) end
idle(5)

local base = savestate.create()
savestate.save(base)

local function spawn_powerup(p, kind)
    wb(0x0014, 1); wb(0x001B, 0x2E); wb(0x002B, 0x80)
    wb(0x0043, 0); wb(0x005C, 0)
    wb(0x0141, kind) -- 0=mushroom, 1=flower, 2=star
    wb(0x0076, rb(xhi[p])); wb(0x0092, rb(xlo[p]))
    wb(0x00CA, rb(y[p]) + 8); wb(0x00AE, 1)
    wb(0x03DE, 0); wb(0x0485, 0); wb(0x0491, 9)
end

local function get_oam_pal(p)
    local px = (rb(xlo[p]) - rb(0x71C)) % 256
    local py = rb(y[p])
    for s = 0, 63 do
        local sy = rb(0x200 + s*4)
        local sx = rb(0x203 + s*4)
        local sa = rb(0x202 + s*4)
        if sy < 0xF0 and math.abs(sx - px) <= 12 and math.abs(sy - py) <= 24 then
            return sa % 4
        end
    end
    return -1
end

local function count_keys(t)
    local c = 0
    for _ in pairs(t) do c = c + 1 end
    return c
end

local passed = 0

-- 1. All 16 (star_player, flower_player) permutations (12 distinct + 4 same-player)
for sp = 1, 4 do
    for fp = 1, 4 do
        savestate.load(base)
        frame()
        -- Verify normal palettes before star
        for q = 1, 4 do
            local pal = get_oam_pal(q)
            assert(pal == normal_pal[q],
                string.format('Initial normal pal mismatch for %s: got %d expected %d', names[q], pal, normal_pal[q]))
        end
        -- Give sp a real Star via native powerup
        spawn_powerup(sp, 2)
        -- Wait until star timer is active
        local got_star = false
        for _ = 1, 25 do
            frame()
            if rb(stars[sp]) > 0 then got_star = true; break end
        end
        assert(got_star, 'Star pickup failed for ' .. names[sp])
        idle(2)

        -- Pre-flower: sp must cycle all 4 palettes, non-star players must keep normal palette
        local pre_sp = {}
        for _ = 1, 16 do
            frame()
            local pal = get_oam_pal(sp)
            assert(pal >= 0, 'Missing OAM for ' .. names[sp])
            pre_sp[pal] = true
            for q = 1, 4 do
                if q ~= sp then
                    local qp = get_oam_pal(q)
                    assert(qp == normal_pal[q],
                        string.format('Pre-flower partner %s pal=%d (expected %d) while %s has Star',
                            names[q], qp, normal_pal[q], names[sp]))
                end
            end
        end
        assert(count_keys(pre_sp) == 4,
            string.format('Pre-flower Star animation failed for %s: saw %d palettes', names[sp], count_keys(pre_sp)))

        -- Spawn Fire Flower on fp
        spawn_powerup(fp, 1)
        local saw_df = false
        local dur_sp, dur_fp = {}, {}
        for _ = 1, 90 do
            frame()
            if rb(0xDF) ~= 0 then
                saw_df = true
                dur_sp[get_oam_pal(sp)] = true
                dur_fp[get_oam_pal(fp)] = true
                for q = 1, 4 do
                    if q ~= sp and q ~= fp then
                        local qp = get_oam_pal(q)
                        assert(qp == normal_pal[q],
                            string.format('During-flower bystander %s pal=%d (expected %d) sp=%s fp=%s',
                                names[q], qp, normal_pal[q], names[sp], names[fp]))
                    end
                end
            elseif saw_df then
                break
            end
        end
        assert(saw_df, string.format('Fire Flower freeze never triggered for sp=%s fp=%s (fm=%d st=%02X p14=%02X p2B=%02X pX=%02X pY=%02X fX=%02X fY=%02X)',
            names[sp], names[fp], rb(forms[fp]), rb(tasks[fp]), rb(0x14), rb(0x2B), rb(0x92), rb(0xCA), rb(xlo[fp]), rb(y[fp])))
        assert(rb(0xDF) == 0, 'DF did not return to 0')
        assert(rb(forms[fp]) == 2, 'fp did not become Fire')
        assert(rb(tasks[fp]) == 8, 'fp did not return to state 8')
        assert(rb(stars[sp]) > 0, 'sp star timer was lost')
        assert(count_keys(dur_sp) == 4,
            string.format('During-flower Star animation stopped for %s (fp=%s): saw %d palettes',
                names[sp], names[fp], count_keys(dur_sp)))
        assert(count_keys(dur_fp) == 4,
            string.format('During-flower transform animation failed for %s (sp=%s): saw %d palettes',
                names[fp], names[sp], count_keys(dur_fp)))

        -- Post-flower: sp must STILL cycle all 4 palettes, and all others (including fp!) keep normal palette
        idle(2)
        local post_sp = {}
        for _ = 1, 16 do
            frame()
            post_sp[get_oam_pal(sp)] = true
            for q = 1, 4 do
                if q ~= sp then
                    local qp = get_oam_pal(q)
                    assert(qp == normal_pal[q],
                        string.format('Post-flower %s pal=%d (expected %d) sp=%s fp=%s',
                            names[q], qp, normal_pal[q], names[sp], names[fp]))
                end
            end
        end
        assert(count_keys(post_sp) == 4,
            string.format('Post-flower Star animation stopped for %s (fp=%s): saw %d palettes',
                names[sp], names[fp], count_keys(post_sp)))

        -- Expire Star timer cleanly and verify sp returns to normal palette
        wb(stars[sp], 1)
        for _ = 1, 30 do
            frame()
            if rb(stars[sp]) == 0 then break end
        end
        assert(rb(stars[sp]) == 0, 'Star timer did not expire')
        idle(2)
        for q = 1, 4 do
            local qp = get_oam_pal(q)
            assert(qp == normal_pal[q],
                string.format('Post-expire %s pal=%d (expected %d) sp=%s fp=%s',
                    names[q], qp, normal_pal[q], names[sp], names[fp]))
        end
        passed = passed + 1
        log(string.format('PASS %02d/16: sp=%s fp=%s pre=4 dur_sp=4 dur_fp=4 post=4 expire=ok',
            passed, names[sp], names[fp]))
    end
end

-- 2. Test Small (0) and Fire (2) forms for Toad & Peach Star + Fire Flower
for _, sp in ipairs({3, 4}) do
    for _, sf in ipairs({0, 2}) do
        savestate.load(base)
        frame()
        wb(forms[sp], sf)
        idle(2)
        wb(stars[sp], 0x23)
        idle(2)
        spawn_powerup(1, 1)
        local saw_df = false
        for _ = 1, 90 do
            frame()
            if rb(0xDF) ~= 0 then saw_df = true elseif saw_df then break end
        end
        idle(2)
        local post_sp = {}
        for _ = 1, 16 do frame(); post_sp[get_oam_pal(sp)] = true end
        assert(count_keys(post_sp) == 4,
            string.format('Form %d Star animation failed for %s: saw %d', sf, names[sp], count_keys(post_sp)))
        passed = passed + 1
        log(string.format('PASS form=%d sp=%s fp=Mario post=4', sf, names[sp]))
    end
end

log(string.format('ALL_PASSED=%d', passed))
events:close()
emu.exit()
