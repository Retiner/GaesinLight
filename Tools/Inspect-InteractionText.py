"""Read the active PIE interaction widgets and their text styles without changing them."""
import unreal as u
import json,traceback
from pathlib import Path

out=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/InteractionText.json'
out.parent.mkdir(parents=True,exist_ok=True)
report={'success':False,'widgets':[],'interaction_texts':[]}
def value(obj,name):
    try:return str(obj.get_editor_property(name))
    except Exception:return None
try:
    worlds=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
    if not worlds:raise RuntimeError('Start Play first, then run this script while the affected interaction text is visible.')
    library=getattr(u,'WidgetBlueprintLibrary',None) or getattr(u,'WidgetLibrary')
    widgets=library.get_all_widgets_of_class(worlds,u.UserWidget,False)
    paths={w.get_path_name():w for w in widgets}
    hud=[]
    for w in widgets:
        rec={'path':w.get_path_name(),'class':w.get_class().get_name(),'in_viewport':w.is_in_viewport(),'visibility':str(w.get_visibility()),'opacity':w.get_render_opacity()}
        report['widgets'].append(rec)
        if w.get_class().get_name().startswith('WBP_HUD_C') and rec['in_viewport']:hud.append(rec)
    report['viewport_hud_count']=len(hud)
    for text in u.ObjectIterator(u.TextBlock):
        parent=text.get_outer();owner=None
        while parent:
            if parent.get_path_name() in paths:owner=parent;break
            parent=parent.get_outer()
        if owner is None:continue
        content=str(text.get_text())
        if 'interact' not in text.get_name().lower() and not any(s in content for s in ['F:','F :','G:','놓기','내려놓기','줍기']):continue
        rec={'path':text.get_path_name(),'owner':owner.get_path_name(),'text':content,'visibility':str(text.get_visibility()),'opacity':text.get_render_opacity(),'shadow_color':value(text,'shadow_color_and_opacity'),'shadow_offset':value(text,'shadow_offset'),'color':value(text,'color_and_opacity'),'font':value(text,'font')}
        report['interaction_texts'].append(rec)
    report['success']=True
except Exception:report['error']=traceback.format_exc()
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
u.log('Interaction text diagnostic saved: '+str(out))
if report['success']:u.log('Viewport HUD count: '+str(report['viewport_hud_count'])+'; interaction text widgets: '+str(len(report['interaction_texts'])))
else:u.log_error(report['error'])
