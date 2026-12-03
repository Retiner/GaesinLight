"""User-approved, file-only editor link limited to this hazard recovery task.

No network listener. Only Inspect.py, Apply.py and Test.py in this directory
can run. Each requested file must match its supplied SHA-256. Stop disables
the callback; otherwise it expires after two hours. Inspection runs on connect.
"""
import unreal as u,json,time,hashlib,traceback
from pathlib import Path

scripts=Path(u.Paths.project_dir()).resolve()/'Tools/HazardRecovery'
folder=Path(u.Paths.project_saved_dir()).resolve()/'CodexDiagnostics/HazardRecovery'
folder.mkdir(parents=True,exist_ok=True)
allowed={'Inspect':'Inspect.py','Apply':'Apply.py','Test':'Test.py'}
started=time.monotonic();last_id=[None];last_poll=[0.]
# A new connection must not replay the previous session's Stop or mutation.
try:last_id[0]=json.loads((folder/'request.json').read_text(encoding='utf-8-sig')).get('id')
except (ValueError,OSError):pass
state={'connected':True,'expires_after_seconds':7200,'scope':'BP_FallingHazardBlock Green recovery setting, backup and validation; no network ports'}

def write(name,data):
    (folder/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')

def run(action,expected_hash=None):
    file=scripts/allowed[action]
    code=file.read_bytes()
    if expected_hash and hashlib.sha256(code).hexdigest()!=expected_hash:raise RuntimeError('Task script hash mismatch')
    ns={'__name__':'__main__','__file__':str(file)}
    exec(compile(code.decode('utf-8-sig'),str(file),'exec'),ns)

def stop():
    u.unregister_slate_post_tick_callback(handle)
    state['connected']=False;write('connection.json',state)
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    u.log('Hazard recovery task link stopped.')

def poll(dt):
    now=time.monotonic()
    if now-started>7200:stop();return
    if now-last_poll[0]<.25:return
    last_poll[0]=now
    request=folder/'request.json'
    if not request.exists():return
    try:data=json.loads(request.read_text(encoding='utf-8-sig'))
    except (ValueError,OSError):return
    if data.get('id')==last_id[0]:return
    last_id[0]=data.get('id');response={'id':last_id[0],'action':data.get('action')}
    try:
        action=data.get('action')
        if action=='Stop':
            response['success']=True;write('response.json',response);stop();return
        if action not in allowed:raise RuntimeError('Action outside the approved hazard recovery task')
        if not data.get('sha256'):raise RuntimeError('Missing task script hash')
        run(action,data['sha256']);response['success']=True
    except Exception:response.update(success=False,error=traceback.format_exc());u.log_error(response['error'])
    write('response.json',response)

assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop Play before connecting the hazard recovery task.'
u.EditorPythonScripting.set_keep_python_script_alive(True)
handle=u.register_slate_post_tick_callback(poll)
write('connection.json',state)
try:run('Inspect')
except Exception:write('inspection.json',{'success':False,'error':traceback.format_exc()})
u.log('Hazard recovery task link ready. No network listener is used.')

