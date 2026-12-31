"""Independent buyer acceptance. Open the real .blend with --disable-autoexec first.
Normal mode tests every frame then creates ONLY a caller-designated private reversed copy.
Reverse mode separately reopened file tests altered phase and no autoexec. No manufacturing advice.
"""
import bpy, json, sys, math, hashlib, argparse, traceback, os
from pathlib import Path
from mathutils import Vector

ap=argparse.ArgumentParser()
ap.add_argument("--report",required=True,type=Path)
ap.add_argument("--reverse-copy",type=Path)
ap.add_argument("--mode",choices=("normal","reverse"),default="normal")
args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
TOL=2e-4
rows=[]; errors=[]; details={}
def require(cond,why):
    if not cond: raise AssertionError(why)
def checked(name,fn):
    try:
        details[name]=fn()
        print("PASS",name,flush=True)
        rows.append({"id":name,"pass":True})
    except Exception as e:
        print("FAIL",name,str(e),flush=True)
        rows.append({"id":name,"pass":False,"error":str(e)})
        errors.append({"id":name,"trace":traceback.format_exc()})
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
loaded=Path(bpy.data.filepath).resolve()
original_sha=sha(loaded)
scene=bpy.context.scene
def obj(name):
    o=bpy.data.objects.get(name)
    require(o is not None,"missing named object "+name)
    return o
def v3(v): return [float(q) for q in v]
def close_vector(actual,expected,name):
    x=(Vector(actual)-Vector(expected)).length
    require(x<=TOL,f"{name}: actual {v3(actual)} expected {v3(expected)}, error={x}")
    return x
def get_graph():
    bpy.context.view_layer.update()
    g=bpy.context.evaluated_depsgraph_get()
    return g
def actual_position(o,g): return o.evaluated_get(g).matrix_world.translation.copy()
def eval_points(o,g,points): return [o.evaluated_get(g).matrix_world@Vector(p) for p in points]
def frame_eval(f):
    scene.frame_set(f)
    return get_graph()
def action_curve(phase):
    ad=phase.animation_data
    require(ad and ad.action,"Phase needs native Action")
    action=ad.action; curves=[]
    try: curves+=list(action.fcurves)
    except (AttributeError,RuntimeError): pass
    for layer in getattr(action,"layers",[]):
        for strip in layer.strips:
            bag=None
            if hasattr(strip,"channelbag"):
                try: bag=strip.channelbag(ad.action_slot,ensure=False)
                except (TypeError,RuntimeError): pass
                if bag: curves+=list(bag.fcurves)
            for bag2 in getattr(strip,"channelbags",[]):
                curves+=list(bag2.fcurves)
    curves=[c for c in curves if c.data_path=='["Phase"]']
    require(curves,"missing actual Phase FCurve path")
    return curves[0]
def check_open():
    require(loaded.is_file() and loaded.suffix.lower()==".blend","not real loaded .blend")
    require((scene.frame_start,scene.frame_end,scene.render.fps)==(1,121,30),"frame start/end/fps")
    require(abs(scene.render.fps_base-1)<1e-7,"fps_base must be 1")
    require(not bpy.context.preferences.filepaths.use_scripts_auto_execute,"autoexec preference not disabled")
    require(scene.camera is not None and scene.camera.type=="CAMERA","active camera")
    require(any(o.type=="LIGHT" and not o.hide_render for o in scene.objects),"lights")
    return {"file":loaded.name,"bytes":loaded.stat().st_size,"sha256":original_sha,"version":bpy.app.version_string,"frame_start":scene.frame_start,"frame_end":scene.frame_end,"fps":scene.render.fps,"fps_base":scene.render.fps_base,"autoexecute_preference":bool(bpy.context.preferences.filepaths.use_scripts_auto_execute),"camera":scene.camera.name,"resolution":[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage],"render_engine":scene.render.engine}
