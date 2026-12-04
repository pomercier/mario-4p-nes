-- Diagnostic native-area starts. Only world/area/form setup writes RAM.
-- No enemy/projectile removal, spawning, invulnerability, or collision bypass.
-- Neither these starts nor the fixed command pattern prove level completion.
local out=os.getenv('AUDIT_OUT');local rb,wb=memory.readbyte,memory.writebyte
local events=assert(io.open(out..'/events.txt','w'));local csv=assert(io.open(out..'/levels.csv','w'))
local trace=assert(io.open(out..'/actors.csv','w'))
local worldTrace
if os.getenv('BENCH_TRACE_WORLD')=='1' then
 worldTrace=assert(io.open(out..'/world.csv','w'))
 worldTrace:write('case,update,enemy_and_projectile_bytes\n')
end
local staggered=os.getenv('BENCH_INPUT_PROFILE')=='staggered'
local completeBoundary=os.getenv('BENCH_COMPLETE_BOUNDARY')=='1'
csv:write('world,level,pointer,area_type,form,pattern,updates,hardware_frames,missed_updates,average_core_cycles,max_core_cycles,enemy_active_updates,max_enemies,fireball_active_updates,max_fireballs,end_reason,min_stack_pointer,saved_bbox_stack_writes\n')
trace:write('case,update,camera,p1x,p2x,p3x,p4x,p1y,p2y,p3y,p4y,p1state,p2state,p3state,p4state,p1form,p2form,p3form,p4form,p1lives,p2lives,p3lives,p4lives,p1task,p2task,p3task,p4task\n')
local xs={0x8B,0x8C,0x17E,0x17F};local xh={0x6F,0x70,0x17C,0x17D};local yy={0xC3,0xC4,0x182,0x183}
local tasks={0xC,0xD,0x170,0x171};local forms={0xE5,0xE6,0x184,0x185};local lives={0x75A,0x75B,0x1AE,0x1AF};local states={0x24,0x25,0x176,0x177}
local active=false;local updates,globalUpdates=0,0;local startCycles,total,maxCycles=0,0,0
local lagged,enemyUpdates,maxEnemies,fireUpdates,maxFire=0,0,0,0,0
local minSP,bboxWrites=255,0;local caseName='setup';local pattern='stationary'
local caseWorld,caseLevel,caseLimit,terminal,finished
local profile_csv=assert(io.open(out..'/profile.csv','w'));profile_csv:write('case,routine,calls,average_cycles,max_cycles\n')
local stats,starts={},{}
local profile=os.getenv('AUDIT_PROFILE')
local exclusiveFile,exclusiveStats,intervals,callStarts
if os.getenv('BENCH_EXCLUSIVE_PROFILE')=='1' then
 exclusiveFile=assert(io.open(out..'/exclusive_profile.csv','w'))
 exclusiveFile:write('case,pacing,routine,calls,inclusive_cycles,exclusive_cycles\n')
end

