"""Verify native-handle parity outside physics contact and mass-limited pushing in contact."""
from pathlib import Path
src=Path(__file__).with_name('TestMassComparison.py').read_text(encoding='utf-8').split('def tick(dt):')[0]
exec(compile(src.replace("folder/'test.json'","folder/'native-test.json'"),'<fixture helpers>','exec'),globals())
perf=u.get_default_object(u.load_class(None,'/Script/UnrealEd.EditorPerformanceSettings'))
old_throttle=perf.get_editor_property('bThrottleCPUWhenNotForeground');perf.set_editor_property('bThrottleCPUWhenNotForeground',False)
old_finish=finish
def finish(error=None):
 perf.set_editor_property('bThrottleCPUWhenNotForeground',old_throttle)
 result['background_throttle_restored']=perf.get_editor_property('bThrottleCPUWhenNotForeground')==old_throttle
 old_finish(error)
def cleanup():
 call('StopMassAwareGrab')
 for a in state['actors']:
  if u.SystemLibrary.is_valid(a):a.destroy_actor()
 state['actors']=[]
def tick(dt):
 try:
  if state['phase']=='world':
   w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
   if not w:return
   player=u.GameplayStatics.get_player_character(w,0)
   if not player:return
   state.update(world=w,player=player);player.character_movement.set_movement_mode(u.MovementMode.MOVE_NONE)
   handle=player.get_editor_property('PhysicsHandle');state['handle']=handle
   result['native_parameters']={n:float(handle.get_editor_property(n)) for n in ['linear_stiffness','linear_damping','angular_stiffness','angular_damping','interpolation_speed']}
   begin_case();return
  state['t']+=u.GameplayStatics.get_world_delta_seconds(state['world']);t=state['t'];player=state['player'];handle=state['handle']
  if state['phase']=='settle':
   if t<.6:return
   m=state['held'];state['grip']=m.get_world_location();state['rot']=m.get_world_rotation()
   call('StartMassAwareGrab',m,u.Name('None'),state['grip'],state['rot'])
   state['case']['starts_with_native_handle']=handle.get_grabbed_component()==m
   state.update(phase='push',t=0.,contact_frames=0);return
  if state['phase']=='push':
   call('UpdateMassAwareGrab',state['grip']+u.Vector(min(t/2.,1.)*260,0,0),state['rot'])
   if player.get_editor_property('MassGrabContactMode'):state['contact_frames']+=1
   if t<3.:return
   m=state['held'];n=state['target'];rec=state['case'];rec.update(target_x_cm=n.get_world_location().x-state['start'].x,actual_held_mass_kg=m.get_mass(),actual_target_mass_kg=n.get_mass(),contact_frames=state['contact_frames'])
   if rec['enabled']:
    # Removing the contacted object must immediately return to the native handle.
    n.get_owner().destroy_actor();call('UpdateMassAwareGrab',m.get_world_location(),m.get_world_rotation())
    rec['returns_to_native']=handle.get_grabbed_component()==m and not player.get_editor_property('MassGrabContactMode')
   call('StopMassAwareGrab');rec['released']=handle.get_grabbed_component() is None and not player.get_editor_property('MassGrabContactMode') and not player.get_editor_property('MassGrabActive');rec['physics_preserved']=m.is_simulating_physics()
   rec['camera_restored']=not player.get_editor_property('GrabCameraSyncActive') and player.get_editor_property('SpringArm').get_editor_property('primary_component_tick').get_editor_property('tick_group')==u.TickingGroup.TG_POST_PHYSICS
   result['cases'].append(rec);cleanup();state['index']+=1;write()
   if state['index']<len(cases):begin_case();return
   player.set_editor_property('EnableMassAwareGrab',True)
   origin=u.Vector(100000,130000,24000);state['origin']=origin
   box(origin+u.Vector(100,0,0),u.Vector(.2,8,8))
   _,m=box(origin,u.Vector(.5,.5,.5),10.);state['held']=m
   call('StartMassAwareGrab',m,u.Name('None'),origin,u.Rotator())
   state.update(phase='wall',t=0.,wall_native=True);return
  if state['phase']=='wall':
   m=state['held'];call('UpdateMassAwareGrab',state['origin']+u.Vector(320,0,0),u.Rotator())
   state['wall_native']=state['wall_native'] and handle.get_grabbed_component()==m and not player.get_editor_property('MassGrabContactMode')
   if t<2.:return
   result['wall_uses_original_handle']=state['wall_native'];result['wall_body_x_cm']=m.get_world_location().x-state['origin'].x
   cleanup();player.set_actor_location(u.Vector(100000,140000,24000),False,True)
   controller=u.GameplayStatics.get_player_controller(state['world'],0);controller.set_control_rotation(u.Rotator())
   camera=player.get_editor_property('Camera');tr=u.Transform(location=camera.get_world_location()+camera.get_forward_vector()*200.,scale=u.Vector(1,1,1))
   block=gs.call_method('BeginDeferredActorSpawnFromClass',args=(state['world'],block_class,tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
   move=block.get_editor_property('Move');block.set_editor_property('Move',type(move).cast(1) if hasattr(type(move),'cast') else 1);block.set_editor_property('CanGrab',True)
   block=gs.call_method('FinishSpawningActor',args=(block,tr,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT));state['actors'].append(block)
   assert block.call_method('CanInteract')
   call('GrabBlock',block)
   state.update(phase='camera',t=0.,block=block,controller=controller,camera=camera,native_frames=0,total_frames=0,drops=0);return
  if state['phase']=='camera':
   import math
   state['controller'].set_control_rotation(u.Rotator(yaw=45.*math.sin(t*2.)))
   state['total_frames']+=1
   if player.get_editor_property('HeldBlock')!=state['block']:state['drops']+=1
   if handle.get_grabbed_component()==state['block'].get_editor_property('StaticMesh') and not player.get_editor_property('MassGrabContactMode'):state['native_frames']+=1
   if t<3.:return
   result['camera_drops']=state['drops'];result['camera_native_all_frames']=state['native_frames']==state['total_frames']
   call('DropBlock');result['block_release_native']=handle.get_grabbed_component() is None
   cleanup()
   camera=state['camera'];flood=spawn(flood_class,camera.get_world_location()+camera.get_forward_vector()*100.,u.Vector(1,1,1));flood.set_editor_property('CanGrab',True);body=flood.get_editor_property('Body')
   flood.set_actor_location(flood.get_actor_location()+camera.get_world_location()+camera.get_forward_vector()*100.-body.get_world_location(),False,True)
   call('FindTarget');call('TryInteract')
   result['floodlight_original_grab']=player.get_editor_property('HeldFloodlight')==flood and handle.get_grabbed_component()==body and not player.get_editor_property('MassGrabContactMode')
   call('DropFloodlight');result['floodlight_release_native']=handle.get_grabbed_component() is None
   cleanup();c=result['cases']
   # The fixed-wall check verifies unchanged native handling. It is not a new anti-tunnelling test.
   result['checks']={'original_parameters':result['native_parameters']=={'linear_stiffness':750.,'linear_damping':200.,'angular_stiffness':1500.,'angular_damping':500.,'interpolation_speed':50.},'all_grabs_start_native':all(x['starts_with_native_handle'] for x in c),'light_resists_heavy':abs(c[1]['target_x_cm'])<max(5.,c[0]['target_x_cm']*.25),'held_mass_changes_push':c[3]['target_x_cm']>c[2]['target_x_cm']+20.,'mass_preserved':all(abs(x['actual_held_mass_kg']-x['held_mass_kg'])<.1 and abs(x['actual_target_mass_kg']-x['target_mass_kg'])<.1 for x in c),'contact_only_when_enabled':c[0]['contact_frames']==0 and all(x['contact_frames']>0 for x in c[1:]),'returns_to_native':all(x.get('returns_to_native',True) for x in c),'release_and_physics':all(x['released'] and x['physics_preserved'] for x in c),'wall_original':result['wall_uses_original_handle'],'camera_original':result['camera_drops']==0 and result['camera_native_all_frames'],'block_release':result['block_release_native'],'floodlight_original':result['floodlight_original_grab'] and result['floodlight_release_native']}
   result['checks']['camera_restored_after_release']=all(x['camera_restored'] for x in c) and not player.get_editor_property('GrabCameraSyncActive')
   result['success']=all(result['checks'].values());finish()
 except Exception:finish(traceback.format_exc())
write();handle=u.register_slate_post_tick_callback(tick);le.editor_request_begin_play()
