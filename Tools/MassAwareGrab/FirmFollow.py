"""Firm free-space following, preserving the mass-scaled contact force cap."""
import unreal as u,json,traceback
from pathlib import Path
root=Path(u.Paths.project_dir());folder=Path(u.Paths.project_saved_dir())/'CodexDiagnostics/MassAwareGrab'
report={'success':False,'stage':'init'}
try:
 assert not u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world(),'Stop PIE first'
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
 M='/Script/Engine.KismetMathLibrary.';C='/Script/Engine.PhysicsConstraintComponent.';P='/Script/Engine.PrimitiveComponent.';S='/Script/Engine.KismetSystemLibrary.';SC='/Script/Engine.SceneComponent.'
 def reset(name):
  g=G(name,True);g.e.remove_nodes([n for n in g.e.list_all_nodes() if not isinstance(n,u.K2Node_FunctionEntry)]);return g
 g=G('RefreshMassGrabDrive',True);real=lib.get_basic_type_by_name('real');boolean=lib.get_basic_type_by_name('bool');vec=lib.get_struct_type(u.Vector.static_struct())
 for name,typ,val,edit in [('GrabFreeAcceleration',real,'30000.0',True),('GrabBreakDistance',real,'500.0',True),('GrabBreakDelay',real,'1.0',True),('GrabContactMargin',real,'2.0',True),('MassGrabBlocked',boolean,'false',False),('MassGrabLocalGrip',vec,'(X=0,Y=0,Z=0)',False),('MassGrabDesiredLocation',vec,'(X=0,Y=0,Z=0)',False)]:
  try:g.e.add_member_variable(name,typ,val)
  except Exception:pass
  lib.set_blueprint_variable_instance_editable(bp,name,edit);lib.set_blueprint_variable_category(bp,name,'Mass Aware Grab')
 report['stage']='refresh'
 g=reset('RefreshMassGrabDrive')
 mass=g.call(P+'GetMass',self=g.get('MassGrabComponent')).find_result_pin()
 mass=g.call(M+'FMax',A=mass,B='0.1').find_result_pin();e=g.chain(g.entry(),g.set('MassGrabCurrentMass',mass))
 accel=g.call(M+'SelectFloat',A=g.get('GrabMaxAcceleration'),B=g.get('GrabFreeAcceleration'),bPickA=g.get('MassGrabBlocked')).find_result_pin()
 force=g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),accel)
 e=g.chain(e,g.set('MassGrabForceLimit',force))
 torque=g.op('Multiply_DoubleDouble',g.get('MassGrabForceLimit'),g.get('GrabTorqueLeverArm'));e=g.chain(e,g.set('MassGrabTorqueLimit',torque))
 def scaled(key):return g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),g.get(key))
 velocity=g.call(P+'GetPhysicsLinearVelocity',self=g.get('MassGrabComponent'),BoneName=g.get('MassGrabBoneName')).find_result_pin()
 speed=g.call(M+'VSize',A=velocity).find_result_pin()
 brake=g.op('Divide_DoubleDouble',g.op('Multiply_DoubleDouble',g.get('GrabLinearStiffnessPerKg'),speed),g.call(M+'FMax',A=g.get('GrabFreeAcceleration'),B='1.0').find_result_pin())
 adaptive=g.call(M+'FMax',A=g.get('GrabLinearDampingPerKg'),B=brake).find_result_pin()
 damping=g.call(M+'SelectFloat',A=g.get('GrabLinearDampingPerKg'),B=adaptive,bPickA=g.get('MassGrabBlocked')).find_result_pin()
 damping=g.op('Multiply_DoubleDouble',g.get('MassGrabCurrentMass'),damping)
 g.chain(e,g.call(C+'SetLinearDriveParams',self=g.get('MassGrabConstraint'),PositionStrength=scaled('GrabLinearStiffnessPerKg'),VelocityStrength=damping,InForceLimit=g.get('MassGrabForceLimit')),g.call(C+'SetAngularDriveParams',self=g.get('MassGrabConstraint'),PositionStrength=scaled('GrabAngularStiffnessPerKg'),VelocityStrength=scaled('GrabAngularDampingPerKg'),InForceLimit=g.get('MassGrabTorqueLimit')))
 report['stage']='start offset'
 g=G('StartMassAwareGrab',True)
 if not any(str(n.get_node_title())=='Set MassGrabLocalGrip' for n in g.e.list_all_nodes()):
  entry=g.e.list_nodes_of_class(u.K2Node_FunctionEntry)[0]
  tr=g.call(SC+'K2_GetComponentToWorld',self=entry.find_output_pin('Component')).find_result_pin()
  local=g.call(M+'InverseTransformLocation',T=tr,Location=entry.find_output_pin('Location')).find_result_pin()
  setter=g.set('MassGrabLocalGrip',local);blocked=g.set('MassGrabBlocked','false')
  old=next(n for n in g.e.list_all_nodes() if str(n.get_node_title())=='Set MassGrabBoneName')
  links=list(old.find_then_pin().list_connected_pins());old.find_then_pin().break_pin_links()
  e=g.chain(old.find_then_pin(),setter,blocked)
  for q in links:wire(e,q)
 report['stage']='update'
 g=reset('UpdateMassAwareGrab');entry=g.e.list_nodes_of_class(u.K2Node_FunctionEntry)[0];inp=lambda n:entry.find_output_pin(n)
 branch=g.node(g.e.add_branch_node());wire(g.entry(),branch.find_execute_pin());wire(g.get('MassGrabActive'),branch.find_input_pin('Condition'))
 g.chain(branch.find_output_pin('else'),g.call('/Script/Engine.PhysicsHandleComponent.SetTargetLocationAndRotation',self=g.get('PhysicsHandle'),NewLocation=inp('NewLocation'),NewRotation=inp('NewRotation')))
 e=g.gate(branch.find_then_pin(),g.call(S+'IsValid',Object=g.get('MassGrabComponent')).find_result_pin())
 ct=g.call(SC+'K2_GetComponentToWorld',self=g.get('MassGrabComponent')).find_result_pin()
 actual_grip=g.call(M+'TransformLocation',T=ct,Location=g.get('MassGrabLocalGrip')).find_result_pin()
 delta=g.op('Subtract_VectorVector',inp('NewLocation'),actual_grip)
 bounds=g.call(S+'GetComponentBounds',Component=g.get('MassGrabComponent'))
 center=bounds.find_output_pin('Origin');extent=bounds.find_output_pin('BoxExtent')
 margin=g.call(M+'MakeVector',X=g.get('GrabContactMargin'),Y=g.get('GrabContactMargin'),Z=g.get('GrabContactMargin')).find_result_pin()
 half=g.op('Add_VectorVector',extent,margin);end=g.op('Add_VectorVector',center,delta)
 owner=g.call('/Script/Engine.ActorComponent.GetOwner',self=g.get('MassGrabComponent')).find_result_pin()
 trace=g.call(S+'BoxTraceSingleByProfile',Start=center,End=end,HalfSize=half,Orientation='(Pitch=0,Yaw=0,Roll=0)',ProfileName='PhysicsActor',bTraceComplex='false',DrawDebugType='None',bIgnoreSelf='true')
 arraynames=[str(x) for x in g.e.list_available_nodes([]) if str(x).split('|')[-1] in ['MakeArray','배열만들기']]
 report['array_names']=arraynames;assert arraynames,'Make Array action unavailable'
 arr=g.node(g.e.create_node_from_name(arraynames[0],u.Vector2D(0,0),[]))
 wire(arr.find_output_pin('Array'),trace.find_input_pin('ActorsToIgnore'));wire(owner,arr.find_input_pin('[0]'))
 e=g.chain(e,g.set('MassGrabDesiredLocation',inp('NewLocation')),trace,g.set('MassGrabBlocked',trace.find_output_pin('ReturnValue')),g.call('RefreshMassGrabDrive'))
 target=g.call(M+'MakeTransform',Location=inp('NewLocation'),Rotation=inp('NewRotation'),Scale='(X=1,Y=1,Z=1)').find_result_pin()
 g.chain(e,g.call(C+'SetConstraintReferenceFrame',self=g.get('MassGrabConstraint'),Frame='Frame2',RefFrame=target),g.call(P+'WakeRigidBody',self=g.get('MassGrabComponent'),BoneName=g.get('MassGrabBoneName')))
 report['stage']='break distance'
 g=G('EventGraph',True)
 for oldname,newname in [('MaxHoldGap','GrabBreakDistance'),('StuckDelay','GrabBreakDelay')]:
  for old in list(g.e.list_all_nodes()):
   if str(old.get_node_title())!='Get '+oldname:continue
   p=old.find_output_pin(oldname);links=list(p.list_connected_pins())
   if any(str(q.get_owning_node().get_node_title())=='Select Float' for q in links):continue
   p.break_pin_links()
   sel=g.call(M+'SelectFloat',A=g.get(newname),B=p,bPickA=g.get('MassGrabActive')).find_result_pin()
   for q in links:wire(sel,q)
 report['stage']='compile'
 lib.compile_blueprint(bp)
 report['errors']=[{'graph':gr.get_name(),'error':n.error_msg} for gr in lib.list_graphs(bp) for n in GE.get_graph_editor(gr).list_nodes_with_errors()]
 assert not report['errors'],report['errors']
 cdo=u.get_default_object(lib.generated_class(bp));report['previous_defaults']={}
 for name,value in [('GrabLinearStiffnessPerKg',14400.),('GrabLinearDampingPerKg',240.),('GrabAngularStiffnessPerKg',250000.),('GrabAngularDampingPerKg',20000.)]:
  report['previous_defaults'][name]=float(cdo.get_editor_property(name));cdo.set_editor_property(name,value)
 assert u.EditorAssetLibrary.save_loaded_asset(bp,False)
 report.update(success=True,stage='saved')
except Exception:report['error']=traceback.format_exc();u.log_error(report['error'])
(folder/'firm-apply.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if not report['success']:raise RuntimeError(report.get('error','Apply failed'))
