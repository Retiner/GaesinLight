"""Back up the loaded hazard Blueprint and inspect its Green recovery path."""
import unreal as u,json,datetime,traceback
from pathlib import Path
folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/HazardRecovery';folder.mkdir(parents=True,exist_ok=True)
report={'success':False,'assets':{}}
try:
 assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play before inspecting and editing'
 lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor
 bp=u.load_asset('/Game/BluePrint/BP_FallingHazardBlock');assert bp
 backup=u.AssetToolsHelpers.get_asset_tools().duplicate_asset('BP_FallingHazardBlock_PreRecoverySpeed_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'),'/Game/Developers/CodexBackups',bp)
 assert backup and u.EditorAssetLibrary.save_loaded_asset(backup,False);report['backup']=backup.get_path_name()
 for path in ['/Game/BluePrint/BP_FallingHazardBlock','/Game/BluePrint/BP_AvilityBlock']:
  bp=u.load_asset(path);r={'graphs':{},'defaults':{}};report['assets'][path]=r
  r['parent']=str(u.EditorAssetLibrary.find_asset_data(path).get_tag_value('ParentClass'))
  for gr in lib.list_graphs(bp):
   r['graphs'][gr.get_name()]=[{'name':n.get_name(),'title':str(n.get_node_title()),'class':n.get_class().get_name(),'pins':[{'name':str(p.get_pin_name()),'value':str(p.get_pin_value()),'links':[{'node':q.get_owning_node().get_name(),'pin':str(q.get_pin_name())} for q in p.list_connected_pins()]} for p in list(n.list_input_pins())+list(n.list_output_pins())]} for n in GE.get_graph_editor(gr).list_all_nodes()]
  cdo=u.get_default_object(lib.generated_class(bp))
  for prop in ['RecoverySpeed','GreenRecoverySpeed','GreenReturnSpeed','ReturnSpeed','GreenRecoverSpeed','GreenReturnInterpSpeed']:
   try:r['defaults'][prop]=str(cdo.get_editor_property(prop))
   except Exception:pass
 report['success']=True
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'inspection.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
