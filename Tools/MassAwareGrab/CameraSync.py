"""Synchronize the spring arm before hold-target calculation only while carrying."""
import unreal as u,json,datetime,traceback
from pathlib import Path
root=Path(u.Paths.project_dir());folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab';report={'success':False}
try:
 if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();raise RuntimeError('Stopping PIE; retry Apply after stopping')
 exec((root/'Tools/Create-EndingLevels.py').read_text(encoding='utf-8').split("r=Path(u.Paths.project_saved_dir())")[0],globals())
 def call(this,f,**args):
  n=this.e.add_call_function_node(f);assert n,'Missing '+f
  this.node(n)
  for k,v in sorted(args.items(),key=lambda item:not isinstance(item[1],u.BlueprintGraphPin)):
   p=n.find_input_pin(k);assert p.is_valid(),f+' missing '+k
   this.feed(v,p)
  return n
 G.call=call;lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor;bp=u.load_asset('/Game/BluePrint/BP_Charactor')
 marker=folder/'camera-sync-backup.json'
 if not marker.exists():
  name='BP_Charactor_PreCameraSync_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
  backup=u.AssetToolsHelpers.get_asset_tools().duplicate_asset(name,'/Game/Developers/CodexBackups',bp)
  assert backup and u.EditorAssetLibrary.save_loaded_asset(backup,False)
  marker.write_text(json.dumps({'asset':backup.get_path_name()},indent=2),encoding='utf-8')
 report['backup']=json.loads(marker.read_text())
 ss=u.get_engine_subsystem(u.SubobjectDataSubsystem);sf=u.SubobjectDataBlueprintFunctionLibrary
 spring=next(sf.get_object(sf.get_data(h)) for h in ss.k2_gather_subobject_data_for_blueprint(bp) if isinstance(sf.get_object(sf.get_data(h)),u.SpringArmComponent))
 original=spring.get_editor_property('primary_component_tick').get_editor_property('tick_group')
 assert original==u.TickingGroup.TG_POST_PHYSICS,'Unexpected spring-arm default; preserve it before applying'
 report['spring_default']=str(original)
 def reset(name):
  exists=bool(lib.find_graph(bp,name));g=G(name,exists)
  if exists:g.e.remove_nodes([n for n in g.e.list_all_nodes() if not isinstance(n,u.K2Node_FunctionEntry)])
  return g
 ac='/Script/Engine.ActorComponent.';actor='/Script/Engine.Actor.'
 g=G('StartMassAwareGrab',True)
 try:g.e.add_member_variable('GrabCameraSyncActive',lib.get_basic_type_by_name('bool'),'false')
 except Exception:pass
 lib.set_blueprint_variable_category(bp,'GrabCameraSyncActive','Grab Internals')
 g=reset('BeginGrabCameraSync')
 gate=g.node(g.e.add_branch_node());wire(g.entry(),gate.find_execute_pin());wire(g.get('GrabCameraSyncActive'),gate.find_input_pin('Condition'))
 spring=g.get('SpringArm');movement=g.get('CharacterMovement')
 owner=g.call(ac+'GetOwner',self=spring).find_result_pin()
 g.chain(gate.find_output_pin('else'),g.call(ac+'SetTickGroup',self=spring,NewTickGroup='TG_PrePhysics'),g.call(ac+'AddTickPrerequisiteComponent',self=spring,PrerequisiteComponent=movement),g.call(actor+'AddTickPrerequisiteComponent',self=owner,PrerequisiteComponent=spring),g.set('GrabCameraSyncActive','true'))
 g=reset('EndGrabCameraSync')
 e=g.gate(g.entry(),g.get('GrabCameraSyncActive'));spring=g.get('SpringArm');owner=g.call(ac+'GetOwner',self=spring).find_result_pin()
 g.chain(e,g.call(actor+'RemoveTickPrerequisiteComponent',self=owner,PrerequisiteComponent=spring),g.call(ac+'RemoveTickPrerequisiteComponent',self=spring,PrerequisiteComponent=g.get('CharacterMovement')),g.call(ac+'SetTickGroup',self=spring,NewTickGroup='TG_PostPhysics'),g.set('GrabCameraSyncActive','false'))
 # Begin sync after a valid grab has been initialized, and restore it whenever released.
 ge=GE.get_graph_editor_by_name(bp,'StartMassAwareGrab')
 setter=next(n for n in ge.list_all_nodes() if str(n.get_node_title())=='Set MassGrabActive')
 p=setter.find_then_pin();links=list(p.list_connected_pins())
 if not any(str(q.get_owning_node().get_node_title()).replace(' ','')=='BeginGrabCameraSync' for q in links):
  n=ge.add_call_function_node('BeginGrabCameraSync');p.break_pin_links();wire(p,n.find_execute_pin())
  for q in links:wire(n.find_then_pin(),q)
 ge=GE.get_graph_editor_by_name(bp,'StopMassAwareGrab');p=ge.find_graph_entry_pin();links=list(p.list_connected_pins())
 if not any(str(q.get_owning_node().get_node_title()).replace(' ','')=='EndGrabCameraSync' for q in links):
  n=ge.add_call_function_node('EndGrabCameraSync');p.break_pin_links();wire(p,n.find_execute_pin())
  for q in links:wire(n.find_then_pin(),q)
 # Return to the original camera-space targeting, now calculated after camera synchronization.
 ge=GE.get_graph_editor_by_name(bp,'EventGraph');nodes={n.get_name():n for n in ge.list_all_nodes()}
 for source,destinations in [('K2Node_CallFunction_60',['K2Node_PromotableOperator_0','K2Node_PromotableOperator_22']),('K2Node_CallFunction_66',['K2Node_PromotableOperator_14'])]:
  for destination in destinations:
   p=nodes[destination].find_input_pin('A');p.break_pin_links();wire(nodes[source].find_result_pin(),p)
 lib.compile_blueprint(bp)
 report['errors']=[{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(bp) for n in GE.get_graph_editor(gr).list_nodes_with_errors()];assert not report['errors'],report['errors']
 assert u.EditorAssetLibrary.save_loaded_asset(bp,False);report['success']=True
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'camera-sync-apply.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report['error'])