def check_phase():
    phase=obj("Phase");require(phase.type=="EMPTY","Phase should be a separate Empty")
    require("Phase" in phase.keys(),"missing public Phase control")
    fc=action_curve(phase)
    k=sorted(fc.keyframe_points,key=lambda p:p.co.x)
    require(len(k)>=2,"Phase needs real keyframes")
    target=2*math.pi if args.mode=="normal" else -2*math.pi
    require(abs(k[0].co.x-1)<=TOL and abs(k[0].co.y)<=TOL,"phase start 1/0")
    require(abs(k[-1].co.x-121)<=TOL and abs(k[-1].co.y-target)<=TOL,"Phase real end key")
    require(all(x.interpolation=="LINEAR" for x in k[:-1]),"nonlinear Phase interpolation")
    return {"phase_property_path":'["Phase"]',"keyframes":[{"frame":float(x.co.x),"value":float(x.co.y),"interpolation":x.interpolation} for x in k],"action":phase.animation_data.action.name}
def check_constraints():
    O,A,B,rod,arm=[obj(n) for n in ("O","A","B","ConnectingRod","CrankArm")]
    require(len({o.as_pointer() for o in [O,A,B,rod,arm]})==5,"distinct core objects")
    require(all(o.type=="EMPTY" for o in (O,A,B)),"controls need actual Empty")
    require(rod.type=="MESH" and arm.type=="MESH","native editable meshes")
    def their(o,tcopy,ttrack):
        copies=[c for c in o.constraints if c.type=="COPY_LOCATION" and c.target==tcopy and not c.mute and c.influence>.999]
        tracks=[c for c in o.constraints if c.type=="DAMPED_TRACK" and c.target==ttrack and c.track_axis=="TRACK_X" and not c.mute and c.influence>.999]
        require(copies and tracks, o.name+" must retain actual Copy Location / Damped Track +X")
        return [{"name":c.name,"type":c.type,"target":c.target.name,"influence":c.influence,"track_axis":getattr(c,"track_axis",None)} for c in copies+tracks]
    constraints={rod.name:their(rod,A,B),arm.name:their(arm,O,A)}
    phase=obj("Phase")
    ds=[]
    for o,indices in [(A,(0,1)),(B,(0,))]:
        ad=o.animation_data
        require(ad and ad.drivers,"missing native drivers on "+o.name)
        for i in indices:
            curves=[c for c in ad.drivers if c.data_path=="location" and c.array_index==i]
            require(len(curves)==1,f"{o.name}.location[{i}] driver count")
            f=curves[0];d=f.driver
            require(not f.mute,"muted native driver")
            require(d.type=="SCRIPTED","built-in simple expression driver")
            vs=list(d.variables)
            require(any(v.type=="SINGLE_PROP" and v.targets[0].id==phase and v.targets[0].data_path=='["Phase"]' for v in vs),"driver must target own Phase property")
            if hasattr(d,"is_simple_expression"):require(d.is_simple_expression,"driver not safe simple built-in expression")
            ds.append({"object":o.name,"index":i,"expression":d.expression,"variables":[{"name":v.name,"type":v.type,"target":v.targets[0].id.name if v.targets[0].id else None,"path":v.targets[0].data_path} for v in vs],"is_simple_expression":getattr(d,"is_simple_expression",None)})
    return {"constraints":constraints,"native_drivers":ds}
