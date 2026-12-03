"""Back up the current HUD, then standardize the common F/G interaction text."""
import unreal as u
import json,hashlib,datetime,shutil,traceback,uuid
from pathlib import Path

root=Path(u.Paths.project_dir()).resolve()
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]
backup=root/'Saved/CodexBackups'/('InteractionUI-Apply-'+stamp)
backup.mkdir(parents=True,exist_ok=False)
report={'success':False,'asset':'/Game/UI/WBP_HUD','backup_dir':str(backup)}
result=root/'Saved/CodexDiagnostics/InteractionUI-apply-result.json'
result.parent.mkdir(parents=True,exist_ok=True)

def widget(bp):
    matches=[t for t in u.ObjectIterator(u.TextBlock) if t.get_name()=='InteractText' and isinstance(t.get_outer(),u.WidgetTree) and t.get_outer().get_outer()==bp]
    assert len(matches)==1,'Expected one InteractText in the source WBP_HUD WidgetTree: '+str(len(matches))
    return matches[0]

def values(t):
    slot=t.get_editor_property('slot')
    shadow=t.get_editor_property('shadow_color_and_opacity')
    offset=t.get_editor_property('shadow_offset')
    font=t.get_editor_property('font')
    outline=font.get_editor_property('outline_settings')
    alignment=slot.get_alignment();size=slot.get_size();position=slot.get_position()
    return {'justification':str(t.get_editor_property('justification')),'pixel_snapping':str(t.get_editor_property('pixel_snapping')),
            'shadow_color':[shadow.r,shadow.g,shadow.b,shadow.a],'shadow_offset':[offset.x,offset.y],
            'font_object':str(font.get_editor_property('font_object')),'typeface':str(font.get_editor_property('typeface_font_name')),
            'font_size':float(font.get_editor_property('size')),'outline_size':outline.get_editor_property('outline_size'),
            'auto_size':slot.get_auto_size(),'size':[size.x,size.y],'alignment':[alignment.x,alignment.y],'position':[position.x,position.y]}

try:
    assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play before applying the saved HUD style.'
    bp=u.load_asset(report['asset']);assert bp
    t=widget(bp);slot=t.get_editor_property('slot')
    assert isinstance(slot,u.CanvasPanelSlot),'InteractText must be in a Canvas Panel.'
    report['before']=values(t)
    source=root/'Content/UI/WBP_HUD.uasset';disk_backup=backup/'WBP_HUD.before.uasset'
    shutil.copy2(source,disk_backup)
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest(source)==digest(disk_backup),'Disk backup hash mismatch'
    report['disk_backup']={'file':str(disk_backup),'sha256':digest(disk_backup)}
    # This also preserves the editor's loaded state, including unsaved changes.
    snapshot=u.AssetToolsHelpers.get_asset_tools().duplicate_asset('WBP_HUD_PreInteractionStyle_'+stamp.replace('-','_'),'/Game/Developers/CodexBackups',bp)
    assert snapshot and u.EditorAssetLibrary.save_loaded_asset(snapshot,False),'Could not save the editor-state backup'
    report['editor_backup']=snapshot.get_path_name()
    (backup/'before.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    font=t.get_editor_property('font');outline=font.get_editor_property('outline_settings')
    outline.set_editor_property('outline_size',0);font.set_editor_property('outline_settings',outline)
    t.set_editor_property('justification',u.TextJustify.LEFT)
    t.set_editor_property('pixel_snapping',u.WidgetPixelSnapping.SNAP_TO_PIXEL)
    t.set_shadow_color_and_opacity(u.LinearColor(0,0,0,.8))
    t.set_shadow_offset(u.Vector2D(1,1))
    t.set_font(font)
    # Fixed layout keeps the first F line stable when single-line and F/G hints change.
    slot.set_auto_size(False)
    slot.set_size(u.Vector2D(400,100))
    alignment=slot.get_alignment();slot.set_alignment(u.Vector2D(alignment.x,0))
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    errors=[]
    if hasattr(u,'BlueprintGraphEditor') and hasattr(u.BlueprintEditorLibrary,'list_graphs'):
        errors=[{'graph':g.get_name(),'error':n.error_msg} for g in u.BlueprintEditorLibrary.list_graphs(bp) for n in u.BlueprintGraphEditor.get_graph_editor(g).list_nodes_with_errors()]
    else:
        status=str(bp.get_editor_property('status'));assert 'ERROR' not in status.upper(),status
    assert not errors,errors
    report['compile_errors']=errors
    report['after']=values(widget(bp))
    after=report['after']
    assert 'LEFT' in after['justification'].upper()
    assert 'SNAP_TO_PIXEL' in after['pixel_snapping'].upper()
    assert after['auto_size'] is False and after['size']==[400,100]
    assert after['shadow_offset']==[1,1] and abs(after['shadow_color'][3]-.8)<.00001
    assert after['outline_size']==0
    for key in ['font_object','typeface','font_size','position']:
        assert after[key]==report['before'][key],key+' unexpectedly changed'
    assert u.EditorAssetLibrary.save_loaded_asset(bp,False),'HUD save failed'
    report['saved_sha256']=digest(source);report['success']=True
    u.log('Interaction HUD style applied and saved. Backup: '+str(backup))
except Exception:
    report['error']=traceback.format_exc();u.log_error(report['error'])
finally:
    data=json.dumps(report,ensure_ascii=False,indent=2)
    result.write_text(data,encoding='utf-8');(backup/'result.json').write_text(data,encoding='utf-8')
