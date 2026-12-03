"""Measure lateral departure with a fixed camera, separating character and rigid-body rotation."""
from pathlib import Path
MOVEMENT_TEST_KIND='floodlight'
src=Path(__file__).with_name('TestMovementOrder.py').read_text(encoding='utf-8').split('\ndef tick(dt):')[0]
exec(compile(src,'<departure fixture>','exec'),globals())
def write():(folder/'departure.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
base_variant=variant
cases=[(True,90.,False),(True,90.,True),(True,-90.,True)]
def variant():
 p=state['player'];call('EndGrabCameraSync')
 base_variant();orient,yaw,sync=cases[state['variant']]
 state['player'].character_movement.set_editor_property('orient_rotation_to_movement',orient)
 state['player'].set_actor_rotation(u.Rotator(yaw=yaw),False)
def tick(dt):
 try:
  if state['phase']=='world':
   w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
   if not w:return
   p=u.GameplayStatics.get_player_character(w,0)
   if not p:return
   state.update(world=w,player=p,origin=u.Vector(100000,160000,24000))
   state['original_spring_group']=p.get_editor_property('SpringArm').get_editor_property('primary_component_tick').get_editor_property('tick_group')
   _,m=box(state['origin']+u.Vector(0,0,-50),u.Vector(100,100,1));m.set_collision_response_to_channel(u.CollisionChannel.ECC_PAWN,u.CollisionResponseType.ECR_BLOCK)
   variant();return
  p=state['player'];body=state['body'];cam=state['camera'];gd=u.GameplayStatics.get_world_delta_seconds(state['world'])
  if state['phase']=='warm':
   state['warm_frames']=state['warm_frames']+1 if gd<.04 else 0
   if state['warm_frames']>=30:
    target=cam.get_world_location()+cam.get_forward_vector()*100.
    state['block'].set_actor_location(state['block'].get_actor_location()+target-body.get_world_location(),False,True);body.set_world_location(target,False,True)
    body.set_simulate_physics(True)
    syslib=u.get_default_object(u.load_class(None,'/Script/Engine.KismetSystemLibrary'))
    syslib.call_method('SetObjectPropertyByName',args=(p,u.Name('FocusTarget'),state['block']));call('TryInteract')
    if p.get_editor_property('HeldFloodlight')!=state['block']:
     state['grab_attempts']=state.get('grab_attempts',0)+1
     assert state['grab_attempts']<30,'Departure test could not select its floodlight'
     return
    state['grab_attempts']=0
    if not cases[state['variant']][2]:call('EndGrabCameraSync')
    state['held_spring_group']=str(p.get_editor_property('SpringArm').get_editor_property('primary_component_tick').get_editor_property('tick_group'))
    components=[]
    for c in state['block'].get_components_by_class(u.PrimitiveComponent):
     components.append({'name':c.get_name(),'pawn':str(c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)),'sim':c.is_simulating_physics(),'collision':str(c.get_collision_enabled())})
    state['collisions']=components;state.update(phase='run',t=0.)
   return
  state['t']+=gd;t=state['t'];state['controller'].set_control_rotation(u.Rotator())
  inp=1. if 1.<t<2.6 else 0.
  p.add_movement_input(u.Vector(1,0,0),inp,True)
  ml=u.get_default_object(u.load_class(None,'/Script/Engine.KismetMathLibrary'))
  grip=ml.call_method('TransformLocation',args=(body.call_method('K2_GetComponentToWorld'),p.get_editor_property('MassGrabLocalGrip')))
  goal=p.get_editor_property('MassGrabDesiredLocation');com=body.get_center_of_mass();pivot=body.get_world_location();cp=cam.get_world_location();right=cam.get_right_vector()
  state['samples'].append({'t':t,'dt':gd,'input':inp,'speed':p.get_velocity().length(),'actor_yaw':p.get_actor_rotation().yaw,'camera_yaw':cam.get_world_rotation().yaw,'body_yaw':body.get_world_rotation().yaw,'camera':[cp.x,cp.y,cp.z],'goal':[goal.x,goal.y,goal.z],'grip_lateral':(grip-cp).dot(right),'pivot_lateral':(pivot-cp).dot(right),'com_lateral':(com-cp).dot(right),'anchor_com_offset':(grip-com).length(),'contact':bool(p.get_editor_property('MassGrabContactMode')),'held':p.get_editor_property('HeldFloodlight')==state['block']})
  if t<3.6:return
  samples=state['samples'];initial=[q for q in samples if .6<q['t']<1.];during=[q for q in samples if 1.<q['t']<1.8]
  baseline=statistics.mean(q['pivot_lateral'] for q in initial)
  result['variants'].append({'orient':cases[state['variant']][0],'initial_yaw':cases[state['variant']][1],'sync_camera':cases[state['variant']][2],'baseline_lateral':baseline,'departure_lateral_cm':max(abs(q['pivot_lateral']-baseline) for q in during),'max_camera_y_change':max(q['camera'][1] for q in samples)-min(q['camera'][1] for q in samples),'collisions':state['collisions'],'samples':samples})
  call('DropFloodlight')
  result['variants'][-1]['held_spring_group']=state['held_spring_group']
  result['variants'][-1]['camera_restored']=p.get_editor_property('SpringArm').get_editor_property('primary_component_tick').get_editor_property('tick_group')==state['original_spring_group'] and not p.get_editor_property('GrabCameraSyncActive')
  state['block'].destroy_actor();write();state['variant']+=1
  if state['variant']<len(cases):variant();return
  fixed=[v for v in result['variants'] if v['sync_camera']]
  result['checks']={'lateral_departure_below_1cm':all(v['departure_lateral_cm']<1 for v in fixed),'grabs_kept':all(q['held'] for v in result['variants'] for q in v['samples']),'no_mass_contact_switch':all(not q['contact'] for v in result['variants'] for q in v['samples']),'goal_stays_centered':all(abs(q['goal'][1]-q['camera'][1])<.01 for v in fixed for q in v['samples'])}
  result['checks']['camera_restored_after_drop']=all(v['camera_restored'] for v in result['variants'])
  result['success']=all(result['checks'].values());finish()
 except Exception:finish(traceback.format_exc())
write();handle=u.register_slate_post_tick_callback(tick);le.editor_request_begin_play()
