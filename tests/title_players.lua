-- Count the actual visible sprite rows after each menu selection, including wrap.
local out=os.getenv('AUDIT_OUT');local rb=memory.readbyte
local events=assert(io.open(out..'/events.txt','w'));local failures=0
local function adv(n,buttons)
 for i=1,n do joypad.set(1,buttons or {});emu.frameadvance() end
end
emu.speedmode('maximum');emu.poweron();adv(200)
for selection=1,9 do
 if selection>1 then adv(1,{select=true});adv(20) end
 local expected=(selection-1)%4+1;local counts,boxes={},{}
 for player=0,3 do
  local count,left,right=0,256,-1
  for addr=0x204+player*32,0x220+player*32,4 do
   if rb(addr)<240 and rb(addr+1)~=0xFC then
    count=count+1;left=math.min(left,rb(addr+3));right=math.max(right,rb(addr+3)+7)
   end
  end
  counts[#counts+1]=count;boxes[#boxes+1]={left,right}
 end
 local ok=rb(0x76F)==expected-1
 for p,count in ipairs(counts) do ok=ok and (p<=expected and count==4 or p>expected and count==0) end
 local gaps={}
 for player=2,expected do
  local gap=boxes[player][1]-boxes[player-1][2]-1;gaps[#gaps+1]=gap
  ok=ok and gap>=8
 end
 events:write('selection_'..selection..'='..tostring(ok)..' players='..expected..' sprites='..table.concat(counts,',')..' gaps='..table.concat(gaps,',')..'\n');events:flush()
 if not ok then failures=failures+1 end
 local file=assert(io.open(out..'/selection_'..selection..'.gd','wb'));file:write(gui.gdscreenshot());file:close()
end
if failures>0 then events:write('ERROR menu_player_cases='..failures..'\n') end
events:write('complete\n');events:close();emu.pause();while true do emu.frameadvance() end
