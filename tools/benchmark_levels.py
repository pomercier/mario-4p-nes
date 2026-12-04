#!/usr/bin/env python3
"""Matched native-clock multi-level scenarios, with explicit diagnostic RAM entry."""
import argparse,csv,hashlib,json,os,subprocess,sys
from pathlib import Path
from state_ownership import pair_fields, write_pair_fields
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=Path,required=True);p.add_argument('--tag',required=True);p.add_argument('--stages',default='1-2,1-3,1-4,2-2,8-4');p.add_argument('--updates',type=int,default=300);p.add_argument('--timeout',type=float,default=180);p.add_argument('--compare',type=Path);p.add_argument('--profile',action='store_true');p.add_argument('--swap-profile',action='store_true')
 p.add_argument('--stall-timeout',type=float,default=45,help='Maximum host seconds without a progress event')
 p.add_argument('--observe-state-access',action='store_true',
                help='Record instruction and bank for every observed read/write of a pair field')
 p.add_argument('--input-profile',choices=('standard','staggered'),default='standard',
                help='Use standard controls or an independent per-controller stress pattern')
 p.add_argument('--trace-world',action='store_true',help='Compare enemy and projectile records after every update')
 p.add_argument('--complete-boundary',action='store_true',help='End a scenario at the last completed engine update and NMI return')
 p.add_argument('--exclusive-profile',action='store_true',
                help='Attribute cycles to the innermost observed call, separated by frame pacing')
 p.add_argument('--deadline-profile',action='store_true',
                help='Measure first missed NMI deadlines and isolate the nested busy handler cost')
 a=p.parse_args()
 if a.deadline_profile:
  a.exclusive_profile=True
 if a.exclusive_profile and not a.complete_boundary:
  p.error('--exclusive-profile requires --complete-boundary')
 stages=[[w,l] for w in range(1,9) for l in range(1,5)] if a.stages=='all' else [list(map(int,s.split('-'))) for s in a.stages.split(',')];assert all(1<=w<=8 and 1<=l<=4 for w,l in stages)
 env=dict(os.environ,BENCH_STAGES=json.dumps(stages).replace('[','{').replace(']','}'),BENCH_UPDATES=str(a.updates),
          BENCH_INPUT_PROFILE=a.input_profile,BENCH_TRACE_WORLD=str(int(a.trace_world)),
          BENCH_COMPLETE_BOUNDARY=str(int(a.complete_boundary)))
 if a.exclusive_profile:
  a.profile=True
  env.update(BENCH_FULL_FRAME='1',BENCH_EXCLUSIVE_PROFILE='1')
 if a.deadline_profile:
  env['BENCH_DEADLINE_PROFILE']='1'
 out=ROOT/f'audit/2026-11-12/{a.tag}_4p_baseline';out.mkdir(parents=True,exist_ok=True)
 if a.observe_state_access:
  state_map=out/'pair_fields.lua'
  write_pair_fields(ROOT/'src/swap_pairs.asm', state_map)
  env['BENCH_STATE_MAP']=str(state_map)
 patterns=['stationary','walk'] if a.input_profile=='standard' else ['staggered_stationary','staggered_walk']
 if a.compare:
  baseline=json.loads((a.compare/'levels_benchmark.json').read_text())
  if (baseline.get('input_profile','standard')!=a.input_profile or baseline['target_updates']!=a.updates
      or baseline.get('trace_world',False)!=a.trace_world
      or baseline.get('complete_boundary',False)!=a.complete_boundary):
   p.error('The reference must use the same controller profile, update limit, trace and termination settings')
 info={'rom_sha256':hashlib.sha256(a.rom.read_bytes()).hexdigest(),'stages':stages,'forms':3,'patterns':patterns,
       'input_profile':a.input_profile,'trace_world':a.trace_world,'complete_boundary':a.complete_boundary,
       'target_updates':a.updates,'writes_game_memory':True,'rom_modified':False,'spawns_or_removes_enemies':False,'bypasses_collisions':False,'native_clock':True,'level_completions':0,'scope':'Native area initialization forced with RAM writes, forms selected through RAM, then ordinary four-controller commands indexed by logical game updates. Native scenery, enemies, projectiles, collisions and deaths remain. Fixed patterns are benchmark workloads, not level completion bots. Stop on first death or transition; compare only equal case trajectories.'}
 (out/'levels_benchmark.json').write_text(json.dumps(info,indent=2)+'\n')
 script=ROOT/'tests/benchmark_levels.lua'
 if a.swap_profile:
  pairs=pair_fields(ROOT/'src/swap_pairs.asm')
  observer="local swapFields="+json.dumps(pairs).replace('[','{').replace(']','}')+"\nlocal swapCounts={}\nmemory.registerexec(0xF5E0,function() if not active then return end;for i,pair in ipairs(swapFields) do local c=swapCounts[i] or {0,0,0};local a,b=rb(pair[1]),rb(pair[2]);c[1]=c[1]+1;if a==b then c[2]=c[2]+1 end;if a==0 and b==0 then c[3]=c[3]+1 end;swapCounts[i]=c end end)\n"
  ender="local swapFile=assert(io.open(out..'/swap_fields.csv','w'));swapFile:write('native,extra,calls,equal,zero\\n');for i,pair in ipairs(swapFields) do local c=swapCounts[i] or {0,0,0};swapFile:write(string.format('%04X,%04X,%d,%d,%d\\n',pair[1],pair[2],c[1],c[2],c[3])) end;swapFile:close()\n"
  source=script.read_text().replace('local stages=assert(',observer+'local stages=assert(').replace('csv:close();trace:close();',ender+'csv:close();trace:close();')
  script=out/'benchmark_swap.lua';script.write_text(source)
 result=subprocess.run([sys.executable,str(ROOT/'tools/audit_runtime.py'),'--rom',str(a.rom.resolve()),'--players','4','--tag',a.tag,'--stack','--script',str(script),'--timeout',str(a.timeout),'--stall-timeout',str(a.stall_timeout)]+(['--profile'] if a.profile else []),env=env)
 if a.compare and (out/'levels.csv').exists():
  before={tuple(row[k] for k in ('world','level','form','pattern')):row for row in csv.DictReader((a.compare/'levels.csv').open())};after=list(csv.DictReader((out/'levels.csv').open()));traces=[]
  def case_traces(directory,name):
   traces={}
   with (directory/name).open() as stream:
    for row in csv.DictReader(stream):traces.setdefault(row.pop('case'),[]).append(row)
   return traces
  traces=[case_traces(directory,'actors.csv') for directory in (a.compare,out)]
  world=[case_traces(directory,'world.csv') for directory in (a.compare,out)] if a.trace_world else None
  rows=[]
  for row in after:
   key=tuple(row[k] for k in ('world','level','form','pattern'));old=before[key];name=f'w{key[0]}_l{key[1]}_f{key[2]}_{key[3]}'
   exact=name in traces[0] and traces[0][name]==traces[1].get(name)
   loads=all(old[k]==row[k] for k in ('enemy_active_updates','max_enemies','fireball_active_updates','max_fireballs'))
   same_world=not world or (name in world[0] and world[0][name]==world[1].get(name))
   rows.append({'case':name,'actor_trajectories_identical':exact,'load_counts_identical':loads,
                'world_state_identical':same_world if world else None,'before':old,'after':row,
                'valid_timing_comparison':exact and loads and same_world and old['updates']==row['updates'] and old['end_reason']==row['end_reason']})
  (out/'comparison.json').write_text(json.dumps({'before':str(a.compare),'after_sha256':info['rom_sha256'],'cases':rows},indent=2)+'\n')
 raise SystemExit(result.returncode)
if __name__=='__main__':main()
