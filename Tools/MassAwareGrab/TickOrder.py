"""Publish the character's hold target before the native handle consumes it."""
import unreal as u,json,datetime,traceback
from pathlib import Path
folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab';report={'success':False}
try:
 if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();raise RuntimeError('Stopping PIE; retry after the editor finishes stopping')
 bp=u.load_asset('/Game/BluePrint/BP_Charactor');lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor
 marker=folder/'tick-order-backup.json'
 if not marker.exists():
  name='BP_Charactor_PreGrabTickOrder_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
  backup=u.AssetToolsHelpers.get_asset_tools().duplicate_asset(name,'/Game/Developers/CodexBackups',bp)
  assert backup and u.EditorAssetLibrary.save_loaded_asset(backup,False)
  marker.write_text(json.dumps({'asset':backup.get_path_name()},indent=2),encoding='utf-8')
 report['backup']=json.loads(marker.read_text())
 def wire(a,b):assert a.is_valid() and b.is_valid() and a.try_create_connection(b)
 if not lib.find_graph(bp,'ConfigureGrabTickOrder'):
  ge=GE.create_and_edit_function_graph(bp,'ConfigureGrabTickOrder')
  def get(name):return ge.add_get_member_variable_node(name).find_output_pin(name)
  h=get('PhysicsHandle');m=get('CharacterMovement')
  owner=ge.add_call_function_node('/Script/Engine.ActorComponent.GetOwner');wire(h,owner.find_self_pin())
  a=ge.add_call_function_node('/Script/Engine.ActorComponent.AddTickPrerequisiteActor');wire(h,a.find_self_pin());wire(owner.find_result_pin(),a.find_input_pin('PrerequisiteActor'))
  b=ge.add_call_function_node('/Script/Engine.ActorComponent.AddTickPrerequisiteComponent');wire(h,b.find_self_pin());wire(m,b.find_input_pin('PrerequisiteComponent'))
  wire(ge.find_graph_entry_pin(),a.find_execute_pin());wire(a.find_then_pin(),b.find_execute_pin())
 for graphname,entryname in [('EventGraph','K2Node_Event_3'),('StartMassAwareGrab',None)]:
  ge=GE.get_graph_editor_by_name(bp,graphname)
  entry=next(n for n in ge.list_all_nodes() if n.get_name()==entryname) if entryname else ge.list_nodes_of_class(u.K2Node_FunctionEntry)[0]
  p=entry.find_then_pin();links=list(p.list_connected_pins())
  if any(str(q.get_owning_node().get_node_title()).replace(' ','')=='ConfigureGrabTickOrder' for q in links):continue
  call=ge.add_call_function_node('ConfigureGrabTickOrder');assert call
  p.break_pin_links();wire(p,call.find_execute_pin())
  for q in links:wire(call.find_then_pin(),q)
 lib.compile_blueprint(bp)
 report['errors']=[{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(bp) for n in GE.get_graph_editor(gr).list_nodes_with_errors()];assert not report['errors'],report['errors']
 assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
 report['success']=True
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'tick-order-apply.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report['error'])
