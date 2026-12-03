"""Validate the real ability-tick decay paths and unchanged non-Green charging."""
import unreal as u,json,traceback
from pathlib import Path
folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/HazardRecovery'
result={'success':False,'state':'starting','cases':[]}
hazard_cls=u.EditorAssetLibrary.load_blueprint_class('/Game/BluePrint/BP_FallingHazardBlock');parent_cls=u.EditorAssetLibrary.load_blueprint_class('/Game/BluePrint/BP_AvilityBlock')
gs=u.get_default_object(u.GameplayStatics);sys=u.get_default_object(u.load_class(None,'/Script/Engine.KismetSystemLibrary'))
le=u.get_editor_subsystem(u.LevelEditorSubsystem);actors=[];ticks=[0]
perf=u.get_default_object(u.load_class(None,'/Script/UnrealEd.EditorPerformanceSettings'));throttle=perf.get_editor_property('bThrottleCPUWhenNotForeground');perf.set_editor_property('bThrottleCPUWhenNotForeground',False)
def write():(folder/'test.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
def set_raw(a,name,value,kind):sys.call_method('Set'+kind+'PropertyByName',args=(a,u.Name(name),value))
def real(a,name,value):
 old=float(a.get_editor_property(name))
 set_raw(a,name,value,'Double')
 assert abs(float(a.get_editor_property(name))-value)<1e-6,(name,old,value)
def spawn(world,cls,index):
 tr=u.Transform(location=u.Vector(100000,170000+index*1000,30000),scale=u.Vector(1,1,1))
 a=gs.call_method('BeginDeferredActorSpawnFromClass',args=(world,cls,tr,u.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN,None,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT))
 if cls==hazard_cls:a.set_editor_property('WaitForStartSignal',True)
 a=gs.call_method('FinishSpawningActor',args=(a,tr,u.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT));a.set_actor_tick_enabled(False);actors.append(a);return a
def finish(error=None):
 if error:result['error']=error
 for a in actors:
  if u.SystemLibrary.is_valid(a):a.destroy_actor()
 perf.set_editor_property('bThrottleCPUWhenNotForeground',throttle)
 result['settings_restored']=perf.get_editor_property('bThrottleCPUWhenNotForeground')==throttle;result['state']='finished';write()
 u.unregister_slate_post_tick_callback(callback);le.editor_request_end_play()
def tick(dt):
 try:
  world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
  if not world:return
  ticks[0]+=1
  if ticks[0]<25 or u.GameplayStatics.get_world_delta_seconds(world)>.04:return
  hazard=spawn(world,hazard_cls,0);parent=spawn(world,parent_cls,1)
  result['hazard_default']=float(hazard.get_editor_property('RecoverySpeed'));result['parent_default']=float(parent.get_editor_property('RecoverySpeed'))
  delta=u.GameplayStatics.get_world_delta_seconds(world);result['delta']=delta
  def case(label,a,speed,color,state,lit,expect):
   a.set_editor_property('RecoverySpeed',speed)
   set_raw(a,'AbilitySpent',False,'Bool');set_raw(a,'IsLit',lit,'Bool');set_raw(a,'SkyBlueRecovering',False,'Bool')
   set_raw(a,'AvilityColor',color,'Byte');set_raw(a,'CurrentState',color,'Byte');set_raw(a,'AvilityState',state,'Byte')
   for name,val in [('ChargeAlpha',.5),('HoldRemain',0.),('GChargeTime',1.),('RChargeTime',1.),('AvilityCoolTime',2.)]:real(a,name,val)
   a.call_method('AvilityTick')
   alpha=float(a.get_editor_property('ChargeAlpha'));rate=(alpha-.5)/delta
   result['cases'].append({'case':label,'speed':speed,'alpha':alpha,'rate_per_second':rate,'expected':expect,'pass':abs(rate-expect)<.005})
  for speed in [.25,2.,0.]:
   case('partial_green_'+str(speed),hazard,speed,3,0,False,-speed)
   case('cooling_green_'+str(speed),hazard,speed,3,2,False,-speed)
  for speed in [.25,2.]:
   case('green_charging_'+str(speed),hazard,speed,3,0,True,1.)
   case('red_partial_unchanged_'+str(speed),hazard,speed,1,0,False,-1.)
   case('red_cooling_unchanged_'+str(speed),hazard,speed,1,2,False,-.5)
  case('parent_green_legacy',parent,-1.,3,0,False,-1.)
  case('parent_green_cooling_legacy',parent,-1.,3,2,False,-.5)
  # Very high speed must clamp at zero instead of making the gauge negative.
  hazard.set_editor_property('RecoverySpeed',10000.);set_raw(hazard,'AvilityColor',3,'Byte');set_raw(hazard,'CurrentState',3,'Byte');set_raw(hazard,'AvilityState',0,'Byte');set_raw(hazard,'IsLit',False,'Bool');real(hazard,'ChargeAlpha',.5);hazard.call_method('AvilityTick')
  result['zero_clamp']=float(hazard.get_editor_property('ChargeAlpha'))==0.
  result['success']=all(x['pass'] for x in result['cases']) and result['zero_clamp'] and result['hazard_default']==.5 and result['parent_default']==-1.
  finish()
 except Exception:finish(traceback.format_exc())
write();callback=u.register_slate_post_tick_callback(tick);le.editor_request_begin_play()
