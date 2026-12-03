"""Compare runtime tick ordering while starting/stopping and changing movement axes."""
import math,statistics
from pathlib import Path
src=Path(__file__).with_name('TestMassComparison.py').read_text(encoding='utf-8').split('def tick(dt):')[0]
exec(compile(src.replace("folder/'test.json'","folder/'movement-order.json'"),'<movement fixtures>','exec'),globals())
kind=globals().get('MOVEMENT_TEST_KIND','block')
if kind=='floodlight':
 def write():(folder/'movement-order-floodlight.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
perf=u.get_default_object(u.load_class(None,'/Script/UnrealEd.EditorPerformanceSettings'));old_throttle=perf.get_editor_property('bThrottleCPUWhenNotForeground');perf.set_editor_property('bThrottleCPUWhenNotForeground',False)
result={'success':False,'variants':[]};state.update(variant=0,phase='world')
def finish(error=None):
 if error:result['error']=error
 perf.set_editor_property('bThrottleCPUWhenNotForeground',old_throttle)
 result['state']='finished';write();u.unregister_slate_post_tick_callback(handle);le.editor_request_end_play()
def variant():
 p=state['player'];h=p.get_editor_property('PhysicsHandle');move=p.character_movement
 h.remove_tick_prerequisite_actor(p);h.remove_tick_prerequisite_component(move)
 p.set_actor_location(state['origin']+u.Vector(0,0,p.capsule_component.get_scaled_capsule_half_height()+2),False,True)
 move.stop_movement_immediately();move.set_movement_mode(u.MovementMode.MOVE_WALKING)
 c=u.GameplayStatics.get_player_controller(state['world'],0);c.set_control_rotation(u.Rotator())
 cam=p.get_editor_property('Camera');tr=u.Transform(location=cam.get_world_location()+u.Vector(200,0,-40),scale=u.Vector(1,1,1))
 if kind=='block':
  block=gs.call_method('BeginDeferredActorSpawnFromClass',args=(state['world'],block_class,tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
  enum=block.get_editor_property('Move');block.set_editor_property('Move',type(enum).cast(1) if hasattr(type(enum),'cast') else 1);block.set_editor_property('CanGrab',True)
  block=gs.call_method('FinishSpawningActor',args=(block,tr,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT));body=block.get_editor_property('StaticMesh')
 else:
  block=spawn(flood_class,cam.get_world_location()+cam.get_forward_vector()*100.,u.Vector(1,1,1));block.set_editor_property('CanGrab',True);body=block.get_editor_property('Body')
 body.set_simulate_physics(False)
 state.update(block=block,body=body,camera=cam,controller=c,samples=[],t=0.,phase='warm',warm_frames=0,held_property='HeldBlock' if kind=='block' else 'HeldFloodlight')
def tick(dt):
 try:
  if state['phase']=='world':
   w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
   if not w:return
   p=u.GameplayStatics.get_player_character(w,0)
   if not p:return
   state.update(world=w,player=p,origin=u.Vector(100000,160000,24000))
   a,m=box(state['origin']+u.Vector(0,0,-50),u.Vector(100,100,1));m.set_collision_response_to_channel(u.CollisionChannel.ECC_PAWN,u.CollisionResponseType.ECR_BLOCK)
   variant();return
  w=state['world'];gd=u.GameplayStatics.get_world_delta_seconds(w);p=state['player'];body=state['body'];camera=state['camera']
  if state['phase']=='warm':
   state['warm_frames']=state['warm_frames']+1 if gd<.04 else 0
   if state['warm_frames']>=30:
    state['block'].set_actor_location(camera.get_world_location()+camera.get_forward_vector()*200.-camera.get_up_vector()*40.,False,True)
    if kind=='block':body.set_simulate_physics(True);call('GrabBlock',state['block'])
    else:
     target=camera.get_world_location()+camera.get_forward_vector()*100.
     state['block'].set_actor_location(state['block'].get_actor_location()+target-body.get_world_location(),False,True)
     body.set_world_location(target,False,True)
     call('FindTarget');call('TryInteract')
    assert p.get_editor_property(state['held_property'])==state['block'],'Movement fixture was not grabbed through its real interaction path'
    if not state['variant']:
     # Remove only the newly added ordering in the baseline runtime instance.
     h=p.get_editor_property('PhysicsHandle');h.remove_tick_prerequisite_actor(p);h.remove_tick_prerequisite_component(p.character_movement)
    state.update(phase='run',t=0.)
   return
  state['t']+=gd;t=state['t']
  # Inputs mirror IA_Move's two AddMovementInput calls; switch one axis at a time.
  if t<.5:x,y=0.,0.
  elif t<1.3:x,y=1.,0.
  elif t<2.1:x,y=1.,1.
  elif t<2.9:x,y=0.,1.
  elif t<3.7:x,y=1.,-1.
  else:x,y=0.,0.
  state['controller'].set_control_rotation(u.Rotator(yaw=25.*math.sin(t*4.)))
  p.add_movement_input(camera.get_forward_vector(),x,True);p.add_movement_input(camera.get_right_vector(),y,True)
  mathlib=u.get_default_object(u.load_class(None,'/Script/Engine.KismetMathLibrary'))
  pos=mathlib.call_method('TransformLocation',args=(body.call_method('K2_GetComponentToWorld'),p.get_editor_property('MassGrabLocalGrip')))
  cam=camera.get_world_location();desired=p.get_editor_property('MassGrabDesiredLocation');rel=pos-cam
  lateral=rel.dot(camera.get_right_vector());vertical=rel.dot(camera.get_up_vector())
  state['samples'].append({'t':t,'dt':gd,'input':[x,y],'player':[p.get_actor_location().x,p.get_actor_location().y,p.get_actor_location().z],'speed':p.get_velocity().length(),'error':(pos-desired).length(),'screen':[lateral,vertical],'contact':bool(p.get_editor_property('MassGrabContactMode')),'held':p.get_editor_property(state['held_property'])==state['block']})
  if t<4.5:return
  s=state['samples'];ds=[abs(s[i]['screen'][0]-s[i-1]['screen'][0]) for i in range(1,len(s))]
  result['variants'].append({'kind':kind,'ordered':bool(state['variant']),'mean_error':statistics.mean(q['error'] for q in s),'max_screen_step':max(ds),'p95_screen_step':sorted(ds)[int(len(ds)*.95)],'contact_frames':sum(q['contact'] for q in s),'drop_frames':sum(not q['held'] for q in s),'samples':s})
  call('DropBlock' if kind=='block' else 'DropFloodlight');state['block'].destroy_actor();write();state['variant']+=1
  if state['variant']<2:variant();return
  a,b=result['variants'];result['checks']={'grab_kept':all(v['drop_frames']==0 for v in [a,b]),'no_contact_switching':all(v['contact_frames']==0 for v in [a,b]),'lower_tracking_delay':b['mean_error']<a['mean_error']*.75}
  result['success']=all(result['checks'].values());finish()
 except Exception:finish(traceback.format_exc())
write();handle=u.register_slate_post_tick_callback(tick);le.editor_request_begin_play()
