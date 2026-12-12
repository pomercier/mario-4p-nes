-- Controlled native-room and enemy-rendering regressions.
-- All ordered, distinct identity assignments are chosen at the real menu.
-- Only fixture positioning/area setup is written; native routines perform
-- the bump, vine growth, climb, room loading, and enemy drawing.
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
local vineForm = tonumber(os.getenv('VINE_FORM') or '0')
local warpOnly = os.getenv('WARP_ONLY') == '1'
local maxPorts = tonumber(os.getenv('SELECTOR_MAX_PORTS') or '4')
local stagger = tonumber(os.getenv('VINE_CLIMB_STAGGER') or '0')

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
local function vine()
 for j=0,5 do if rb(0xF+j)~=0 and rb(0x16+j)==0x2F then return j end end
end
local function place(slot,x,yy)
 wb(xhi[slot],math.floor(x/256));wb(xlo[slot],x%256)
 wb(y[slot],yy);wb(yPage[slot],1);wb(vx[slot],0);wb(vy[slot],0xFC);wb(floats[slot],1)
end

local warpCases=0
local function warp(choices)
 local label=table.concat(choices,'-')
 log('warp begin '..label)
 boot(choices);loadLevel(choices,3,1,3)
 for _,s in ipairs(choices) do place(s,0x3E0+(s-1)*2,0x80);wb(vy[s],0) end
 local keys={};for i in ipairs(choices) do keys[i]={right=true,B=true} end
 for f=1,55 do frame(keys) end
 log('camera '..rb(0x71A)..':'..rb(0x71C))
 local base=savestate.create();savestate.save(base)
 local found=false
 local s=choices[1]
 for x=0,12,2 do
  for yy=0x58,0x80,4 do
   savestate.load(base)
   for _,p in ipairs(choices) do place(p,p==s and 1024+x or 1056,p==s and yy or 0xB0) end
   for f=1,15 do frame();if vine() then found=true;break end end
   if found then break end
  end
  if found then break end
 end
 assert(found,label..' failed actual block bump')
 idle(220)
 assert(rb(0x398)==2 and rb(0x399)==96,label..' failed native growth')
 local retained={}
 for _,p in ipairs(choices) do
  wb(forms[p],vineForm)
  local score={};for n=0,5 do score[#score+1]=rb(scores[p]+n) end
  retained[p]={coins=rb(coins[p]),score=table.concat(score,',')}
  place(p,1012,40);wb(vy[p],0)
 end
 for i in ipairs(choices) do keys[i]={up=true,right=true} end
 for f=1,25 do
  frame(keys)
  local all=true
  for i,s in ipairs(choices) do if rb(floats[s])==3 then keys[i]={} else all=false end end
  if all then break end
 end
 for _,s in ipairs(choices) do assert(rb(floats[s])==3,label..' failed contact '..s) end
 for i in ipairs(choices) do keys[i]={up=true} end
 local success,entered=false,false
 for f=1,700 do
  for port in ipairs(choices) do keys[port]={up=f>(port-1)*stagger} end
  frame(keys)
  if rb(0x71A)==0 and rb(0x758)==8 then entered=true end
  if entered and rb(0x750)==0x2F and rb(0x758)==0 and ready(choices,3,1) then success=true;break end
 end
 assert(success,label..' failed warp-room exit '..rb(0x750)..' '..rb(0x758)..' '..rb(0x398)..' '..rb(0x399))
 idle(80)
 verifyIdentity(choices)
 for _,p in ipairs(choices) do
  local score={};for n=0,5 do score[#score+1]=rb(scores[p]+n) end
  assert(rb(forms[p])==vineForm and rb(coins[p])==retained[p].coins and table.concat(score,',')==retained[p].score,label..' lost form or rewards')
 end
 log('entrances '..rb(0x752)..' '..rb(0x753)..' '..rb(0x1AC)..' '..rb(0x1AD)); assert(rb(0x752)==0 and rb(0x753)==0,label..' retained native entrance')
 assert(rb(0x398)==2 and rb(0x399)==96,label..' duplicate room vine')
 if label=='4-1' or label=='3' or label=='4-3-2-1' then shot('warp-'..label) end
 local check=savestate.create();savestate.save(check)
 for port,actor in ipairs(choices) do
  savestate.load(check)
  local ox,oy=position(actor),rb(y[actor])
  local others={}; for _,s in ipairs(choices) do others[s]=position(s) end
  local k={[port]={right=true}}
  for f=1,25 do frame(k) end
  log('motion '..actor..' '..ox..'/'..position(actor)..' y '..oy..'/'..rb(y[actor])..' task '..rb(tasks[actor]))
  assert(position(actor)>ox,label..' no right input for '..actor)
  if label=='4-1' and port==1 then shot('warp-separate-'..vineForm) end
  for _,s in ipairs(choices) do if s~=actor then assert(position(s)==others[s],label..' wrong controller after warp') end end
 end
 savestate.load(check)
 warpCases=warpCases+1
 log(label..' PASS actual bump, growth, contact, destination, lives and input')
end
local ref=assert(io.open(assert(os.getenv('ORIGINAL_ROM')),'rb'))
ref:seek('set',16+32768); local chr=assert(ref:read(4096));ref:close()
local pending,active={},false
local stats={}
local function pattern(t)
 local a={}
 for i=0,15 do a[#a+1]=string.char(ppu.readbyte(t*16+i)) end
 return table.concat(a)
end
local function native(t) return chr:sub(t*16+1,t*16+16) end
local function readRecord(a)
 return {rb(a),rb(a+1),rb(a+2),rb(a+3)}
end
local function recordKey(r) return table.concat(r,':') end
local tiles={}
memory.registerexec(0xFEF6,function()
 if not active then return end
 pending={}
 for j=0,5 do
  local b=rb(0x6220+j)
  if rb(0xF+j)~=0 and rb(0x16+j)==0x12 and b>=0x84 and b<=0xe8 then
   for i=0,20,4 do
    local r=readRecord(0x200+b+i)
    if r[1]<239 and r[2]~=0xFC then pending[#pending+1]=r;tiles[r[2]]=true;if math.abs(r[4]-(rb(0x8D+j)-rb(0x71C)))>10 then stats.bad=stats.bad+1 end end
   end
  end
 end
end)
memory.registerwrite(0x4014,function()
 if not active or #pending==0 then return end
 stats.frames=stats.frames+1
 local records={}
 for a=0x200,0x2fc,4 do records[#records+1]=readRecord(a) end
 for _,r in ipairs(pending) do
  stats.records=stats.records+1
  local index
  for j,v in ipairs(records) do if recordKey(r)==recordKey(v) then index=j;break end end
  if not index then stats.lost=stats.lost+1 else
   for y=r[1]+1,math.min(239,r[1]+8) do
    local preceding,total=0,0
    for j,v in ipairs(records) do if v[1]+1<=y and y<=v[1]+8 then
     total=total+1;if j<=index then preceding=preceding+1 end
    end end
    if preceding>8 then stats.clipped=stats.clipped+1;if total<=8 then stats.unexpected=stats.unexpected+1 end end
   end
   if pattern(r[2])~=native(r[2]) then stats.before=stats.before+1 end
  end
 end
end)
memory.registerexec(0xFF44,function()
 if not active then return end
 for _,r in ipairs(pending) do if pattern(r[2])~=native(r[2]) then stats.after=stats.after+1 end end
end)
local function placeEnemy(e,kind,state,x,y)
 wb(0xF+e,1);wb(0x16+e,kind);wb(0x26+e,state);wb(0x71+e,math.floor(x/256));wb(0x8D+e,x%256)
 wb(0xA9+e,1);wb(0xC5+e,y);wb(0x1E+e,2);wb(0x3F+e,0xF8);wb(0x58+e,0)
 wb(0x48C+e,0);wb(0x3D9+e,0)
end
local spinyCases=0
local function spiny(choices)
 local label=table.concat(choices,'-')
 boot(choices);loadLevel(choices,3,0,0)
 stats={frames=0,records=0,lost=0,clipped=0,unexpected=0,before=0,after=0,bad=0}
 tiles={};active=true
 local base=savestate.create();savestate.save(base)
 for _,state in ipairs({0,5}) do
  for _,height in ipairs({64,112,176}) do
   savestate.load(base);pending={}
   for _,s in ipairs(choices) do wb(xhi[s],0);wb(xlo[s],32+s*15);wb(y[s],0xB0);wb(yPage[s],1) end
   for f=1,60 do
    -- Native enemies use the real object routine; reset only scenario coordinates.
    for j=0,5 do wb(0xF+j,0) end
    for j=0,4 do placeEnemy(j,0x12,state,112+j*28,height+(j%2)*24) end
    frame()
   end
   if label=='4-1' or label=='4-3-2-1' then shot('spiny-'..label..'-'..state..'-'..height) end
  end
 end
 active=false
 assert(stats.frames>=350 and stats.records>=7000,label..' insufficient Spiny coverage')
 assert(stats.lost==0 and stats.bad==0 and stats.before==0 and stats.after==0 and stats.unexpected==0,label..' corruption: '..stats.lost..'/'..stats.bad..'/'..stats.before..'/'..stats.after)
 spinyCases=spinyCases+1
 local names={};for t in pairs(tiles) do names[#names+1]=string.format('%02x',t) end
 table.sort(names)
 log('spiny '..label..' '..stats.frames..' frames '..stats.records..' records lost='..stats.lost..' clipped='..stats.clipped..' wrong-before='..stats.before..' wrong-after='..stats.after..' wrong-owner='..stats.bad..' tiles='..table.concat(names,','))
end

emu.speedmode('maximum')
local function walk(n,choices,used)
    if #choices==n then warp(choices);if not warpOnly then spiny(choices) end;return end
    for slot=1,4 do
        if not used[slot] then
            choices[#choices+1]=slot;used[slot]=true
            walk(n,choices,used)
            used[slot]=nil; choices[#choices]=nil
        end
    end
end
for count=1,maxPorts do walk(count,{},{});end
local expected = maxPorts==4 and 64 or 16
assert(warpCases==expected and spinyCases==(warpOnly and 0 or expected))
log('warp_cases='..warpCases..' spiny_cases='..spinyCases)
log('complete');events:close();emu.pause();while true do emu.frameadvance() end
