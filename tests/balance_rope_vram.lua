-- Compare the live balance-rope queue, register contract and cost.
-- The replay fixture loads both linked platforms from the real stage.
local out = assert(os.getenv('AUDIT_OUT'))
local fixture = assert(os.getenv('PLATFORM_ROPE_FIXTURE'))
local bank = assert(tonumber(os.getenv('PLATFORM_CODE_BANK')))
local log = assert(io.open(out .. '/rope-vram.csv', 'w'))
local start, stack, writes
local rb = memory.readbyte
local reg = memory.getregister

log:write('cycles,a,x,y,p,stack_delta,scratch,packet_writes\n')
memory.registerexec(0xD576, function()
    if rb(0xC000) ~= bank then return end
    start = debugger.getcyclescount()
    stack = reg('s')
    writes = {}
end)

memory.registerwrite(0x0300, 43, function(address)
    if writes then
        writes[#writes + 1] = string.format('%04x=%02x', address, rb(address))
    end
end)

memory.registerexec(0xD600, function()
    if not start or rb(0xC000) ~= bank then return end
    log:write(string.format('%d,%d,%d,%d,%d,%d,%02x%02x%02x,%s\n',
        debugger.getcyclescount() - start + 6, reg('a'), reg('x'), reg('y'),
        reg('p'), reg('s') - stack, rb(0), rb(1), rb(2), table.concat(writes, ' ')))
    log:flush()
    start, stack, writes = nil, nil, nil
end)
assert(loadfile(fixture))()
