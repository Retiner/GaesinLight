import unreal as u,json
from pathlib import Path
lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor;report={}
for path,names in [('/Game/BluePrint/BP_AvilityBlock',['CanInteract']),('/Game/BluePrint/BP_Charactor',['StartMassAwareGrab','RefreshMassGrabDrive'])]:
 bp=u.load_asset(path);out={}
 for name in names:
  ge=GE.get_graph_editor_by_name(bp,name)
  if not ge:continue
  out[name]=[{'name':n.get_name(),'title':str(n.get_node_title()),'pins':[{'name':str(p.get_pin_name()),'val':str(p.get_pin_value()),'links':[(q.get_owning_node().get_name(),str(q.get_pin_name())) for q in p.list_connected_pins()]} for p in list(n.list_input_pins())+list(n.list_output_pins())]} for n in ge.list_all_nodes()]
 report[path]=out
 bp=u.load_asset(path);cdo=u.get_default_object(lib.generated_class(bp))
 out['defaults']={}
 for prop in ['CanGrab','CanGrabAtStageOne','Fixed','IsFixed','BlockType','SizeStage','GrabLinearStiffnessPerKg','GrabLinearDampingPerKg']:
  try:out['defaults'][prop]=str(cdo.get_editor_property(prop))
  except Exception:pass
(Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab/follow-structure.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
