"""Transient PIE comparison of native and capped grabbing, with real simulated bodies."""
import unreal as u,json,time,traceback
from pathlib import Path
folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab'
result={'success':False,'state':'starting','cases':[]};state={'phase':'world','t':0.,'index':0,'actors':[]}
result['collision_response_api']=[x for x in dir(u.CollisionResponseType) if not x.startswith('_')]
cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
block_class=u.EditorAssetLibrary.load_blueprint_class('/Game/BluePrint/BP_AvilityBlock')
flood_class=u.EditorAssetLibrary.load_blueprint_class('/Game/BluePrint/BP_Floodlight_Puzzle')
gs=u.get_default_object(u.GameplayStatics);le=u.get_editor_subsystem(u.LevelEditorSubsystem)
cases=[('native_light_vs_heavy',False,10.,1000.),('capped_light_vs_heavy',True,10.,1000.),('capped_light_vs_medium',True,10.,100.),('capped_heavy_vs_medium',True,200.,100.)]
def write():
 (folder/'test.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
def finish(error=None):
 if error:result['error']=error
 result['state']='finished';write()
 u.unregister_slate_post_tick_callback(handle)
 le.editor_request_end_play()
def spawn(cls,loc,scale):
 tr=u.Transform(location=loc,scale=scale)
 a=gs.call_method('BeginDeferredActorSpawnFromClass',args=(state['world'],cls,tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
 a=gs.call_method('FinishSpawningActor',args=(a,tr,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
 state['actors'].append(a);return a
def box(loc,scale,mass=None):
 a=spawn(u.StaticMeshActor,loc,scale);m=a.static_mesh_component
 m.set_mobility(u.ComponentMobility.MOVABLE);m.set_static_mesh(cube);m.set_collision_profile_name('PhysicsActor')
 m.set_collision_response_to_channel(u.CollisionChannel.ECC_PAWN,u.CollisionResponseType.ECR_IGNORE)
 if mass is not None:m.set_simulate_physics(True);m.set_mass_override_in_kg('None',mass,True)
 return a,m
def call(name,*args):return state['player'].call_method(name,args=args)
def begin_case():
 name,enabled,hm,tm=cases[state['index']]
 player=state['player'];player.set_editor_property('EnableMassAwareGrab',enabled)
 # Each comparison uses the same shape, floor and speed, in isolated lanes.
 origin=u.Vector(100000,100000+state['index']*3000,20000)
 floor,_=box(origin+u.Vector(400,0,-50),u.Vector(20,6,1))
 a,m=box(origin+u.Vector(0,0,26),u.Vector(.5,.5,.5),hm)
 b,n=box(origin+u.Vector(70,0,26),u.Vector(.5,.5,.5),tm)
 state.update(held=m,target=n,origin=origin,start=n.get_world_location(),t=0.,phase='settle',case={'name':name,'enabled':enabled,'held_mass_kg':hm,'target_mass_kg':tm})
 result['state']=name;write()
def tick(dt):
 try:
  state['t']+=dt
  if state['phase']=='world':
   w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
   if not w:
    if state['t']>20:raise RuntimeError('PIE did not start')
    return
   player=u.GameplayStatics.get_player_character(w,0)
   if not player:return
   state.update(world=w,player=player);begin_case();return
  if state['phase']=='settle':
   if state['t']<.6:return
   m=state['held'];state['grip']=m.get_world_location();state['rot']=m.get_world_rotation()
   call('StartMassAwareGrab',m,u.Name('None'),state['grip'],state['rot'])
   state.update(t=0.,phase='push');return
  if state['phase']=='push':
   t=state['t'];grip=state['grip']+u.Vector(min(t/2.,1.)*260.,0,0)
   call('UpdateMassAwareGrab',grip,state['rot'])
   if t<3.:return
   m=state['held'];n=state['target'];rec=state['case']
   rec.update(target_displacement_cm=(n.get_world_location()-state['start']).length(),target_x_cm=n.get_world_location().x-state['start'].x,held_x_cm=m.get_world_location().x-state['grip'].x,actual_held_mass_kg=m.get_mass(),actual_target_mass_kg=n.get_mass(),force_limit=float(state['player'].get_editor_property('MassGrabForceLimit')))
   call('StopMassAwareGrab')
   rec['released']=not state['player'].get_editor_property('MassGrabActive') and state['player'].get_editor_property('MassGrabComponent') is None
   rec['physics_preserved']=m.is_simulating_physics()
   result['cases'].append(rec);write()
   for a in state['actors']:a.destroy_actor()
   state['actors']=[];state['index']+=1
   if state['index']<len(cases):begin_case();return
   state['player'].set_editor_property('EnableMassAwareGrab',True)
   # Changing mass while held must refresh the cap; off-center grab must keep its offset.
   _,m=box(u.Vector(100000,120000,20026),u.Vector(.5,.5,.5),10.)
   state['held']=m;state['grip']=m.get_world_location()+u.Vector(0,0,20)
   call('StartMassAwareGrab',m,u.Name('None'),state['grip'],u.Rotator())
   m.set_mass_override_in_kg('None',200.,True)
   call('UpdateMassAwareGrab',state['grip'],u.Rotator())
   result['mass_refresh_force_limit']=float(state['player'].get_editor_property('MassGrabForceLimit'))
   state.update(phase='offset',t=0.);return
  if state['phase']=='offset':
   call('UpdateMassAwareGrab',state['grip'],u.Rotator())
   if state['t']<1.:return
   result['offcenter_grip_error_cm']=(state['held'].get_world_location()+u.Vector(0,0,20)-state['grip']).length()
   state.update(phase='rotate',t=0.);return
  if state['phase']=='rotate':
   call('UpdateMassAwareGrab',state['grip'],u.Rotator(yaw=90.))
   if state['t']<2.:return
   yaw=state['held'].get_world_rotation().yaw
   result['rotation_error_degrees']=abs((yaw-90.+180.)%360.-180.)
   call('StopMassAwareGrab')
   for a in state['actors']:a.destroy_actor()
   state['actors']=[]
   # Exercise actual block grab/drop wrappers and its surrounding collision state.
   block=spawn(block_class,u.Vector(100000,120000,21000),u.Vector(1,1,1))
   bm=block.get_editor_property('StaticMesh');bm.set_simulate_physics(True)
   call('GrabBlock',block)
   result['real_block_grab_active']=bool(state['player'].get_editor_property('MassGrabActive'))
   result['real_block_held_reference']=state['player'].get_editor_property('HeldBlock')==block
   call('DropBlock')
   result['real_block_released']=not state['player'].get_editor_property('MassGrabActive') and state['player'].get_editor_property('HeldBlock') is None
   block.destroy_actor()
   player=state['player'];player.character_movement.set_movement_mode(u.MovementMode.MOVE_NONE)
   player.set_actor_location(u.Vector(100000,120000,22000),False,True)
   camera=player.get_editor_property('Camera')
   flood=spawn(flood_class,camera.get_world_location()+camera.get_forward_vector()*100.,u.Vector(1,1,1))
   flood.set_editor_property('CanGrab',True)
   body=flood.get_editor_property('Body')
   # Align its body with the interaction trace, without editing transient BP properties.
   flood.set_actor_location(flood.get_actor_location()+camera.get_world_location()+camera.get_forward_vector()*100.-body.get_world_location(),False,True)
   call('FindTarget')
   result['floodlight_trace_selected']=player.get_editor_property('FocusTarget')==flood
   call('TryInteract')
   result['real_floodlight_grab_active']=bool(state['player'].get_editor_property('MassGrabActive'))
   result['real_floodlight_held_reference']=state['player'].get_editor_property('HeldFloodlight')==flood
   call('DropFloodlight')
   result['real_floodlight_released']=not state['player'].get_editor_property('MassGrabActive') and state['player'].get_editor_property('HeldFloodlight') is None
   flood.destroy_actor()
   c=result['cases'];result['checks']={'release_all':all(x['released'] and x['physics_preserved'] for x in c),'mass_preserved':all(abs(x['actual_held_mass_kg']-x['held_mass_kg'])<.1 and abs(x['actual_target_mass_kg']-x['target_mass_kg'])<.1 for x in c),'light_resists_heavy':c[1]['target_x_cm']<max(5.,c[0]['target_x_cm']*.25),'held_mass_changes_push':c[3]['target_x_cm']>c[2]['target_x_cm']+20.,'mass_refresh':abs(result['mass_refresh_force_limit']-400000)<10,'offset_preserved':result['offcenter_grip_error_cm']<10,'block_integration':result['real_block_grab_active'] and result['real_block_held_reference'] and result['real_block_released']}
   result['checks']['floodlight_integration']=result['real_floodlight_grab_active'] and result['real_floodlight_held_reference'] and result['real_floodlight_released']
   result['checks']['rotation_follow']=result['rotation_error_degrees']<10.
   result['success']=all(result['checks'].values());finish()
 except Exception:finish(traceback.format_exc())
write();handle=u.register_slate_post_tick_callback(tick)
le.editor_request_begin_play()




