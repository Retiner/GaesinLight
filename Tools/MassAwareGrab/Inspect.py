"""Back up loaded character state and inspect grabbing graphs; no gameplay edits."""
import unreal as u,json,datetime,hashlib,shutil,traceback
from pathlib import Path

folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab'
folder.mkdir(parents=True,exist_ok=True)
report={'success':False,'graphs':{},'physics_handles':[]}
try:
    assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play before connecting for BP inspection and backup.'
    bp=u.load_asset('/Game/BluePrint/BP_Charactor');assert bp
    lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor
    stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backup=u.AssetToolsHelpers.get_asset_tools().duplicate_asset('BP_Charactor_PreMassGrab_'+stamp,'/Game/Developers/CodexBackups',bp)
    assert backup and u.EditorAssetLibrary.save_loaded_asset(backup,False)
    report['editor_backup']=backup.get_path_name()
    for gr in lib.list_graphs(bp):
        report['graphs'][gr.get_name()]=[{'name':n.get_name(),'title':str(n.get_node_title()),'class':n.get_class().get_name(),'pins':[{'name':str(p.get_pin_name()),'value':str(p.get_pin_value()),'type':str(p.get_pin_type()),'links':[{'node':q.get_owning_node().get_name(),'pin':str(q.get_pin_name())} for q in p.list_connected_pins()]} for p in list(n.list_input_pins())+list(n.list_output_pins())]} for n in GE.get_graph_editor(gr).list_all_nodes()]
    ss=u.get_engine_subsystem(u.SubobjectDataSubsystem);sf=u.SubobjectDataBlueprintFunctionLibrary
    report['components']=[]
    for h in ss.k2_gather_subobject_data_for_blueprint(bp):
        obj=sf.get_object(sf.get_data(h));rec={'name':obj.get_name(),'class':obj.get_class().get_name()};report['components'].append(rec)
        if isinstance(obj,u.PhysicsHandleComponent):
            rec=dict(rec)
            for prop in ['linear_stiffness','linear_damping','angular_stiffness','angular_damping','interpolation_speed','soft_linear_constraint','soft_angular_constraint','interpolate_target']:
                try:rec[prop]=str(obj.get_editor_property(prop))
                except Exception:pass
            report['physics_handles'].append(rec)
    cdo=u.get_default_object(lib.generated_class(bp));report['defaults']={}
    for prop in ['HeldDistance','HeldDownOffset','MaxHoldGap','StuckDelay','StuckTime','HeldBlock','HeldFloodlight','PhysicsHandle']:
        try:report['defaults'][prop]=str(cdo.get_editor_property(prop))
        except Exception:pass
    report['api']={'graph_editor':[x for x in dir(GE) if not x.startswith('_')],'subobject':[x for x in dir(ss) if not x.startswith('_')]}
    report['success']=True
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'inspection.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('Mass-aware grab inspection: '+str(report['success']))
