"""Use the original Physics Handle except during contact with another simulated body."""
import unreal as u,json,datetime,traceback
from pathlib import Path
root=Path(u.Paths.project_dir());folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab'
report={'success':False,'stage':'init'}
try:
 if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
  u.get_editor_subsystem(u.LevelEditorSubsystem).editor_request_end_play()
  raise RuntimeError('Stopping PIE; retry Apply after the editor finishes stopping')
 exec((root/'Tools/Create-EndingLevels.py').read_text(encoding='utf-8').split("r=Path(u.Paths.project_saved_dir())")[0],globals())
 def call(this,f,**args):
  n=this.e.add_call_function_node(f);assert n,'Missing function '+f
  this.node(n)
  for k,v in sorted(args.items(),key=lambda item:not isinstance(item[1],u.BlueprintGraphPin)):
   p=n.find_input_pin(k);assert p.is_valid(),f+' missing pin '+k
   this.feed(v,p)
  return n
 G.call=call
 lib=u.BlueprintEditorLibrary;GE=u.BlueprintGraphEditor;bp=u.load_asset('/Game/BluePrint/BP_Charactor')
 backupmarker=folder/'native-backup.json'
 if not backupmarker.exists():
  stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
  backup=u.AssetToolsHelpers.get_asset_tools().duplicate_asset('BP_Charactor_PreNativeGrab_'+stamp,'/Game/Developers/CodexBackups',bp)
  assert backup and u.EditorAssetLibrary.save_loaded_asset(backup,False)
  backupmarker.write_text(json.dumps({'asset':backup.get_path_name()},indent=2),encoding='utf-8')
 report['backup']=json.loads(backupmarker.read_text())
 M='/Script/Engine.KismetMathLibrary.';C='/Script/Engine.PhysicsConstraintComponent.';P='/Script/Engine.PrimitiveComponent.';S='/Script/Engine.KismetSystemLibrary.';SC='/Script/Engine.SceneComponent.';H='/Script/Engine.PhysicsHandleComponent.'
 def reset(name):
  existing=bool(lib.find_graph(bp,name));g=G(name,existing)
  if existing:g.e.remove_nodes([n for n in g.e.list_all_nodes() if not isinstance(n,u.K2Node_FunctionEntry)])
  return g
 def branch(g,e,condition):
  n=g.node(g.e.add_branch_node());wire(e,n.find_execute_pin());g.feed(condition,n.find_input_pin('Condition'));return n
 def transform(g):return g.call(SC+'K2_GetComponentToWorld',self=g.get('MassGrabComponent')).find_result_pin()
 def grip(g):return g.call(M+'TransformLocation',T=transform(g),Location=g.get('MassGrabLocalGrip')).find_result_pin()
 g=G('StartMassAwareGrab',True)
 for name,typ,val in [('MassGrabContactMode',lib.get_basic_type_by_name('bool'),'false'),('PushContactEnterMargin',lib.get_basic_type_by_name('real'),'10.0'),('PushContactExitMargin',lib.get_basic_type_by_name('real'),'16.0')]:
  try:g.e.add_member_variable(name,typ,val)
  except Exception:pass
  lib.set_blueprint_variable_instance_editable(bp,name,name!='MassGrabContactMode');lib.set_blueprint_variable_category(bp,name,'Mass Aware Push')
 report['stage']='stop'
 g=reset('StopMassAwareGrab')
 g.chain(g.entry(),g.call(C+'BreakConstraint',self=g.get('MassGrabConstraint')),g.call(H+'ReleaseComponent',self=g.get('PhysicsHandle')),g.set('MassGrabContactMode','false'),g.set('MassGrabActive','false'),g.set('MassGrabBlocked','false'),g.set('MassGrabComponent','None'))
 report['stage']='start native'
 g=reset('StartMassAwareGrab');en=g.e.list_nodes_of_class(u.K2Node_FunctionEntry)[0];inp=lambda n:en.find_output_pin(n)
 e=g.chain(g.entry(),g.call('StopMassAwareGrab'))
 e=g.gate(e,g.call(S+'IsValid',Object=inp('Component')).find_result_pin())
 local=g.call(M+'InverseTransformLocation',T=g.call(SC+'K2_GetComponentToWorld',self=inp('Component')).find_result_pin(),Location=inp('Location')).find_result_pin()
 g.chain(e,g.set('MassGrabComponent',inp('Component')),g.set('MassGrabBoneName',inp('InBoneName')),g.set('MassGrabLocalGrip',local),g.call(H+'GrabComponentAtLocationWithRotation',self=g.get('PhysicsHandle'),Component=inp('Component'),InBoneName=inp('InBoneName'),Location=inp('Location'),Rotation=inp('Rotation')),g.set('MassGrabActive','true'))
 report['stage']='contact query'
 g=reset('CheckMassGrabContacts')
 e=g.chain(g.entry(),g.set('MassGrabBlocked','false'));e=g.gate(e,g.get('EnableMassAwareGrab'))
 bounds=g.call(S+'GetComponentBounds',Component=g.get('MassGrabComponent'))
 padding=g.call(M+'SelectFloat',A=g.get('PushContactExitMargin'),B=g.get('PushContactEnterMargin'),bPickA=g.get('MassGrabContactMode')).find_result_pin()
 margin=g.call(M+'MakeVector',X=padding,Y=padding,Z=padding).find_result_pin()
 ext=g.op('Add_VectorVector',bounds.find_output_pin('BoxExtent'),margin)
 overlap=g.call(S+'BoxOverlapComponents',BoxPos=bounds.find_output_pin('Origin'),Extent=ext,ComponentClassFilter='None')
 arraynames=[str(x) for x in g.e.list_available_nodes([]) if str(x).split('|')[-1] in ['MakeArray','배열만들기']];assert arraynames
 def array(target,values):
  n=g.node(g.e.create_node_from_name(arraynames[0],u.Vector2D(0,0),[]));wire(n.find_output_pin('Array'),target)
  for i,v in enumerate(values):
   if i:g.e.add_node_pin(n)
   g.feed(v,n.find_input_pin('['+str(i)+']'))
 array(overlap.find_input_pin('ObjectTypes'),['ObjectTypeQuery1','ObjectTypeQuery2','ObjectTypeQuery4'])
 array(overlap.find_input_pin('ActorsToIgnore'),[g.call('/Script/Engine.ActorComponent.GetOwner',self=g.get('MassGrabComponent')).find_result_pin()])
 loop=g.node(g.e.add_macro_node('/Engine/EditorBlueprintResources/StandardMacros.StandardMacros:ForEachLoopWithBreak'));assert loop
 wire(overlap.find_output_pin('OutComponents'),loop.find_input_pin('Array'));e=g.chain(e,overlap);wire(e,loop.find_input_pin('Exec'))
 sim=g.call(SC+'IsSimulatingPhysics',self=loop.find_output_pin('Array Element'),BoneName='None').find_result_pin()
 yes=g.gate(loop.find_output_pin('LoopBody'),sim);e=g.chain(yes,g.set('MassGrabBlocked','true'));wire(e,loop.find_input_pin('Break'))
 report['stage']='contact drive'
 g=reset('RefreshMassGrabDrive')
 mass=g.call(M+'FMax',A=g.call(P+'GetMass',self=g.get('MassGrabComponent')).find_result_pin(),B='0.1').find_result_pin()
 e=g.chain(g.entry(),g.set('MassGrabCurrentMass',mass))
 e=g.chain(e,g.set('MassGrabForceLimit',g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),g.get('GrabMaxAcceleration'))))
 e=g.chain(e,g.set('MassGrabTorqueLimit',g.op('Multiply_DoubleDouble',g.get('MassGrabForceLimit'),g.get('GrabTorqueLeverArm'))))
 def scaled(key):return g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),g.get(key))
 g.chain(e,g.call(C+'SetLinearDriveParams',self=g.get('MassGrabConstraint'),PositionStrength=scaled('GrabLinearStiffnessPerKg'),VelocityStrength=scaled('GrabLinearDampingPerKg'),InForceLimit=g.get('MassGrabForceLimit')),g.call(C+'SetAngularDriveParams',self=g.get('MassGrabConstraint'),PositionStrength=scaled('GrabAngularStiffnessPerKg'),VelocityStrength=scaled('GrabAngularDampingPerKg'),InForceLimit=g.get('MassGrabTorqueLimit')))
 report['stage']='begin contact'
 g=reset('BeginMassGrabContact');rotation=g.call(SC+'K2_GetComponentRotation',self=g.get('MassGrabComponent')).find_result_pin()
 tr=g.call(M+'MakeTransform',Location=grip(g),Rotation=rotation,Scale='(X=1,Y=1,Z=1)').find_result_pin()
 e=g.chain(g.entry(),g.call(H+'ReleaseComponent',self=g.get('PhysicsHandle')),g.call(SC+'K2_SetWorldTransform',self=g.get('MassGrabConstraint'),NewTransform=tr,bSweep='false',bTeleport='true'))
 def cc(fn,**kw):return g.call(C+fn,self=g.get('MassGrabConstraint'),**kw)
 for ax in ['X','Y','Z']:e=g.chain(e,cc('SetLinear'+ax+'Limit',ConstraintType='LCM_Free',LimitSize='0'))
 for fn,pn in [('SetAngularSwing1Limit','Swing1LimitAngle'),('SetAngularSwing2Limit','Swing2LimitAngle'),('SetAngularTwistLimit','TwistLimitAngle')]:e=g.chain(e,cc(fn,**{('ConstraintType' if 'Twist' in fn else 'MotionType'):'ACM_Free',pn:'0'}))
 for fn in ['SetLinearPositionDrive','SetLinearVelocityDrive']:e=g.chain(e,cc(fn,bEnableDriveX='true',bEnableDriveY='true',bEnableDriveZ='true'))
 g.chain(e,cc('SetAngularDriveMode',DriveMode='SLERP'),cc('SetOrientationDriveSLERP',bEnableSLERP='true'),cc('SetAngularVelocityDriveSLERP',bEnableSLERP='true'),cc('SetLinearDriveAccelerationMode',bAccelerationMode='false'),cc('SetAngularDriveAccelerationMode',bAccelerationMode='false'),cc('SetProjectionEnabled',bProjectionEnabled='false'),g.call('RefreshMassGrabDrive'),cc('SetConstrainedComponents',Component1=g.get('MassGrabComponent'),BoneName1=g.get('MassGrabBoneName'),Component2='None',BoneName2='None'),g.set('MassGrabContactMode','true'))
 report['stage']='resume native'
 g=reset('ResumeNativeGrab')
 g.chain(g.entry(),g.call(C+'BreakConstraint',self=g.get('MassGrabConstraint')),g.call(H+'GrabComponentAtLocationWithRotation',self=g.get('PhysicsHandle'),Component=g.get('MassGrabComponent'),InBoneName=g.get('MassGrabBoneName'),Location=grip(g),Rotation=g.call(SC+'K2_GetComponentRotation',self=g.get('MassGrabComponent')).find_result_pin()),g.set('MassGrabContactMode','false'))
 report['stage']='update'
 g=reset('UpdateMassAwareGrab');en=g.e.list_nodes_of_class(u.K2Node_FunctionEntry)[0];inp=lambda n:en.find_output_pin(n)
 e=g.gate(g.entry(),g.call(S+'IsValid',Object=g.get('MassGrabComponent')).find_result_pin())
 e=g.chain(e,g.set('MassGrabDesiredLocation',inp('NewLocation')),g.call('CheckMassGrabContacts'))
 mode=branch(g,e,g.get('MassGrabBlocked'))
 # Contact mode is the only path using a finite-force constraint.
 need=branch(g,mode.find_then_pin(),g.get('MassGrabContactMode'))
 begin=g.call('BeginMassGrabContact');wire(need.find_output_pin('else'),begin.find_execute_pin())
 refresh=g.call('RefreshMassGrabDrive');wire(need.find_then_pin(),refresh.find_execute_pin());wire(begin.find_then_pin(),refresh.find_execute_pin())
 tr=g.call(M+'MakeTransform',Location=inp('NewLocation'),Rotation=inp('NewRotation'),Scale='(X=1,Y=1,Z=1)').find_result_pin()
 g.chain(refresh.find_then_pin(),g.call(C+'SetConstraintReferenceFrame',self=g.get('MassGrabConstraint'),Frame='Frame2',RefFrame=tr),g.call(P+'WakeRigidBody',self=g.get('MassGrabComponent'),BoneName=g.get('MassGrabBoneName')))
 need=branch(g,mode.find_output_pin('else'),g.get('MassGrabContactMode'))
 resume=g.call('ResumeNativeGrab');wire(need.find_then_pin(),resume.find_execute_pin())
 native=g.call(H+'SetTargetLocationAndRotation',self=g.get('PhysicsHandle'),NewLocation=inp('NewLocation'),NewRotation=inp('NewRotation'))
 wire(need.find_output_pin('else'),native.find_execute_pin());wire(resume.find_then_pin(),native.find_execute_pin())
 report['stage']='restore original drop thresholds'
 g=G('EventGraph',True)
 for oldname,newname in [('MaxHoldGap','GrabBreakDistance'),('StuckDelay','GrabBreakDelay')]:
  old=next(n for n in g.e.list_all_nodes() if str(n.get_node_title())=='Get '+oldname).find_output_pin(oldname)
  remove=[]
  for node in g.e.list_all_nodes():
   a=node.find_input_pin('A')
   if a.is_valid() and any(str(q.get_owning_node().get_node_title())=='Get '+newname for q in a.list_connected_pins()):remove.append(node)
  for node in remove:
   p=node.find_output_pin('ReturnValue');links=list(p.list_connected_pins());p.break_pin_links()
   for q in links:wire(old,q)
  g.e.remove_nodes(remove)
 report['stage']='compile'
 lib.compile_blueprint(bp)
 report['errors']=[{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(bp) for n in GE.get_graph_editor(gr).list_nodes_with_errors()];assert not report['errors'],report['errors']
 cdo=u.get_default_object(lib.generated_class(bp));report['original_thresholds']={n:float(cdo.get_editor_property(n)) for n in ['MaxHoldGap','StuckDelay']}
 for name in ['GrabFreeAcceleration','GrabBreakDistance','GrabBreakDelay','GrabContactMargin']:
  lib.set_blueprint_variable_instance_editable(bp,name,False);lib.set_blueprint_variable_category(bp,name,'Deprecated Grab Tuning')
 for name in ['EnableMassAwareGrab','GrabMaxAcceleration','GrabTorqueLeverArm']:
  lib.set_blueprint_variable_category(bp,name,'Mass Aware Push')
 assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
 report.update(success=True,stage='saved')
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'native-apply.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report.get('error','Apply failed'))
