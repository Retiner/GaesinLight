"""Expose Green Recovery Speed and decouple gauge decay from charging duration."""
import unreal as u,json,datetime,traceback
from pathlib import Path
root=Path(u.Paths.project_dir());folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/HazardRecovery';report={'success':False}
try:
 if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play();raise RuntimeError('Stopping PIE; retry after stopping')
 exec((root/'Tools/Create-EndingLevels.py').read_text(encoding='utf-8').split("r=Path(u.Paths.project_saved_dir())")[0],globals())
 def call(this,f,**args):
  n=this.e.add_call_function_node(f);assert n,'Missing '+f
  this.node(n)
  for k,v in sorted(args.items(),key=lambda item:not isinstance(item[1],u.BlueprintGraphPin)):
   p=n.find_input_pin(k);assert p.is_valid(),f+' missing '+k
   this.feed(v,p)
  return n
 G.call=call;lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor;M='/Script/Engine.KismetMathLibrary.'
 parent=u.load_asset('/Game/BluePrint/BP_AvilityBlock');hazard=u.load_asset('/Game/BluePrint/BP_FallingHazardBlock')
 marker=folder/'backups.json'
 if not marker.exists():
  backups=[];stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
  for asset in [parent,hazard]:
   b=u.AssetToolsHelpers.get_asset_tools().duplicate_asset(asset.get_name()+'_PreGreenRecovery_'+stamp,'/Game/Developers/CodexBackups',asset)
   assert b and u.EditorAssetLibrary.save_loaded_asset(b,False);backups.append(b.get_path_name())
  marker.write_text(json.dumps(backups,indent=2),encoding='utf-8')
 report['backups']=json.loads(marker.read_text())
 old=u.get_default_object(lib.generated_class(hazard));cool=float(old.get_editor_property('AvilityCoolTime'))
 report['previous_cool_time']=cool;default_speed=1./cool if cool>0 else 1.
 bp=parent;g=G('AvilityTick',True)
 new=g.e.add_member_variable('RecoverySpeed',lib.get_basic_type_by_name('real'),'-1.0')
 lib.set_blueprint_variable_instance_editable(parent,'RecoverySpeed',True);lib.set_blueprint_variable_category(parent,'RecoverySpeed','Green')
 # New parent default keeps the pre-existing decay for unrelated blocks.
 if new:
  green=g.call(M+'EqualEqual_ByteByte',A=g.get('AvilityColor'),B='3').find_result_pin()
  enabled=g.op('GreaterEqual_DoubleDouble',g.get('RecoverySpeed'),'0.0')
  use=g.call(M+'BooleanAND',A=green,B=enabled).find_result_pin()
  speed=g.call(M+'FMax',A=g.get('RecoverySpeed'),B='0.0').find_result_pin()
  report['paths']=[]
  for name in ['K2Node_PromotableOperator_6','K2Node_PromotableOperator_13']:
   node=next(n for n in g.e.list_all_nodes() if n.get_name()==name)
   delta=node.find_input_pin('A').list_connected_pins()[0]
   oldout=node.find_output_pin('ReturnValue');dest=list(oldout.list_connected_pins());oldout.break_pin_links()
   amount=g.op('Multiply_DoubleDouble',speed,delta)
   select=g.call(M+'SelectFloat',A=amount,B=oldout,bPickA=use).find_result_pin()
   for q in dest:wire(select,q)
   report['paths'].append(name)
 lib.compile_blueprint(parent)
 errors=lambda asset:[{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(asset) for n in GE.get_graph_editor(gr).list_nodes_with_errors()]
 report['parent_errors']=errors(parent);assert not report['parent_errors'],report['parent_errors']
 lib.compile_blueprint(hazard)
 h=u.get_default_object(lib.generated_class(hazard));h.set_editor_property('RecoverySpeed',default_speed)
 report['hazard_default_speed']=float(h.get_editor_property('RecoverySpeed'))
 report['parent_default_speed']=float(u.get_default_object(lib.generated_class(parent)).get_editor_property('RecoverySpeed'))
 report['category']=str(lib.get_blueprint_variable_category(parent,'RecoverySpeed'))
 report['hazard_errors']=errors(hazard);assert not report['hazard_errors'],report['hazard_errors']
 for asset in [parent,hazard]:assert u.EditorAssetLibrary.save_loaded_asset(asset,False)
 report['success']=True
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'apply.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report['error'])
