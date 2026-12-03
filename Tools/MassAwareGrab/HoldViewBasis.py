"""Use the authoritative view rotation before the spring arm updates after physics."""
import unreal as u,json,datetime,traceback
from pathlib import Path
folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab';report={'success':False}
try:
 if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();raise RuntimeError('Stopping PIE; retry Apply after stopping')
 bp=u.load_asset('/Game/BluePrint/BP_Charactor');lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor
 marker=folder/'hold-basis-backup.json'
 if not marker.exists():
  name='BP_Charactor_PreHoldViewBasis_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
  backup=u.AssetToolsHelpers.get_asset_tools().duplicate_asset(name,'/Game/Developers/CodexBackups',bp)
  assert backup and u.EditorAssetLibrary.save_loaded_asset(backup,False)
  marker.write_text(json.dumps({'asset':backup.get_path_name()},indent=2),encoding='utf-8')
 report['backup']=json.loads(marker.read_text())
 ge=GE.get_graph_editor_by_name(bp,'EventGraph')
 def wire(a,b):assert a.is_valid() and b.is_valid() and a.try_create_connection(b)
 control=next(n for n in ge.list_all_nodes() if n.get_name()=='K2Node_CallFunction_37').find_result_pin()
 report['rewired']=[]
 for nodeid,function in [('K2Node_CallFunction_60','GetForwardVector'),('K2Node_CallFunction_66','GetUpVector')]:
  old=next(n for n in ge.list_all_nodes() if n.get_name()==nodeid)
  p=old.find_result_pin();links=list(p.list_connected_pins())
  if not links:continue
  new=ge.add_call_function_node('/Script/Engine.KismetMathLibrary.'+function);assert new
  wire(control,new.find_input_pin('InRot'));p.break_pin_links()
  for q in links:wire(new.find_result_pin(),q)
  report['rewired'].append({'original':nodeid,'new':function,'consumers':len(links)})
 lib.compile_blueprint(bp)
 report['errors']=[{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(bp) for n in GE.get_graph_editor(gr).list_nodes_with_errors()];assert not report['errors'],report['errors']
 assert u.EditorAssetLibrary.save_loaded_asset(bp,False);report['success']=True
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'hold-basis-apply.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report['error'])
