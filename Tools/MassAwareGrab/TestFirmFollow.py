"""Extend mass/contact regression tests with rapid following and immovable obstacles."""
import math
from pathlib import Path
source=Path(__file__).with_name('TestMassComparison.py').read_text(encoding='utf-8')
source=source.replace("abs(result['mass_refresh_force_limit']-400000)<10", "abs(result['mass_refresh_force_limit']-200.*float(state['player'].get_editor_property('GrabFreeAcceleration')))<10")
exec(compile(source.split('write();handle=')[0],str(Path(__file__).with_name('TestMassComparison.py')),'exec'),globals())
base_tick=tick;base_finish=finish
performance=u.get_default_object(u.load_class(None,'/Script/UnrealEd.EditorPerformanceSettings'))
original_throttle=performance.get_editor_property('bThrottleCPUWhenNotForeground')
performance.set_editor_property('bThrottleCPUWhenNotForeground',False)
original_finish=base_finish
def base_finish(error=None):
 performance.set_editor_property('bThrottleCPUWhenNotForeground',original_throttle)
 result['background_throttle_restored']=performance.get_editor_property('bThrottleCPUWhenNotForeground')==original_throttle
 original_finish(error)
base_names=['release_all','mass_preserved','light_resists_heavy','held_mass_changes_push','mass_refresh','offset_preserved','block_integration','floodlight_integration','rotation_follow']
resume=False
def cleanup():
 call('StopMassAwareGrab')
 for a in state['actors']:
  if u.SystemLibrary.is_valid(a):a.destroy_actor()
 state['actors']=[]
def manual_body(origin):
 _,m=box(origin,u.Vector(.5,.5,.5),10.)
 state['held']=m;state['grip']=origin
 call('StartMassAwareGrab',m,u.Name('None'),origin,u.Rotator())
 return m
def finish(error=None):
 if error or not result.get('success'):base_finish(error);return
 cleanup();result['success']=False;result['state']='firm_follow';result['firm']={}
 origin=u.Vector(100000,130000,24000);state['center']=origin
 manual_body(origin+u.Vector(180,0,0))
 state.update(phase='firm_warmup',t=0.,errors=[],raw_errors=[],blocked=[],last_goal=origin+u.Vector(180,0,0),warm_frames=0,warm_start=time.monotonic())
 write()
def done():
 result['success']=all(result['checks'].values());base_finish()