def check_motion():
    phase,O,A,B,rod,arm=[obj(n) for n in ("Phase","O","A","B","ConnectingRod","CrankArm")]
    slider,pivot,crank_pin,slider_pin=[obj(n) for n in ("SliderBlock","PivotPin","CrankPin","SliderPin")]
    for child,parent in [(slider,B),(pivot,O),(crank_pin,A),(slider_pin,B)]:
        require(child.type=="MESH" and child.parent==parent,"independent moving editable mesh and explicit parent: "+child.name)
    maxima={"theta":0.,"O":0.,"A":0.,"B":0.,"rod_start":0.,"rod_end":0.,"arm_start":0.,"arm_end":0.,"rod_length":0.,"slider_origin":0.,"pivot_pin":0.,"crank_pin":0.,"slider_pin":0.}
    bxs=[];samples={};sign=1 if args.mode=="normal" else -1
    for f in range(1,122):
        theta=sign*2*math.pi*(f-1)/120
        eO=Vector((0,0,.7));eA=Vector((math.cos(theta),math.sin(theta),.7));eB=Vector((math.cos(theta)+math.sqrt(9-math.sin(theta)**2),0,.7))
        g=frame_eval(f)
        p=float(phase.evaluated_get(g)["Phase"]);maxima["theta"]=max(maxima["theta"],abs(p-theta));require(abs(p-theta)<=TOL,f"frame {f} Phase {p} != {theta}")
        o,a,b=[actual_position(o,g) for o in (O,A,B)]
        r0,r3=eval_points(rod,g,[(0,0,0),(3,0,0)])
        c0,c1=eval_points(arm,g,[(0,0,0),(1,0,0)])
        vals={"O":(o,eO),"A":(a,eA),"B":(b,eB),"rod_start":(r0,eA),"rod_end":(r3,eB),"arm_start":(c0,eO),"arm_end":(c1,eA)}
        vals.update({"slider_origin":(actual_position(slider,g),eB),"pivot_pin":(actual_position(pivot,g),eO),"crank_pin":(actual_position(crank_pin,g),eA),"slider_pin":(actual_position(slider_pin,g),eB)})
        for k,(actual,expect) in vals.items():maxima[k]=max(maxima[k],close_vector(actual,expect,f"frame {f} {k}"))
        require(close_vector(r0,a,f"frame {f} rod actual start A")<=TOL and close_vector(r3,b,f"frame {f} rod actual end B")<=TOL,"actual linkage endpoints")
        dr=abs((r3-r0).length-3);maxima["rod_length"]=max(maxima["rod_length"],dr);require(dr<=TOL,"rod length")
        bxs.append(float(b.x))
        if f in (1,31,61,91,121):
            samples[str(f)]={"theta":p,"O":v3(o),"A":v3(a),"B":v3(b),"rod_start":v3(r0),"rod_end":v3(r3),"crank_start":v3(c0),"crank_end":v3(c1)}
    for f,x in [(1,4),(31,math.sqrt(8)),(61,2),(91,math.sqrt(8)),(121,4)]:
        require(abs(samples[str(f)]["B"][0]-x)<=TOL,f"fixed sample B{f}")
    require(abs(min(bxs)-2)<=TOL and abs(max(bxs)-4)<=TOL,"range not both endpoints")
    for k in ("O","A","B","rod_start","rod_end","crank_start","crank_end"):
        close_vector(samples["1"][k],samples["121"][k],"first/last "+k)
    if args.mode=="reverse":
        close_vector(samples["31"]["A"],(0,-1,.7),"explicit reversed A31")
        close_vector(samples["31"]["B"],(math.sqrt(8),0,.7),"explicit reversed B31")
    for o in (A,B):
        for f in o.animation_data.drivers: require(f.is_valid,"driver reported invalid after actual evaluation")
    require(not getattr(bpy.app,"autoexec_fail",False),"Blender autoexecute block/failure: "+getattr(bpy.app,"autoexec_fail_message",""))
    return {"all_121_checked":True,"direction":args.mode,"samples":samples,"min_Bx":min(bxs),"max_Bx":max(bxs),"max_errors":maxima,"absolute_euclidean_tolerance":TOL}
