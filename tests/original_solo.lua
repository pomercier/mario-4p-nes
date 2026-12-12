-- Both releases boot normally. The only input to the game is controller 1.
local out = assert(os.getenv('AUDIT_OUT'))
local selected = tonumber(os.getenv('SELECTOR_SOLO_SLOT') or '1')
local native = os.getenv('SOLO_LAYOUT') == 'original'
local rb = memory.readbyte
local function address(original, coop)
 if native then return original end
 local perSlot={
  [0x0c]={0x0c,0x0d,0x170,0x171}, [0x24]={0x24,0x25,0x176,0x177},
  [0x6f]={0x6f,0x70,0x17c,0x17d}, [0x8b]={0x8b,0x8c,0x17e,0x17f},
  [0xa7]={0xa7,0xa8,0x180,0x181}, [0xc3]={0xc3,0xc4,0x182,0x183},
  [0x3d]={0x3d,0x3e,0x178,0x179}, [0x56]={0x56,0x57,0x17a,0x17b},
 }
 return perSlot[coop] and perSlot[coop][selected] or coop
end
local mode = address(0x770, 0xe2)
local task = address(0x772, 0xe3)
local playerTask = address(0x0e, 0x0c)
local state = address(0x1d, 0x24)
local pageX, lowX = address(0x6d, 0x6f), address(0x86, 0x8b)
local pageY, lowY = address(0xb5, 0xa7), address(0xce, 0xc3)
local vx, vy = address(0x57, 0x3d), address(0x9f, 0x56)
local world = address(0x75f, 0xe4)
local function xy(hi, lo) return rb(hi)*256 + rb(lo) end
local function ready()
 return rb(mode)==1 and rb(task)==3 and rb(playerTask)==8
end
local function advance(buttons)
 joypad.set(1, buttons or {})
 emu.frameadvance()
end
local apu, active = {},false
local detail, caseName, frameIndex
local ticks = 0
-- Both engines advance their timebase through INC $09. Count the instruction
-- itself so a reset or a write to the frame counter cannot masquerade as a tick.
local tickAddress = address(0x8119, 0x94D2)
assert(rb(tickAddress)==0xE6 and rb(tickAddress+1)==9, 'Expected INC $09 at engine tick hook')
memory.registerexec(tickAddress,function()
 if active then ticks=ticks+1 end
end)
local buttons = {'right','left','down','up','start','select','B','A'}
local function mask(input)
 local value=0
 for i,button in ipairs(buttons) do
  if input[button] then value=value+2^(i-1) end
 end
 return value
end
local function capture(frame)
 local file=assert(io.open(out..'/seed_31415_'..frame..'.gd','wb'))
 file:write(gui.gdscreenshot())
 file:close()
end
if os.getenv('SOLO_DEATH_TRACE')=='1' then
 detail=assert(io.open(out..'/death_audio.csv','w'))
 detail:write('frame,pc,register,value,mode,task,actor_task,death_control,death_music,queue_event,queue_area\n')
end
local function inspect()
 if caseName~='seed_31415' or not frameIndex then return false end
 return (frameIndex>=385 and frameIndex<=410) or (frameIndex>=1490 and frameIndex<=1520)
end
for addr=0x4000,0x4015 do
 if addr<=0x4013 or addr==0x4015 then
  local reg=addr
  memory.registerwrite(reg,function(_,_,value)
   if active then apu[#apu+1]=string.format('%02x%02x',reg-0x4000,value) end
   if detail and active and inspect() then
    detail:write(string.format('%d,%04x,%04x,%02x,%02x,%02x,%02x,%02x,%02x,%02x,%02x\n',
      frameIndex,memory.getregister('pc'),reg,value,rb(mode),rb(task),rb(playerTask),
      rb(address(0x0712,0x0713)),rb(0x07B1),rb(0xFC),rb(0xFB)))
   end
  end)
 end
end
local function decimal(start,count)
 local value=0
 for i=0,count-1 do value=value*10+rb(start+i) end
 return value
end
local trace=assert(io.open(out..'/solo.csv','w'))
trace:write('case,frame,x,y,vx,vy,state,lives,score,world,level,mode,task,player_task,camera,apu,tick,input\n')
local function row(label,t,input)
 trace:write(table.concat({label,t,xy(pageX,lowX),xy(pageY,lowY),rb(vx),rb(vy),rb(state),
 rb(({0x75a,0x75b,0x1ae,0x1af})[selected]),decimal(({0x7dd,0x7e3,0x7cb,0x7d1})[selected],6),rb(world),rb(0x75c),rb(mode),rb(task),rb(playerTask),
 xy(0x71a,0x71c),table.concat(apu,';'),ticks,mask(input)},',')..'\n')
end
emu.speedmode('maximum')
emu.poweron()
for i=1,120 do advance() end
advance({start=true})
if os.getenv('SOLO_SELECTOR')=='1' then
 for i=1,15 do advance() end
 assert(rb(0x7e80)==1)
 for i=2,selected do advance({down=true});advance() end
 assert(rb(0x7e84)==selected-1)
 advance({A=true})
 for i=1,3 do advance() end
 assert(rb(0x7e81)==1)
 advance({start=true})
end
local readyFrame
for t=1,900 do advance();if ready() then readyFrame=t;break end end
assert(readyFrame,'Failed to start a one-player game from the title')
for i=1,30 do advance() end
assert(ready() and rb(state)==0 and rb(world)==0 and rb(0x75c)==0,'Expected P1 on the ground in 1-1')
local initial=savestate.create()
savestate.save(initial)
local seed=31415
local cases={
 {'idle',120,function(t) return {} end},
 {'short_jump',80,function(t) return {A=t<=4} end},
 {'held_jump',80,function(t) return {A=t<=32} end},
 {'walk_coast',80,function(t) return {right=t<=42} end},
 {'run_jump',86,function(t) return {right=true,B=true,A=t>=43 and t<=66} end},
 {'reverse',85,function(t) return {right=t<=28,left=t>=36 and t<=70} end},
 {'seed_31415',3600,function(t)
   if (t-1)%10==0 then seed=(seed*109+1021)%32768 end
   return {right=seed%8<7,left=seed%8==7,A=math.floor(seed/8)%8<4,
           B=math.floor(seed/64)%8<6}
 end}
}
local events=assert(io.open(out..'/events.txt','w'))
events:write('ready_after_start='..readyFrame..'\n')
for _,case in ipairs(cases) do
 savestate.load(initial)
 caseName=case[1]
 apu={};ticks=0;row(case[1],0,{});active=true
 for t=1,case[2] do
  local input=case[3](t)
  frameIndex=t;apu={};advance(input);row(case[1],t,input)
  if caseName=='seed_31415' and (t==1511 or t==1540 or t==1926 or t==3115
      or t==3116 or t==3121 or t==3122) then capture(t) end
 end
 active=false
end
trace:close()
if detail then detail:close() end
events:write('complete\n');events:close()
emu.pause()
while true do emu.frameadvance() end
