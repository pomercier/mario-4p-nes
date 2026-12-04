-- Real movement and native renderer, one moving player at a time.
local out=os.getenv('AUDIT_OUT');local rb,wb=memory.readbyte,memory.writebyte
local events=assert(io.open(out..'/events.txt','w'));
local captures=assert(io.open(out..'/captures.csv','w'));captures:write('form,player,pose,x,y,bank,file\n');local active,updates=false,0
memory.registerexec(0xACBF,function() if active then updates=updates+1 end end)
local function adv(n,inputs)
 for i=1,n do for p=1,4 do joypad.set(p,inputs and inputs[p] or {}) end;emu.frameadvance() end
end
local function shot(name)
 local file=assert(io.open(out..'/'..name..'.gd','wb'));file:write(gui.gdscreenshot());file:close()
end
emu.speedmode('maximum');emu.poweron();adv(120)
for attempt=1,16 do
 if rb(0x76F)==3 then break end
 joypad.set(1,{select=true});emu.frameadvance();adv(20)
end
assert(rb(0x76F)==3,'Four-player selection was not registered')
adv(1,{[1]={start=true}});adv(40)
for i=1,400 do if rb(0xE2)==1 and rb(0xE3)==3 and rb(0x0C)==8 then break end;adv(1) end
adv(20);assert(rb(0xE3)==3,'Gameplay not reached')
local initial=savestate.create();savestate.save(initial);local failures=0
local pose={0x45D,0x45E,0x196,0x197};local xpos={0x8B,0x8C,0x17E,0x17F}
for form=0,2 do for player=1,4 do
 savestate.load(initial)
 for _,addr in ipairs({0xE5,0xE6,0x184,0x185}) do wb(addr,form) end
 local stationary=0
 for i,addr in ipairs(xpos) do if i~=player then wb(addr,176+stationary*24);stationary=stationary+1 end end
 -- Start the moving actor far enough from the right edge for a full cycle.
 wb(xpos[player],32);adv(8)
 local seen,ordered,bitmaps={},{},{};local previous=nil;local transitions=0;local start=rb(xpos[player]);updates=0;active=true
 for frame=1,110 do
  adv(1,{[player]={right=true}})
  if updates>=8 then
   local key=rb(pose[player])
   if previous and key~=previous then transitions=transitions+1 end
   if key==previous and not seen[key] then
    seen[key]=true;ordered[#ordered+1]=key
    local name='form_'..form..'_p'..player..'_pose_'..key;shot(name)
    local pattern={};local oam=0x204+(player-1)*32;local y=255
    local base=AND(rb(0x76D),8)~=0 and 0x1000 or 0
    for addr=oam,oam+28,4 do if rb(addr)<240 and rb(addr+1)~=0xFC then
     y=math.min(y,rb(addr));pattern[#pattern+1]=string.char(rb(addr+2))
     for byte=0,15 do pattern[#pattern+1]=string.char(ppu.readbyte(base+rb(addr+1)*16+byte)) end
    end end
    bitmaps[table.concat(pattern)]=true
    local bank=player>=3 and rb(0x1C6+player-3) or -1
    captures:write(string.format('%d,%d,%d,%d,%d,%d,%s.png\n',form,player,key,rb(xpos[player]),y,bank,name))
   end
  end
  previous=rb(pose[player])
  if updates>=66 then break end
 end
 active=false
 local bitmap_count=0;for _ in pairs(bitmaps) do bitmap_count=bitmap_count+1 end
 local ok=transitions>=5 and bitmap_count>=3 and #ordered>=3 and rb(xpos[player])~=start
 events:write('form_'..form..'_p'..player..'_walk='..tostring(ok)..' poses='..table.concat(ordered,',')..' transitions='..transitions..' bitmaps='..bitmap_count..' updates='..updates..'\n');events:flush()
 if not ok then failures=failures+1 end
end end
if failures>0 then events:write('ERROR frozen_walk_cases='..failures..'\n') end
captures:close();events:write('complete\n');events:close();emu.pause();while true do emu.frameadvance() end