def check_resources():
    require(not list(bpy.data.libraries),"unexpected external linked library")
    all_images=[]
    for im in bpy.data.images:
        src=im.source;packed=bool(getattr(im,"packed_file",None)) or bool(list(getattr(im,"packed_files",[])))
        all_images.append({"name":im.name,"source":src,"packed":packed,"file":im.filepath})
        if src not in {"GENERATED","VIEWER","RENDER_RESULT"}:
            require(packed,"image requires external or missing path: "+im.name)
    fonts=[]
    for f in bpy.data.fonts:
        packed=bool(getattr(f,"packed_file",None))
        own=f.filepath in ("","<builtin>") or "Bfont"==f.name
        fonts.append({"name":f.name,"filepath":f.filepath,"packed":packed})
        require(own or packed,"external font dependency: "+f.name)
    require(not list(bpy.data.movieclips) and not list(bpy.data.sounds) and not list(bpy.data.cache_files),"unpromised external media/cache")
    for tx in bpy.data.texts: require(not tx.use_module,"text marked auto-run: "+tx.name)
    meshes=[o for o in scene.objects if o.type=="MESH" and not o.hide_render]
    require(len(meshes)>4,"not enough real renderable separate meshes")
    require(all(o.library is None and o.data.library is None for o in meshes),"uneditable linked mesh")
    for name in ("ConnectingRod","CrankArm","SliderBlock","PivotPin","CrankPin","SliderPin"):
        o=obj(name);require(o.data and len(o.data.vertices)>0 and len(o.data.polygons)>0,"missing core mesh "+name)
        require(len(o.data.materials)>0 and all(m is not None for m in o.data.materials),"missing core material "+name)
    mats=[{"name":m.name,"nodes":bool(m.use_nodes),"node_count":len(m.node_tree.nodes) if m.use_nodes and m.node_tree else 0} for m in bpy.data.materials]
    require(len(mats)>2,"missing differentiated materials")
    structural_names=["VIS_Floating_Plinth","VIS_Front_Rail_Enamel","VIS_Rear_Rail_Enamel","VIS_Rod_Art_Panel_00"]
    for name in structural_names:
        o=obj(name);require(o.type=="MESH" and o.library is None and o.data.library is None and not o.hide_render,"actual separate visual structural mesh "+name)
        require(len(o.data.vertices)>0 and len(o.data.materials)>0 and any(m.type=="BEVEL" and m.show_render for m in o.modifiers),"native editable mesh/material/bevel "+name)
    require(obj("VIS_Rod_Art_Panel_00").parent==obj("ConnectingRod"),"art part should follow native rod")
    require(obj("VIS_Travel_Moving_Pointer").parent==obj("B"),"moving teaching indicator must follow B")
    native_collections=[n for n in ["GT_Visual_Base","GT_Visual_Bearing","GT_Visual_Rails","GT_Visual_Marks","GT_Visual_Parade"] if bpy.data.collections.get(n) and len(bpy.data.collections[n].objects)>0]
    require(len(native_collections)==5,"missing separate editable structural/art roles")
    return {"anchor_visual_meshes":structural_names,"native_role_collections":native_collections,"images":all_images,"fonts":fonts,"libraries":0,"movieclips":0,"sounds":0,"cachefiles":0,"render_mesh_count":len(meshes),"mesh_names":[o.name for o in meshes],"materials":mats,"autostart_texts":[]}