local function accountCalls(missed)
 table.sort(intervals,function(a,b)
  if a.first~=b.first then return a.first<b.first end
  if a.last~=b.last then return a.last>b.last end
  return a.name<b.name
 end)
 local stack={}
 local function finishCall()
  local call=table.remove(stack)
  local elapsed=call.last-call.first
  local key=(missed>0 and 'missed,' or 'on_time,')..call.name
  local stat=exclusiveStats[key] or {calls=0,inclusive=0,exclusive=0}
  exclusiveStats[key]=stat
  stat.calls=stat.calls+1;stat.inclusive=stat.inclusive+elapsed
  stat.exclusive=stat.exclusive+elapsed-call.children
  local parent=stack[#stack]
  if parent then parent.children=parent.children+elapsed end
 end
 for _,call in ipairs(intervals) do
  while #stack>0 and call.first>=stack[#stack].last do finishCall() end
  local parent=stack[#stack]
  -- Real JSR/return intervals nest. Skip a duplicate call-site label or
  -- a crossing span from a hand-labeled boundary instead of double counting.
  if not parent or (call.last<=parent.last and
     (call.first~=parent.first or call.last~=parent.last)) then
   stack[#stack+1]=call
  end
 end
 while #stack>0 do finishCall() end
 intervals,callStarts={},{}
end
local writeStateAccess
local stateMap=os.getenv('BENCH_STATE_MAP')
if stateMap then
 local lowBank,highBank=0,6
 local observed={}
 -- A VRC6 write selects one 16 KiB bank and one 8 KiB bank. Leave
 -- mapping observations live across scene setup and internal NMIs.
 memory.registerwrite(0x8000,function(_,_,v) lowBank=v end)
 memory.registerwrite(0xC000,function(_,_,v) highBank=v end)
 local function track(address,operation)
  return function()
   if not active then return end
   local pc=memory.getregister('pc')
   local bank=pc>=0xE000 and 7 or (pc>=0xC000 and highBank or lowBank*2+math.floor((pc-0x8000)/0x2000))
   local key=string.format('%04X,%s,%02X,%04X',address,operation,bank,pc)
   observed[key]=(observed[key] or 0)+1
  end
 end
 local pairsToWatch=dofile(stateMap)
 for _,pair in ipairs(pairsToWatch) do
  for _,address in ipairs(pair) do
   memory.registerread(address,track(address,'read'))
   memory.registerwrite(address,track(address,'write'))
  end
 end
 writeStateAccess=function()
  local report=assert(io.open(out..'/state_access.csv','w'))
  report:write('address,access,prg_bank,reported_pc,count\n')
  local keys={}
  for key in pairs(observed) do keys[#keys+1]=key end
  table.sort(keys)
  for _,key in ipairs(keys) do report:write(key..','..observed[key]..'\n') end
  report:close()
 end
end
local budget,frameStart,coreEnter,coreExit,priorityEnter,priorityExit
local nested,nmiStreak=0,0
local deadlineFile,nestedEntry,firstDeadline,nestedCycles
if os.getenv('BENCH_DEADLINE_PROFILE')=='1' then
 deadlineFile=assert(io.open(out..'/deadlines.csv','w'))
 deadlineFile:write('case,update,frame_cycles,nested_cycles,first_deadline_cycles,busy_nmis\n')
end
local function finishFrame()
 if completeBoundary and terminal then finished=true end
end
if os.getenv('BENCH_FULL_FRAME')=='1' then
 budget=assert(io.open(out..'/frame_budget.csv','w'))
 budget:write('case,update,total,lead_in,core,oam_clear,chr_and_priority,return_path,missed,streak\n')
 memory.registerexec(0xFE28,function()
  if not active then return end
  local now=debugger.getcyclescount()
  if rb(0x074C)==0 then
   if deadlineFile and frameStart then
    -- Seven CPU cycles elapse before the interrupt vector executes.
    nestedEntry=now-7
    firstDeadline=firstDeadline or nestedEntry-frameStart
   end
   return
  end
  frameStart=now
  coreEnter,coreExit,priorityEnter,priorityExit=nil,nil,nil,nil
  nested=0
  nestedEntry,firstDeadline,nestedCycles=nil,nil,0
 end)
 memory.registerexec(0xFF1A,function()
  if frameStart and coreExit then priorityEnter=debugger.getcyclescount() end
 end)
 memory.registerexec(0xFF1D,function()
  if frameStart and priorityEnter then priorityExit=debugger.getcyclescount() end
 end)
 memory.registerexec(0xFF21,function()
  if not active then return end
  finishFrame()
  local finish=debugger.getcyclescount()+6
  if deadlineFile and nestedEntry and rb(0x074C)==0 then
   nestedCycles=nestedCycles+finish-nestedEntry
   nestedEntry=nil
  end
  if not frameStart or not priorityExit or rb(0x074C)==0 then return end
  nmiStreak=nested>0 and nmiStreak+nested or 0
  budget:write(table.concat({caseName,updates,finish-frameStart,coreEnter-frameStart,
   coreExit-coreEnter,priorityEnter-coreExit,priorityExit-priorityEnter,finish-priorityExit,
   nested,nmiStreak},',')..'\n')
  if deadlineFile then
   deadlineFile:write(table.concat({caseName,updates,finish-frameStart,nestedCycles,
     firstDeadline or '',nested},',')..'\n')
  end
  if exclusiveFile then accountCalls(nested) end
  frameStart,priorityExit=nil,nil
 end)
elseif completeBoundary then
 memory.registerexec(0xFF21,finishFrame)
end
if profile then
 local at={}
 local points=dofile(profile)
 for _,point in ipairs({{0xB578,0xB57B,'bubble_movement'},{0xB57B,0xB57E,'bubble_relative'},{0xB57E,0xB581,'bubble_offscreen'},{0xB581,0xB584,'bubble_graphics'},{0xB576,0xB584,'bubble_iteration'}}) do points[#points+1]=point end
 for i,point in ipairs(points) do
  for _,endpoint in ipairs({{point[1],true},{point[2],false}}) do
   local address=endpoint[1];at[address]=at[address] or {}
   at[address][#at[address]+1]={i,point[3],endpoint[2],point[4],point[2]==point[1]+3}
  end
 end
 for address,callbacks in pairs(at) do
  memory.registerexec(address,function()
   if not active then return end;local now=debugger.getcyclescount()
   for _,cb in ipairs(callbacks) do if not cb[4] or rb(0xC000)==cb[4] then
    if cb[3] then
     starts[cb[1]]=now
     if exclusiveFile and frameStart and cb[5] and rb(address)==0x20 then
      callStarts[cb[1]]={cycle=now,sp=memory.getregister('s')}
     end
    elseif starts[cb[1]] then
     local elapsed=now-starts[cb[1]];local stat=stats[cb[2]] or {count=0,total=0,max=0};stats[cb[2]]=stat
     stat.count=stat.count+1;stat.total=stat.total+elapsed;stat.max=math.max(stat.max,elapsed);starts[cb[1]]=nil
     local call=exclusiveFile and callStarts[cb[1]]
     if call and memory.getregister('s')==call.sp then
      intervals[#intervals+1]={first=call.cycle,last=now,name=cb[2],children=0}
      callStarts[cb[1]]=nil
     end
    end
   end end
  end)
 end
end

local inventory
if os.getenv('BENCH_CHR_INVENTORY')=='1' then
 inventory=assert(io.open(out..'/sprite_working_sets.csv','w'))
 inventory:write('case,update,tiles\n')
 local seen={}
 memory.registerexec(0xFF1A,function()
  if not active then return end
  local activeTiles={}
  for at=0x284,0x2FC,4 do
   if rb(at)<239 then activeTiles[rb(at+1)]=true end
  end
  local list={}
  for tile in pairs(activeTiles) do list[#list+1]=string.format('%02X',tile) end
  table.sort(list)
  local key=caseName..','..table.concat(list,' ')
  if not seen[key] then
   seen[key]=true
   inventory:write(caseName..','..updates..','..table.concat(list,' ')..'\n')
  end
 end)
end

local function actorRow()
 local row={caseName,updates,rb(0x71A)*256+rb(0x71C)}
 for p=1,4 do row[#row+1]=rb(xh[p])*256+rb(xs[p]) end
 for _,fields in ipairs({yy,states,forms,lives,tasks}) do for p=1,4 do row[#row+1]=rb(fields[p]) end end
 trace:write(table.concat(row,',')..'\n')
 if worldTrace then
  local state={}
  for _,base in ipairs({0x0F,0x16,0x26,0x71,0x8D,0xA9,0xC5}) do
   for e=0,5 do state[#state+1]=string.format('%02x',rb(base+e)) end
  end
  local fields={0x2C,0x45,0x5E,0x77,0x93,0xAF,0xCB,0x408,0x421,0x441,0x142,0x492}
  for i,base in ipairs(fields) do
   for slot=0,3 do
    state[#state+1]=string.format('%02x%02x',rb(base+slot),rb(0x6000+(i-1)*4+slot))
   end
  end
  worldTrace:write(caseName..','..updates..','..table.concat(state)..'\n')
 end
end
memory.registerexec(0xACBF,function()
 globalUpdates=globalUpdates+1
 if not active or terminal then return end
 startCycles=debugger.getcyclescount()
 if frameStart then coreEnter=startCycles end
 local enemies=0;for a=0xF,0x14 do if rb(a)~=0 then enemies=enemies+1 end end
 if enemies>0 then enemyUpdates=enemyUpdates+1 end;maxEnemies=math.max(maxEnemies,enemies)
 local shots=0;for slot=0,3 do if rb(0x2C+slot)~=0 then shots=shots+1 end;if rb(0x6000+slot)~=0 then shots=shots+1 end end
 if shots>0 then fireUpdates=fireUpdates+1 end;maxFire=math.max(maxFire,shots)
end)
memory.registerexec(0xFEF6,function()
 if not active or startCycles==0 then return end
 local now=debugger.getcyclescount()
 if frameStart then coreExit=now end
 local cycles=now-startCycles;total=total+cycles;maxCycles=math.max(maxCycles,cycles);updates=updates+1;startCycles=0
 actorRow()
 if completeBoundary then
  for p=1,4 do
   if rb(lives[p])<2 or rb(lives[p])==255 or rb(tasks[p])==0xB or rb(tasks[p])==6 then
    terminal='death_p'..p;break
   end
  end
  if not terminal and (rb(0xE4)~=caseWorld or rb(0x75C)~=caseLevel or rb(0xE2)~=1 or rb(0xE3)~=3) then
   terminal='area_transition'
  end
  if not terminal and updates>=caseLimit then terminal='updates_reached' end
 end
end)
memory.registerexec(0xFE1D,function()
 if active then lagged=lagged+1 end
 if frameStart then nested=nested+1 end
end)
for a=0x1D0,0x1FF do local addr=a;memory.registerwrite(addr,function()
 if not active then return end;local sp=memory.getregister('s');minSP=math.min(minSP,sp)
 if addr<0x1D8 and sp<=0xD8 then bboxWrites=bboxWrites+1 end
end) end
local function adv(n,input)
 for f=1,n do
  for p=1,4 do local t={A=false,B=false,select=false,start=false,up=false,down=false,left=false,right=false}
   local controls=type(input)=='function' and input(p) or input
   if controls then for k,v in pairs(controls) do t[k]=v end end;joypad.set(p,t)
  end
  emu.frameadvance()
 end
end
local function scenarioControls(style)
 if not staggered then return {right=style=='walk',A=updates%60<18,B=updates%24<18} end
 return function(player)
  local phase=updates+(player-1)*11
  return {right=style=='walk' and phase%53<44,A=phase%47<11,B=phase%19<8}
 end
end
local function shot(name)
 if os.getenv("BENCH_NO_CAPTURE")=="1" then return end
 local f=assert(io.open(out..'/'..name..'.gd','wb'));f:write(gui.gdscreenshot());f:close()
 f=assert(io.open(out..'/'..name..'.ram','wb'));for a=0,2047 do f:write(string.char(rb(a))) end;for a=0x6000,0x627F do f:write(string.char(rb(a))) end;f:close()
end
local function ready(w,l)
 if rb(0xE4)~=w or rb(0x75C)~=l or rb(0xE2)~=1 or rb(0xE3)~=3 then return false end
 for p=1,4 do if rb(tasks[p])~=8 then return false end end;return true
end
local function living()
 for p=1,4 do if rb(lives[p])<2 or rb(lives[p])==255 or rb(tasks[p])==0xB or rb(tasks[p])==6 then return false,p end end;return true
end
local stages=assert(loadstring('return '..os.getenv('BENCH_STAGES')))()
local target=tonumber(os.getenv('BENCH_UPDATES') or '300')
emu.speedmode('maximum');emu.poweron();adv(120)
for attempt=1,16 do if rb(0x76F)==3 then break end;joypad.set(1,{select=true});emu.frameadvance();adv(20) end
assert(rb(0x76F)==3,'4P menu selection failed');joypad.set(1,{start=true});emu.frameadvance();adv(40)
for frame=1,1000 do if ready(0,0) then break end;adv(1) end
assert(ready(0,0),'Initial gameplay not reached');adv(20)
local initial=savestate.create();savestate.save(initial);local count=0
for _,stage in ipairs(stages) do
 local w,l=stage[1]-1,stage[2]-1;savestate.load(initial)
 local area=l==0 and 0 or ((w==0 or w==1 or w==3 or w==6) and l+1 or l)
 local pointer=rb(0x9A8D+rb(0x9A85+w)+area)
 wb(0xE4,w);wb(0x75C,l);wb(0x761,area);wb(0x750,pointer);wb(0xA,math.floor(AND(pointer,0x60)/32))
 wb(0x752,0);wb(0x753,0);wb(0x758,0);wb(0x757,1);wb(0xE3,0);wb(0x769,1)
 for frame=1,1200 do adv(1);if ready(w,l) then break end end
 assert(ready(w,l),'Forced native stage entry failed '..(w+1)..'-'..(l+1))
 local entry=savestate.create();savestate.save(entry)
 for form=0,2 do for _,style in ipairs({'stationary','walk'}) do
  savestate.load(entry);for _,a in ipairs(forms) do wb(a,form) end
  -- Settle exactly eight logical updates, not a speed-dependent frame count.
  local settle=globalUpdates+8;for frame=1,100 do if globalUpdates>=settle then break end;adv(1) end
  assert(ready(w,l),'Stage left gameplay during form setup')
  pattern=staggered and 'staggered_'..style or style
  caseName=string.format('w%d_l%d_f%d_%s',w+1,l+1,form,pattern)
  caseWorld,caseLevel,caseLimit,terminal,finished=w,l,target,nil,false
  frameStart,priorityExit,nmiStreak=nil,nil,0
  stats,starts={},{};updates,startCycles,total,maxCycles=0,0,0,0;lagged,enemyUpdates,maxEnemies,fireUpdates,maxFire=0,0,0,0,0;minSP,bboxWrites=255,0
  exclusiveStats,intervals,callStarts={},{},{}
  local frames,lastShot=0,-1;local reason='updates_reached';shot(caseName..'_start');active=true
  while (completeBoundary and not finished or not completeBoundary and updates<target) and frames<target*5 do
   adv(1,scenarioControls(style));frames=frames+1
   if not completeBoundary then
    local alive,p=living()
    if not alive then reason='death_p'..p;break end
    if rb(0xE4)~=w or rb(0x75C)~=l or rb(0xE2)~=1 or rb(0xE3)~=3 then reason='area_transition';break end
   end
   if updates>0 and updates%100==0 and lastShot~=updates then shot(caseName..'_u'..updates);lastShot=updates end
  end
  if completeBoundary then reason=finished and terminal or 'hardware_timeout' end
  active=false;shot(caseName..'_end');if updates<target and reason=='updates_reached' then reason='hardware_timeout' end
  csv:write(string.format('%d,%d,%d,%d,%d,%s,%d,%d,%d,%.2f,%d,%d,%d,%d,%d,%s,%d,%d\n',w+1,l+1,pointer,rb(0xA),form,pattern,updates,frames,lagged,total/math.max(updates,1),maxCycles,enemyUpdates,maxEnemies,fireUpdates,maxFire,reason,minSP,bboxWrites));csv:flush()
  for name,stat in pairs(stats) do profile_csv:write(string.format('%s,%s,%d,%.2f,%d\n',caseName,name,stat.count,stat.total/stat.count,stat.max)) end;profile_csv:flush()
  if exclusiveFile then
   for key,stat in pairs(exclusiveStats) do
    exclusiveFile:write(table.concat({caseName,key,stat.calls,stat.inclusive,stat.exclusive},',')..'\n')
   end
   exclusiveFile:flush()
  end
  count=count+1;events:write(caseName..' updates='..updates..' missed='..lagged..' reason='..reason..' completed=false\n');events:flush()
 end end
end
if inventory then inventory:close() end
if worldTrace then worldTrace:close() end
if budget then budget:close() end
if deadlineFile then deadlineFile:close() end
if exclusiveFile then exclusiveFile:close() end
if writeStateAccess then writeStateAccess() end
csv:close();trace:close();profile_csv:close();events:write('cases='..count..' level_completions=0\ncomplete\n');events:close();emu.pause();while true do emu.frameadvance() end
