import math
from pathlib import Path
exec(compile(Path(__file__).with_name('TestMassComparison.py').read_text(encoding='utf-8').split('def tick(dt):')[0],'<test helpers>','exec'),globals())
result={'samples':[],'state':'starting'};start=[None];wallstart=[0.]
perf=u.get_default_object(u.load_class(None,'/Script/UnrealEd.EditorPerformanceSettings'))
old_throttle=perf.get_editor_property('bThrottleCPUWhenNotForeground');perf.set_editor_property('bThrottleCPUWhenNotForeground',False)
def done(err=None):
 if err:result['error']=err
 result['state']='finished'
 (folder/'follow-diagnostic.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
 perf.set_editor_property('bThrottleCPUWhenNotForeground',old_throttle)
 u.unregister_slate_post_tick_callback(handle);le.editor_request_end_play()
def tick(dt):
 try:
  if start[0] is None:
   w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
   if not w:return
   p=u.GameplayStatics.get_player_character(w,0)
   if not p:return
   state.update(world=w,player=p);p.character_movement.set_movement_mode(u.MovementMode.MOVE_NONE)
   p.set_editor_property('EnableMassAwareGrab',True)
   origin=u.Vector(100000,150000,24000);_,m=box(origin,u.Vector(.5,.5,.5),10.)
   state.update(held=m,origin=origin)
   call('StartMassAwareGrab',m,u.Name('None'),origin,u.Rotator())
   start[0]=u.GameplayStatics.get_time_seconds(w);return
  w=state['world'];t=u.GameplayStatics.get_time_seconds(w)-start[0];m=state['held'];o=state['origin']
  if t<2:goal=o+u.Vector(100,0,0);rot=u.Rotator()
  elif t<4:angle=(t-2)*math.pi;goal=o+u.Vector(100*math.cos(angle),100*math.sin(angle),0);rot=u.Rotator()
  elif t<6:angle=(t-4)*math.pi;goal=o+u.Vector(100*math.cos(angle),100*math.sin(angle),0);rot=u.Rotator(yaw=math.degrees(angle))
  else:goal=o+u.Vector(100,0,0);rot=u.Rotator()
  call('UpdateMassAwareGrab',goal,rot)
  pos=m.get_world_location();vel=m.get_physics_linear_velocity()
  result['samples'].append({'t':t,'dt':dt,'game_dt':u.GameplayStatics.get_world_delta_seconds(w),'pos':[pos.x-o.x,pos.y-o.y,pos.z-o.z],'goal':[goal.x-o.x,goal.y-o.y,goal.z-o.z],'vel':[vel.x,vel.y,vel.z],'force':float(state['player'].get_editor_property('MassGrabForceLimit')),'blocked':bool(state['player'].get_editor_property('MassGrabBlocked')),'active':bool(state['player'].get_editor_property('MassGrabActive'))})
  if t<7:return
  result['defaults']={n:float(state['player'].get_editor_property(n)) for n in ['GrabMaxAcceleration','GrabFreeAcceleration','GrabLinearStiffnessPerKg','GrabLinearDampingPerKg','GrabBreakDistance','GrabBreakDelay']}
  done()
 except Exception:done(traceback.format_exc())
handle=u.register_slate_post_tick_callback(tick);le.editor_request_begin_play()