def tick(dt):
 phase=state['phase']
 if phase=='world' and resume:
  w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
  if not w:return
  player=u.GameplayStatics.get_player_character(w,0)
  if not player:return
  state.update(world=w,player=player)
  player.set_editor_property('EnableMassAwareGrab',True)
  result['success']=True;finish();return
 if not phase.startswith('firm_'):base_tick(dt);return
 try:
  state['t']+=u.GameplayStatics.get_world_delta_seconds(state['world']);t=state['t'];m=state.get('held');f=result['firm'];checks=result['checks']
  if phase=='firm_warmup':
   call('UpdateMassAwareGrab',state['last_goal'],u.Rotator())
   state['warm_frames']=state['warm_frames']+1 if u.GameplayStatics.get_world_delta_seconds(state['world'])<.04 else 0
   if state['warm_frames']>=20:state.update(phase='firm_orbit',t=0.)
   if time.monotonic()-state['warm_start']>30:raise RuntimeError('Editor frame rate did not stabilize for a meaningful rapid-follow test')
   return
  if phase=='firm_orbit':
   angle=min(t,3.)*math.pi # 180 degrees/second at a 180cm hold distance
   goal=state['center']+u.Vector(180*math.cos(angle),180*math.sin(angle),0)
   state['errors'].append((m.get_world_location()-state['last_goal']).length())
   state['raw_errors'].append((m.get_world_location()-goal).length());state['last_goal']=goal
   state['blocked'].append(bool(state['player'].get_editor_property('MassGrabBlocked')))
   call('UpdateMassAwareGrab',goal,u.Rotator(yaw=math.degrees(angle)))
   if t<4.:return
   f['orbit_max_error_cm']=max(state['errors']);f['orbit_next_frame_goal_error_cm']=max(state['raw_errors']);f['orbit_settled_error_cm']=(m.get_world_location()-goal).length();f['orbit_contact_frames']=sum(state['blocked'])
   checks['firm_free_follow']=f['orbit_max_error_cm']<40 and f['orbit_settled_error_cm']<2 and not any(state['blocked'])
   cleanup();origin=u.Vector(100000,134000,24000);state['center']=origin
   box(origin+u.Vector(100,0,0),u.Vector(.2,8,8))
   manual_body(origin);state.update(phase='firm_wall',t=0.);return
  if phase=='firm_wall':
   goal=state['center']+u.Vector(320,0,0);call('UpdateMassAwareGrab',goal,u.Rotator())
   if t<3.:return
   f['wall_body_x_cm']=m.get_world_location().x-state['center'].x;f['wall_goal_error_cm']=(m.get_world_location()-goal).length();f['wall_contact_force']=float(state['player'].get_editor_property('MassGrabForceLimit'))
   checks['static_wall_blocks']=f['wall_body_x_cm']<67 and f['wall_goal_error_cm']>200 and abs(f['wall_contact_force']-20000)<1
   cleanup();origin=u.Vector(100000,138000,24000);state['center']=origin
   box(origin+u.Vector(0,0,-50),u.Vector(8,8,1))
   manual_body(origin+u.Vector(0,0,100));state.update(phase='firm_floor',t=0.);return
  if phase=='firm_floor':
   goal=state['center']+u.Vector(0,0,-120);call('UpdateMassAwareGrab',goal,u.Rotator())
   if t<3.:return
   f['floor_body_z_cm']=m.get_world_location().z-state['center'].z
   checks['static_floor_blocks']=f['floor_body_z_cm']>23
   cleanup();p=state['player'];p.character_movement.set_movement_mode(u.MovementMode.MOVE_NONE)
   p.set_actor_location(u.Vector(100000,142000,24000),False,True)
   controller=u.GameplayStatics.get_player_controller(state['world'],0);controller.set_control_rotation(u.Rotator())
   camera=p.get_editor_property('Camera')
   tr=u.Transform(location=camera.get_world_location()+u.Vector(200,0,-40),scale=u.Vector(1,1,1))
   block=gs.call_method('BeginDeferredActorSpawnFromClass',args=(state['world'],block_class,tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
   move=block.get_editor_property('Move');block.set_editor_property('Move',type(move).cast(1) if hasattr(type(move),'cast') else 1)
   block.set_editor_property('CanGrab',True)
   block=gs.call_method('FinishSpawningActor',args=(block,tr,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT));state['actors'].append(block)
   bm=block.get_editor_property('StaticMesh');bm.set_simulate_physics(True)
   assert block.call_method('CanInteract'),'Test block must use its normal movable/grabbable mode'
   call('GrabBlock',block)
   state.update(phase='firm_camera',t=0.,controller=controller,block=block,camera=camera,camera_drops=0,camera_samples=[]);return
  if phase=='firm_camera':
   # Abrupt 180-degree view changes exercise the real EventGraph and its drop timer.
   yaw=0. if t<.7 else (180. if t<1.5 else (0. if t<2.3 else 180.))
   state['controller'].set_control_rotation(u.Rotator(yaw=yaw))
   if state['player'].get_editor_property('HeldBlock')!=state['block']:state['camera_drops']+=1
   desired=state['player'].get_editor_property('MassGrabDesiredLocation');bm=state['block'].get_editor_property('StaticMesh');loc=bm.get_world_location()
   state['camera_samples'].append({'t':t,'game_dt':u.GameplayStatics.get_world_delta_seconds(state['world']),'physics_error':(loc-desired).length(),'body':[loc.x,loc.y,loc.z],'goal':[desired.x,desired.y,desired.z],'active':bool(state['player'].get_editor_property('MassGrabActive')),'stuck':float(state['player'].get_editor_property('StuckTime')),'can_interact':str(state['block'].call_method('CanInteract'))})
   if t<4.:return
   f['camera_drop_frames']=state['camera_drops'];checks['camera_turn_keeps_grab']=state['camera_drops']==0
   f['camera_body_simulating']=state['block'].get_editor_property('StaticMesh').is_simulating_physics()
   f['camera_samples']=state['camera_samples']
   stable=[]
   for sample in state['camera_samples']:
    st=sample['t'];since=st-(0. if st<.7 else (.7 if st<1.5 else (1.5 if st<2.3 else 2.3)))
    if since>.45:stable.append(sample['physics_error'])
   f['camera_max_settled_error_cm']=max(stable) if stable else 1e6
   checks['camera_turn_settles']=f['camera_max_settled_error_cm']<30.
   checks['camera_turn_keeps_grab']=checks['camera_turn_keeps_grab'] and f['camera_body_simulating']
   f['camera_final_force_limit']=float(state['player'].get_editor_property('MassGrabForceLimit'))
   call('DropBlock');cleanup();done()
 except Exception:base_finish(traceback.format_exc())
write();handle=u.register_slate_post_tick_callback(tick)
le.editor_request_begin_play()

