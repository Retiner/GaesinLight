"""Replace shared grab drives with mass-scaled, force-limited physics constraints."""
import unreal as u,json,traceback
from pathlib import Path
root=Path(u.Paths.project_dir());folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab'
report={'success':False,'stage':'init'}
try:
 assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop PIE before editing'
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
 assert any(str(n.get_node_title())=='GrabComponentAtLocationWithRotation' for n in GE.get_graph_editor_by_name(bp,'GrabBlock').list_all_nodes()),'Mass-aware grabbing is already installed; do not apply twice'
 M='/Script/Engine.KismetMathLibrary.';C='/Script/Engine.PhysicsConstraintComponent.';P='/Script/Engine.PrimitiveComponent.';H='/Script/Engine.PhysicsHandleComponent.'
 names=['RefreshMassGrabDrive','StartMassAwareGrab','UpdateMassAwareGrab','StopMassAwareGrab']
 for name in names:
  gr=lib.find_graph(bp,name)
  if gr:lib.remove_graph(bp,gr)
 g=G('RefreshMassGrabDrive')
 real=lib.get_basic_type_by_name('real');boolean=lib.get_basic_type_by_name('bool');obj=lib.get_object_reference_type(u.PrimitiveComponent)
 variables=[('EnableMassAwareGrab',boolean,'true',True),('GrabMaxAcceleration',real,'2000.0',True),('GrabLinearStiffnessPerKg',real,'400.0',True),('GrabLinearDampingPerKg',real,'40.0',True),('GrabAngularStiffnessPerKg',real,'40000.0',True),('GrabAngularDampingPerKg',real,'2000.0',True),('GrabTorqueLeverArm',real,'50.0',True),('MassGrabActive',boolean,'false',False),('MassGrabComponent',obj,'None',False),('MassGrabBoneName',lib.get_basic_type_by_name('name'),'None',False),('MassGrabCurrentMass',real,'0.0',False),('MassGrabForceLimit',real,'0.0',False),('MassGrabTorqueLimit',real,'0.0',False)]
 for name,typ,default,edit in variables:
  try:g.e.add_member_variable(name,typ,default)
  except Exception:pass
  lib.set_blueprint_variable_instance_editable(bp,name,edit);lib.set_blueprint_variable_category(bp,name,'Mass Aware Grab')
 ss=u.get_engine_subsystem(u.SubobjectDataSubsystem);sf=u.SubobjectDataBlueprintFunctionLibrary
 hs=ss.k2_gather_subobject_data_for_blueprint(bp)
 found=next((h for h in hs if sf.get_object(sf.get_data(h)).get_name().startswith('MassGrabConstraint')),None)
 if not found:
  rh=next(h for h in hs if sf.is_root_component(sf.get_data(h)))
  found,reason=ss.add_new_subobject(u.AddNewSubobjectParams(parent_handle=rh,new_class=u.PhysicsConstraintComponent,blueprint_context=bp))
  assert not str(reason),str(reason)
  ss.rename_subobject(found,'MassGrabConstraint')
 constraint=sf.get_object(sf.get_data(found));constraint.set_mobility(u.ComponentMobility.MOVABLE)
 # Build drive refresh; use real-valued member pins to avoid integer promotion.
 report['stage']='refresh'
 mass=g.call(P+'GetMass',self=g.get('MassGrabComponent')).find_result_pin()
 mass=g.call(M+'FMax',A=mass,B='0.1').find_result_pin()
 e=g.chain(g.entry(),g.set('MassGrabCurrentMass',mass))
 force=g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),g.get('GrabMaxAcceleration'))
 e=g.chain(e,g.set('MassGrabForceLimit',force))
 torque=g.op('Multiply_DoubleDouble',g.get('MassGrabForceLimit'),g.get('GrabTorqueLeverArm'))
 e=g.chain(e,g.set('MassGrabTorqueLimit',torque))
 def scaled(key):return g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),g.get(key))
 g.chain(e,g.call(C+'SetLinearDriveParams',self=g.get('MassGrabConstraint'),PositionStrength=scaled('GrabLinearStiffnessPerKg'),VelocityStrength=scaled('GrabLinearDampingPerKg'),InForceLimit=g.get('MassGrabForceLimit')),g.call(C+'SetAngularDriveParams',self=g.get('MassGrabConstraint'),PositionStrength=scaled('GrabAngularStiffnessPerKg'),VelocityStrength=scaled('GrabAngularDampingPerKg'),InForceLimit=g.get('MassGrabTorqueLimit')))
 report['stage']='stop'
 g=G('StopMassAwareGrab')
 g.chain(g.entry(),g.call(C+'BreakConstraint',self=g.get('MassGrabConstraint')),g.set('MassGrabActive','false'),g.set('MassGrabComponent','None'),g.call(H+'ReleaseComponent',self=g.get('PhysicsHandle')))
 report['stage']='start'
 g=G('StartMassAwareGrab')
 for n,t in [('Component',obj),('InBoneName',lib.get_basic_type_by_name('name')),('Location',lib.get_struct_type(u.Vector.static_struct())),('Rotation',lib.get_struct_type(u.Rotator.static_struct()))]:g.e.add_graph_input_parameter(n,t)
 entry=g.e.list_nodes_of_class(u.K2Node_FunctionEntry)[0]
 inp=lambda n:entry.find_output_pin(n)
 e=g.chain(g.entry(),g.call('StopMassAwareGrab'))
 branch=g.node(g.e.add_branch_node());wire(e,branch.find_execute_pin());wire(g.get('EnableMassAwareGrab'),branch.find_input_pin('Condition'))
 g.chain(branch.find_output_pin('else'),g.call(H+'GrabComponentAtLocationWithRotation',self=g.get('PhysicsHandle'),Component=inp('Component'),InBoneName=inp('InBoneName'),Location=inp('Location'),Rotation=inp('Rotation')))
 valid=g.call('/Script/Engine.KismetSystemLibrary.IsValid',Object=inp('Component')).find_result_pin()
 e=g.gate(branch.find_then_pin(),valid)
 sim=g.call('/Script/Engine.SceneComponent.IsSimulatingPhysics',self=inp('Component'),BoneName=inp('InBoneName')).find_result_pin();e=g.gate(e,sim)
 e=g.chain(e,g.set('MassGrabComponent',inp('Component')),g.set('MassGrabBoneName',inp('InBoneName')))
 tr=g.call(M+'MakeTransform',Location=inp('Location'),Rotation=inp('Rotation'),Scale='(X=1,Y=1,Z=1)').find_result_pin()
 e=g.chain(e,g.call('/Script/Engine.SceneComponent.K2_SetWorldTransform',self=g.get('MassGrabConstraint'),NewTransform=tr,bSweep='false',bTeleport='true'))
 def cc(fn,**kw):return g.call(C+fn,self=g.get('MassGrabConstraint'),**kw)
 for ax in ['X','Y','Z']:e=g.chain(e,cc('SetLinear'+ax+'Limit',ConstraintType='LCM_Free',LimitSize='0'))
 for fn,pn in [('SetAngularSwing1Limit','Swing1LimitAngle'),('SetAngularSwing2Limit','Swing2LimitAngle'),('SetAngularTwistLimit','TwistLimitAngle')]:
  e=g.chain(e,cc(fn,**{('ConstraintType' if 'Twist' in fn else 'MotionType'):'ACM_Free',pn:'0'}))
 for fn in ['SetLinearPositionDrive','SetLinearVelocityDrive']:e=g.chain(e,cc(fn,bEnableDriveX='true',bEnableDriveY='true',bEnableDriveZ='true'))
 e=g.chain(e,cc('SetAngularDriveMode',DriveMode='SLERP'),cc('SetOrientationDriveSLERP',bEnableSLERP='true'),cc('SetAngularVelocityDriveSLERP',bEnableSLERP='true'),cc('SetLinearDriveAccelerationMode',bAccelerationMode='false'),cc('SetAngularDriveAccelerationMode',bAccelerationMode='false'),cc('SetProjectionEnabled',bProjectionEnabled='false'),g.call('RefreshMassGrabDrive'),cc('SetConstrainedComponents',Component1=inp('Component'),BoneName1=inp('InBoneName'),Component2='None',BoneName2='None'),g.set('MassGrabActive','true'),g.call(P+'WakeRigidBody',self=inp('Component'),BoneName=inp('InBoneName')))
 report['stage']='update'
 g=G('UpdateMassAwareGrab')
 for n,t in [('NewLocation',lib.get_struct_type(u.Vector.static_struct())),('NewRotation',lib.get_struct_type(u.Rotator.static_struct()))]:g.e.add_graph_input_parameter(n,t)
 entry=g.e.list_nodes_of_class(u.K2Node_FunctionEntry)[0];inp=lambda n:entry.find_output_pin(n)
 branch=g.node(g.e.add_branch_node());wire(g.entry(),branch.find_execute_pin());wire(g.get('MassGrabActive'),branch.find_input_pin('Condition'))
 g.chain(branch.find_output_pin('else'),g.call(H+'SetTargetLocationAndRotation',self=g.get('PhysicsHandle'),NewLocation=inp('NewLocation'),NewRotation=inp('NewRotation')))
 e=g.gate(branch.find_then_pin(),g.call('/Script/Engine.KismetSystemLibrary.IsValid',Object=g.get('MassGrabComponent')).find_result_pin())
 tr=g.call(M+'MakeTransform',Location=inp('NewLocation'),Rotation=inp('NewRotation'),Scale='(X=1,Y=1,Z=1)').find_result_pin()
 g.chain(e,g.call('RefreshMassGrabDrive'),g.call(C+'SetConstraintReferenceFrame',self=g.get('MassGrabConstraint'),Frame='Frame2',RefFrame=tr))
 report['stage']='compile new functions'
 lib.compile_blueprint(bp)
 def errors():return [{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(bp) for n in GE.get_graph_editor(gr).list_nodes_with_errors()]
 report['errors']=errors();assert not report['errors'],report['errors']
 report['stage']='replace original call sites';replaced=[]
 for graphname,nodeids,fn in [('GrabBlock',['K2Node_CallFunction_4'],'StartMassAwareGrab'),('TryInteract',['K2Node_CallFunction_10'],'StartMassAwareGrab'),('DropBlock',['K2Node_CallFunction_0'],'StopMassAwareGrab'),('DropFloodlight',['K2Node_CallFunction_1'],'StopMassAwareGrab'),('EventGraph',['K2Node_CallFunction_33','K2Node_CallFunction_119'],'UpdateMassAwareGrab')]:
  ge=GE.get_graph_editor_by_name(bp,graphname)
  for nodeid in nodeids:
   old=next(n for n in ge.list_all_nodes() if n.get_name()==nodeid)
   new=ge.add_call_function_node(fn)
   assert new,'Cannot create '+fn
   for p in list(old.list_input_pins())+list(old.list_output_pins()):
    name=str(p.get_pin_name())
    if name=='self':continue
    q=new.find_input_pin(name)
    if not q.is_valid():q=new.find_output_pin(name)
    if not q.is_valid():continue
    links=list(p.list_connected_pins());value=str(p.get_pin_value());p.break_pin_links()
    if links:
     for other in links:wire(q,other)
    elif value and name not in ['execute','then']:literal(q,value)
   ge.remove_nodes([old]);replaced.append(graphname+':'+nodeid)
 report['replaced']=replaced
 lib.compile_blueprint(bp);report['errors']=errors();assert not report['errors'],report['errors']
 assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
 report.update(success=True,stage='saved')
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'apply.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report.get('error','Apply failed'))