def check_editable():
    rod,arm=[obj(n) for n in ("ConnectingRod","CrankArm")]
    require(rod.data!=arm.data,"core native mesh data must be separately editable")
    native={}
    for o in (rod,arm):
        mo=[m for m in o.modifiers if m.show_viewport and m.show_render]
        require(mo,"core native modifier missing "+o.name)
        require(any(m.type=="BEVEL" for m in mo),"core bevel native missing "+o.name)
        native[o.name]=[(m.name,m.type) for m in mo]
    bevel=next(m for m in rod.modifiers if m.type=="BEVEL")
    previous=float(bevel.width);require(previous>0,"rod bevel zero")
    g=frame_eval(1)
    def mesh_shape():
        ev=rod.evaluated_get(get_graph()); me=ev.to_mesh()
        try:return {"verts":len(me.vertices),"polys":len(me.polygons),"samples":[v3(x.co) for x in list(me.vertices)[:80]]}
        finally:ev.to_mesh_clear()
    old_shape=mesh_shape()
    try:
        bevel.width=previous*0.73
        require(abs(bevel.width-previous*.73)<1e-6,"native modifier could not be changed")
        rod.update_tag();get_graph()
        new_shape=mesh_shape()
        require(old_shape!=new_shape,"native bevel edit did not change evaluated mesh")
    finally:
        bevel.width=previous;rod.update_tag();get_graph()
    mat=rod.data.materials[0]
    require(mat.use_nodes and mat.node_tree,"core editable material nodes")
    bs=[n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"]
    require(bs,"material principal editable shader")
    node=bs[0]; rough=node.inputs.get("Roughness")
    require(rough is not None,"material roughness editable input")
    old_rough=float(rough.default_value)
    try:
        new_rough=.17 if abs(old_rough-.17)>.02 else .71
        rough.default_value=new_rough
        require(abs(rough.default_value-new_rough)<1e-6,"material parameter could not be edited")
    finally:rough.default_value=old_rough
    return {"distinct_core_mesh_data":rod.data.as_pointer()!=arm.data.as_pointer(),"native_modifiers":native,"bevel_test":{"name":bevel.name,"before":previous,"changed":previous*.73,"evaluated_shape_changed":old_shape!=new_shape,"restored":float(bevel.width)},"material_test":{"name":mat.name,"roughness_before":old_rough,"changed":new_rough,"restored":float(rough.default_value)}}
def make_reverse():
    require(args.mode=="normal","reverse mode cannot make another copy")
    require(args.reverse_copy is not None,"missing reverse output")
    target=args.reverse_copy.resolve()
    require(target!=loaded and target.suffix.lower()==".blend" and not target.exists(),"reverse output must be fresh .blend")
    require(target.parent.exists(),"reverse output parent missing")
    phase=obj("Phase");fc=action_curve(phase)
    key=max(fc.keyframe_points,key=lambda kp:kp.co.x)
    require(abs(key.co.x-121)<TOL,"terminal keyframe unexpected")
    key.co.y=-2*math.pi;key.handle_left.y=-2*math.pi;key.handle_right.y=-2*math.pi;fc.update()
    g=frame_eval(31);a=actual_position(obj("A"),g);b=actual_position(obj("B"),g)
    close_vector(a,(0,-1,.7),"in-memory reversed A31")
    close_vector(b,(math.sqrt(8),0,.7),"in-memory reverse B31")
    bpy.ops.wm.save_as_mainfile(filepath=str(target),copy=True,compress=False)
    require(target.is_file(),"reverse copy didn't save")
    require(sha(loaded)==original_sha,"real input file changed")
    return {"reverse_copy_name":target.name,"reverse_copy_sha256":sha(target),"in_memory_A31":v3(a),"in_memory_B31":v3(b),"requires_separate_process_reopen":True}
checked("C0 actual file opens, exact timeline and disable-autoexec",check_open)
checked("C1 all resources loaded/self-contained",check_resources)
checked("C2 native Phase keys and interpolation",check_phase)
checked("C2 native actual drivers/constraints",check_constraints)
checked("C2 C4 actual 121 measured frames and endpoints",check_motion)
if args.mode=="normal":
    checked("C2 native bevel and material independently editable",check_editable)
    if args.reverse_copy and all(x["pass"] for x in rows):
        checked("C4 controlled reverse temporary copy; no source overwrite",make_reverse)
require(sha(loaded)==original_sha,"loaded original .blend bytes changed")
report={"official":"NOT_VERIFIED","scope":"actual .blend independently opened, mathematical/resource/native structure only; source license/media/visual and packaging separate","mode":args.mode,"blend_sha256":original_sha,"checks":rows,"details":details,"failures":errors,"passed":sum(r["pass"] for r in rows),"total":len(rows)}
args.report.parent.mkdir(parents=True,exist_ok=True)
args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(f"BLENDER_BUYER_{args.mode.upper()} {report['passed']}/{report['total']} "+("PASS" if not errors else "FAIL"),flush=True)
if errors:raise RuntimeError("independent .blend checks failed")

