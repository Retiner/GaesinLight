import unreal as u,json
from pathlib import Path
lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor;out={}
for path in ['/Game/BluePrint/BP_Charactor','/Game/BluePrint/BP_Floodlight_Puzzle','/Game/BluePrint/BP_Floodlight']:
 bp=u.load_asset(path)
 if not bp:continue
 cdo=u.get_default_object(lib.generated_class(bp));r={'graphs':{},'components':[],'defaults':{}};out[path]=r
 for prop in ['use_controller_rotation_yaw','use_controller_rotation_pitch','use_controller_rotation_roll','HeldDistance','HeldDownOffset']:
  try:r['defaults'][prop]=str(cdo.get_editor_property(prop))
  except Exception:pass
 if isinstance(cdo,u.Character):
  r['movement']={p:str(cdo.character_movement.get_editor_property(p)) for p in ['orient_rotation_to_movement','use_controller_desired_rotation','rotation_rate','enable_physics_interaction','push_force_factor','initial_push_force_factor','touch_force_factor','repulsion_force']}
 ss=u.get_engine_subsystem(u.SubobjectDataSubsystem);sf=u.SubobjectDataBlueprintFunctionLibrary
 for h in ss.k2_gather_subobject_data_for_blueprint(bp):
  ob=sf.get_object(sf.get_data(h));d={'name':ob.get_name(),'class':ob.get_class().get_name()}
  if isinstance(ob,u.SceneComponent):
   d.update(parent=str(ob.get_attach_parent()),relative_location=str(ob.get_editor_property('relative_location')),relative_rotation=str(ob.get_editor_property('relative_rotation')))
  if isinstance(ob,u.PrimitiveComponent):
   d.update(pawn=str(ob.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)),profile=str(ob.get_collision_profile_name()),sim=ob.is_simulating_physics())
  r['components'].append(d)
 if 'Charactor' not in path:
  for gr in lib.list_graphs(bp):
   r['graphs'][gr.get_name()]=[{'name':n.get_name(),'title':str(n.get_node_title()),'pins':[{'name':str(p.get_pin_name()),'val':str(p.get_pin_value()),'links':[(q.get_owning_node().get_name(),str(q.get_pin_name())) for q in p.list_connected_pins()]} for p in list(n.list_input_pins())+list(n.list_output_pins())]} for n in GE.get_graph_editor(gr).list_all_nodes()]
(Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab/side-structure.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
