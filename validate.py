"""Independent offline scene audit for the conceptual crank-slider teaching GT.
Run: blender --disable-autoexec -b scene.blend --python-exit-code 1 -P validate.py
Optional: -- --json result.json
No .blend save, no network, no imported generator, no embedded script execution.
Numerical oracle is the independently specified contract, not sampled from a scene.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

TOL = 3e-5
SCENE_OBJECTS = ("Phase","O","A","B","ConnectingRod","CrankArm","SliderBlock","PivotPin","CrankPin","SliderPin")
MESH_OBJECTS = SCENE_OBJECTS[4:]
SPEC_DRIVERS = {"A": (0,1), "B": (0,)}
KEYS = (1,31,61,91,121)
EXPECTED_BX = (4.0,math.sqrt(8),2.0,math.sqrt(8),4.0)
PARENTS = {"SliderBlock":"B","PivotPin":"O","CrankPin":"A","SliderPin":"B"}

class ValidationError(Exception):
    pass

def need(condition, msg):
    if not condition:
        raise ValidationError(msg)

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as inp:
        for block in iter(lambda: inp.read(1048576), b""):
            h.update(block)
    return h.hexdigest()

def finite_vec(v):
    return all(math.isfinite(float(x)) for x in v)

def error(actual, expected):
    need(finite_vec(actual), "non-finite evaluated transform")
    return max(abs(float(a)-float(e)) for a,e in zip(actual,expected))

def near(actual, expected, label, tol=TOL):
    e = error(actual,expected)
    need(e <= tol, f"{label}: {list(actual)} != {list(expected)} (error {e:.8g})")
    return e

def xyz(obj):
    return obj.matrix_world.translation

def coordinates(frame, sign):
    # Frozen independent mathematical requirement: r=1, straight rod length=3.
    t = sign*2*math.pi*(frame-1)/120
    a = (math.cos(t), math.sin(t), .7)
    b = (a[0]+math.sqrt(9-a[1]*a[1]),0,.7)
    return t,(0,0,.7),a,b

def objmap():
    o = {}
    for name in SCENE_OBJECTS:
        obj = bpy.context.scene.objects.get(name)
        need(obj is not None, f"missing in scene: {name}")
        o[name] = obj
    return o

def session_check():
    need(bpy.app.background, "expected Blender background mode")
    need("--disable-autoexec" in sys.argv, "explicit --disable-autoexec is required")
    need(not bpy.context.preferences.filepaths.use_scripts_auto_execute, "automatic Python script execution is enabled")
    need(not bpy.app.autoexec_fail, "Blender reported blocked automatic script execution")
    need(tuple(bpy.app.version)==(4,5,3), f"expected Blender 4.5.3 LTS, got {bpy.app.version_string}")
    need(bpy.data.filepath and Path(bpy.data.filepath).is_file(), "no real .blend file loaded")
    need(not any(t.use_module for t in bpy.data.texts), "embedded autoload Python text exists")
    return {"blender":bpy.app.version_string,"background":True,"autoexec_disabled":True}

def scene_check():
    s=bpy.context.scene
    need((s.frame_start,s.frame_end)==(1,121), f"wrong scene range {s.frame_start}..{s.frame_end}")
    need(s.render.fps==30 and abs(s.render.fps_base-1.0)<1e-6, "scene is not native 30 fps")
    need(s.camera and s.camera.type=="CAMERA", "scene has no active camera")
    lights=[o.name for o in s.objects if o.type=="LIGHT" and not o.hide_render and o.data.energy>0]
    need(lights, "scene has no active render light")
    return {"frame_start":s.frame_start,"frame_end":s.frame_end,"fps":s.render.fps,
            "render_resolution":[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],
            "camera":s.camera.name,"lights":lights}

def hierarchy_check():
    o=objmap()
    for n in SCENE_OBJECTS[:4]:
        need(o[n].type=="EMPTY",f"{n}: expected own editable Empty")
        need(o[n].parent is None, f"{n}: unexpected parent")
    for n in MESH_OBJECTS:
        need(o[n].type=="MESH", f"{n}: expected own editable mesh object")
    for n,p in PARENTS.items():
        need(o[n].parent==o[p],f"{n}: missing parent {p}")
    for n in ("ConnectingRod","CrankArm"):
        need(o[n].parent is None, f"{n}: unexpected parent")
    return {"scene_roles":list(o),"parents":PARENTS}

def phase_curve():
    phase=objmap()["Phase"]
    need("Phase" in phase, "missing native Phase property")
    need(isinstance(phase["Phase"],float),"Phase must be a floating-point custom property")
    ad=phase.animation_data
    need(ad and ad.action,"Phase has no native action")
    action=ad.action
    fs=[]
    # Blender 4.5 layered actions; support legacy accessor as fallback only.
    if getattr(ad,"action_slot",None):
        for layer in action.layers:
            for strip in layer.strips:
                if getattr(strip,"type",None)=="KEYFRAME":
                    bag=strip.channelbag(ad.action_slot,ensure=False)
                    if bag:
                        fs.extend(list(bag.fcurves))
    if not fs:
        fs=list(getattr(action,"fcurves",[]))
    fs=list({f.as_pointer():f for f in fs}.values())
    need(len(fs)==1, f"Phase expected one animated property; found {len(fs)} curves")
    f=fs[0]
    need(f.data_path=='["Phase"]' and f.array_index==0, f"wrong animated property {f.data_path!r}")
    need(not f.mute,"Phase curve muted")
    need(len(f.keyframe_points)==2,"Phase expected exactly 2 editable keyframes")
    need(not f.modifiers,"Phase has unexpected FCurve modifiers")
    need(not any(not tr.mute for tr in ad.nla_tracks), "Phase has unexpected active NLA layers")
    return phase,action,f

def animation_check():
    phase,action,f=phase_curve()
    p0,p1=f.keyframe_points
    near(p0.co,(1,0),"Phase key 1")
    near(p1.co,(121,2*math.pi),"Phase key 121")
    need(p0.interpolation=="LINEAR" and p1.interpolation=="LINEAR","Phase keys not LINEAR")
    return {"action":action.name,"data_path":f.data_path,
            "keys":[{"frame":float(k.co.x),"value":float(k.co.y),"interpolation":k.interpolation}
                    for k in f.keyframe_points]}

def driver_check():
    o=objmap()
    report=[]
    bpy.context.scene.frame_set(31)
    bpy.context.view_layer.update()
    for n,idxs in SPEC_DRIVERS.items():
        ad=o[n].animation_data
        need(ad,"missing animation data "+n)
        fs=list(ad.drivers)
        need(set((f.data_path,f.array_index) for f in fs)=={("location",i) for i in idxs},
             f"{n}: expected exactly native location drivers indices {idxs}")
        need(len(fs)==len(idxs), f"{n}: duplicated or extra driver channels")
        for f in fs:
            d=f.driver
            need(not f.mute and f.is_valid and d.is_valid,"muted/invalid driver "+n)
            need(d.type=="SCRIPTED" and d.is_simple_expression,
                 f"{n}[{f.array_index}]: driver not built-in simple expression")
            need(len(d.variables)==1,"driver needs one declared Phase source")
            v=d.variables[0]
            need(v.name=="p" and v.type=="SINGLE_PROP","driver is not single declared p property")
            t=v.targets[0]
            need(t.id==o["Phase"] and t.data_path=='["Phase"]', "driver has wrong Phase dependency")
            report.append({"object":n,"path":f.data_path,"index":f.array_index,
                           "expression":d.expression,"simple_expression":True,"source":'Phase["Phase"]'})
    return report

def constraints_check():
    o=objmap()
    report={}
    for n,loc,target in (("ConnectingRod","A","B"),("CrankArm","O","A")):
        cs=list(o[n].constraints)
        need(len(cs)==2, f"{n}: expected two native constraints")
        copy,track=cs
        need(copy.type=="COPY_LOCATION" and copy.target==o[loc],
             f"{n}: first constraint must COPY_LOCATION from {loc}")
        need(copy.owner_space=="WORLD" and copy.target_space=="WORLD","Copy Location space not WORLD")
        need(copy.use_x and copy.use_y and copy.use_z and not copy.use_offset,"Copy Location not full XYZ absolute")
        need(not(copy.invert_x or copy.invert_y or copy.invert_z),"Copy Location inverted coordinates")
        need(track.type=="DAMPED_TRACK" and track.target==o[target] and track.track_axis=="TRACK_X",
             f"{n}: second constraint must DAMPED_TRACK +X toward {target}")
        for c in cs:
            need(not c.mute and c.influence>=.999999 and c.is_valid, f"{n}: disabled or invalid {c.name}")
        report[n]=[{"type":c.type,"target":c.target.name,"influence":float(c.influence)} for c in cs]
    return report

def mesh_check():
    o=objmap()
    mesh_ids=set()
    report=[]
    material_names=set()
    bpy.context.scene.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get()
    for n in MESH_OBJECTS:
        ob=o[n]; me=ob.data
        need(me.library is None and ob.library is None and me.is_editable and ob.is_editable,
             f"{n}: linked or noneditable datablock")
        need(me.as_pointer() not in mesh_ids, f"{n}: shared core mesh {me.name}; expected separate editable part")
        mesh_ids.add(me.as_pointer())
        need(len(me.vertices)>=8 and len(me.polygons)>=6,f"{n}: missing meaningful native polygon geometry")
        need(not ob.hide_render and not ob.hide_viewport, f"{n}: core object hidden")
        mats=[s.material for s in ob.material_slots]
        need(mats and all(mats),f"{n}: missing material")
        need(all(m.library is None and m.is_editable for m in mats),f"{n}: external material datablock")
        for m in mats:
            material_names.add(m.name)
        need(all(p.material_index < len(mats) for p in me.polygons),f"{n}: invalid polygon material assignment")
        mods=[m for m in ob.modifiers if m.show_viewport and m.show_render]
        need(mods,f"{n}: no live native modifier")
        need(all(m.type not in {"NODES","FLUID","CLOTH","SOFT_BODY","MESH_CACHE","MESH_SEQUENCE_CACHE"} for m in mods),
             f"{n}: unexpected simulation or external geometry modifier")
        ev=ob.evaluated_get(dg)
        need(ev.type=="MESH" and len(ev.data.polygons)>0,f"{n}: no evaluated geometry")
        # Bbox is a sanity check only. Rig pin-centre positions are tested by matrices.
        bounds=[(min(float(v.co[i]) for v in me.vertices),max(float(v.co[i]) for v in me.vertices)) for i in range(3)]
        if n in ("ConnectingRod","CrankArm"):
            L=3 if n=="ConnectingRod" else 1
            need(bounds[0][0]<=TOL and bounds[0][1]>=L-TOL and all(lo<=TOL and hi>=-TOL for lo,hi in bounds[1:]),
                 f"{n}: base mesh does not span prescribed local +X pin centers")
        report.append({"object":n,"mesh":me.name,"base_vertices":len(me.vertices),
                       "base_polygons":len(me.polygons),"evaluated_polygons":len(ev.data.polygons),
                       "materials":[m.name for m in mats],"live_modifiers":[m.type for m in mods],
                       "local_bounds":bounds})
    need(len(material_names)>=3, "core lacks visually distinct native materials")
    # Count actual editable visual mesh/curve/font objects, independently of specific art names.
    visuals=[v for v in bpy.context.scene.objects if v.name not in SCENE_OBJECTS and v.type in {"MESH","CURVE","FONT"}
             and v.library is None and v.data.library is None and not v.hide_render and not v.hide_viewport]
    need(len(visuals)>=5, "insufficient independent visible context objects")
    return {"core_parts":report,"core_materials":sorted(material_names),
            "additional_visible_editable_objects":len(visuals)}

def resource_check():
    need(not bpy.data.libraries,"external .blend linked library found")
    need(not bpy.data.cache_files,"external cache data found")
    need(not bpy.data.movieclips,"external movie clips found")
    need(not bpy.data.volumes,"external volume data found")
    # Procedural/built-in nodes require no external asset. An image node with
    # no image assigned is rejected: the delivered editable material is incomplete.
    trees=[m.node_tree for m in bpy.data.materials if m.use_nodes and m.node_tree]
    trees.extend(w.node_tree for w in bpy.data.worlds if w.use_nodes and w.node_tree)
    trees.extend(t for t in bpy.data.node_groups if t.bl_idname in {"ShaderNodeTree","CompositorNodeTree"})
    for tree in trees:
        for node in tree.nodes:
            if node.type in {"TEX_IMAGE","TEX_ENVIRONMENT","IMAGE"} and hasattr(node,"image"):
                need(node.image is not None,f"unassigned image in node tree {tree.name}: {node.name}")
    images=[]
    for im in bpy.data.images:
        if im.source in {"FILE","TILED","MOVIE","SEQUENCE"}:
            packed=list(im.packed_files)
            need(bool(packed) and all(p.packed_file and p.packed_file.size>0 for p in packed),
                 f"unpacked external image input {im.name}")
            if im.source=="TILED":
                need(len(packed)>=len(im.tiles), f"incomplete packed tiled image: {im.name}")
            images.append({"name":im.name,"source":im.source,"packed_files":len(packed)})
    for sf in bpy.data.sounds:
        need(sf.packed_file and sf.packed_file.size>0,f"unpacked sound {sf.name}")
    for f in bpy.data.fonts:
        if f.filepath and f.filepath!="<builtin>":
            need(f.packed_file and f.packed_file.size>0,f"unpacked font {f.name}")
    for t in bpy.data.texts:
        need(not t.filepath or t.is_in_memory, f"external text data: {t.name}")
    # Blender's own default asset-brush paths may appear in blend_paths() even
    # in a factory-empty file. Only the exact system-shipped asset from the
    # executing Blender installation is exempt (not arbitrary project assets).
    builtin=(Path(bpy.app.binary_path).parent/"4.5"/"datafiles"/"assets"/"brushes"/"essentials_brushes-gp_draw.blend").resolve()
    render_path=Path(bpy.path.abspath(bpy.context.scene.render.filepath)).resolve()
    exempt=[]; external=[]
    for src in bpy.utils.blend_paths(absolute=True,packed=False,local=True):
        if not src:
            continue
        p=Path(src).resolve()
        if p==builtin and builtin.exists():
            exempt.append("Blender 4.5 bundled essential Grease Pencil brush asset")
        elif p==render_path:
            exempt.append("scene render output destination, not an input asset")
        elif src=="<builtin>":
            exempt.append("built-in font")
        else:
            external.append(p.name)
    need(not external,f"unpacked external Blender input path(s): {external}")
    return {"external_input_paths":0,"linked_libraries":0,"packed_images":images,
            "packed_fonts":sum(bool(f.packed_file) for f in bpy.data.fonts),"packed_sounds":sum(bool(s.packed_file) for s in bpy.data.sounds),
            "documented_non_input_or_system_exemptions":sorted(set(exempt))}

def frames_check(sign=1):
    o=objmap(); scene=bpy.context.scene
    max_err=0.; max_rod_error=0.; max_crank_error=0.; samples=[]; range_x=[]; series=[]
    for fr in range(1,122):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        q={n:ob.evaluated_get(dg) for n,ob in o.items()}
        theta,want_o,want_a,want_b=coordinates(fr,sign)
        max_err=max(max_err,near((q["Phase"]["Phase"],),(theta,),f"frame {fr} Phase"))
        for n,v in (("O",want_o),("A",want_a),("B",want_b)):
            max_err=max(max_err,near(xyz(q[n]),v,f"frame {fr} {n}"))
        a=xyz(q["A"]); b=xyz(q["B"]); origin=xyz(q["O"])
        rod=q["ConnectingRod"].matrix_world
        crank=q["CrankArm"].matrix_world
        max_rod_error=max(max_rod_error,near(rod@Vector((0,0,0)),a,f"frame {fr} rod local0 -> A"),
                          near(rod@Vector((3,0,0)),b,f"frame {fr} rod local+X 3 -> B"),
                          near(((b-a).length,),(3,),f"frame {fr} |B-A|"))
        max_crank_error=max(max_crank_error,near(crank@Vector((0,0,0)),origin,f"frame {fr} crank local0 -> O"),
                            near(crank@Vector((1,0,0)),a,f"frame {fr} crank local+X 1 -> A"))
        for n,p in PARENTS.items():
            max_err=max(max_err,near(xyz(q[n]),xyz(q[p]),f"frame {fr} {n} parent origin XYZ"))
        need(2-TOL<=b.x<=4+TOL,f"frame {fr} Bx outside analytic [2,4]")
        range_x.append(float(b.x))
        record={"frame":fr,"Phase":float(q["Phase"]["Phase"]),"O":list(origin),"A":list(a),"B":list(b),
                "rod_origin":list(rod@Vector((0,0,0))),"rod_tip":list(rod@Vector((3,0,0))),
                "crank_origin":list(crank@Vector((0,0,0))),"crank_tip":list(crank@Vector((1,0,0)))}
        series.append(record)
        if fr in KEYS:
            near((b.x,),(EXPECTED_BX[KEYS.index(fr)],),f"frame {fr} key Bx")
            samples.append(record)
    for n in ("O","A","B","rod_origin","rod_tip","crank_origin","crank_tip"):
        near(series[0][n],series[-1][n],"first/last geometry "+n)
    near((min(range_x),max(range_x)),(2,4),"sampled stroke extrema")
    if sign==-1:
        near(samples[1]["A"],(0,-1,.7),"negative phase at frame31")
    return {"frames_checked":121,"key_samples":samples,"stroke_range":[min(range_x),max(range_x)],
            "max_coordinate_error":max_err,"max_rod_error":max_rod_error,"max_crank_error":max_crank_error,
            "first_last_match":True,"all_frames":series}

def reverse_check():
    scene=bpy.context.scene
    phase,action,f=phase_curve()
    saved=float(f.keyframe_points[1].co.y)
    saved_frame=scene.frame_current
    try:
        f.keyframe_points[1].co.y=-2*math.pi
        f.update(); action.update_tag(); phase.update_tag()
        scene.frame_set(1)
        result=frames_check(-1)
    finally:
        f.keyframe_points[1].co.y=saved
        f.update(); action.update_tag(); phase.update_tag()
        scene.frame_set(saved_frame)
    near(f.keyframe_points[1].co,(121,2*math.pi),"restored final Phase key")
    return {"note":"negative end key only in memory; restored, no save",**result}

def mutate_for_negative(name):
    if name=="none":
        return
    o=objmap()
    if name=="rod-length":
        o["ConnectingRod"].scale.x*=0.8
    elif name=="phase-step":
        _,ac,fc=phase_curve(); fc.keyframe_points[0].interpolation="CONSTANT"; fc.update(); ac.update_tag()
    elif name=="absent-constraint":
        o["ConnectingRod"].constraints.remove(o["ConnectingRod"].constraints[1])
    elif name=="muted-driver":
        o["A"].animation_data.drivers[0].mute=True
    elif name=="unpacked-image":
        im=bpy.data.images.new("NEGATIVE_missing_input",2,2)
        im.source="FILE"; im.filepath="//__negative_missing_required_texture__.png"
    elif name=="hidden-core":
        o["ConnectingRod"].hide_render=True
    else:
        raise ValueError(name)
    bpy.context.scene.frame_set(1)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--json", type=Path)
    parser.add_argument("--negative-control",choices=("none","rod-length","phase-step","absent-constraint","muted-driver","unpacked-image","hidden-core"),default="none",
                        help="testing only: change memory, never save")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    path=Path(bpy.data.filepath)
    need(path.is_file(),"load a .blend before running validator")
    before=sha(path)
    report={"validator":"independent contract audit; not official/customer acceptance","blend":path.name,
            "sha256_before":before,"negative_control":args.negative_control,"groups":[]}
    def group(label, fn):
        try:
            result=fn()
            report["groups"].append({"name":label,"status":"PASS","actual":result})
            print("PASS",label, flush=True)
        except Exception as exc:
            report["groups"].append({"name":label,"status":"FAIL","reason":str(exc)})
            print("FAIL",label,":",exc, flush=True)
    old_frame=bpy.context.scene.frame_current
    group("safe-background-reopen",session_check)
    group("scene-native-timeline-camera-light",scene_check)
    group("independent-editable-role-hierarchy",hierarchy_check)
    if args.negative_control!="none":
        mutate_for_negative(args.negative_control)
    group("editable-native-animation",animation_check)
    group("native-driver-dependencies",driver_check)
    group("native-copy-track-constraints",constraints_check)
    group("editable-mesh-live-modifiers-materials",mesh_check)
    group("packed-resources-no-external-inputs",resource_check)
    group("all-121-forward-evaluated-frames",frames_check)
    group("all-121-reverse-evaluated-frames-memory-only",reverse_check)
    bpy.context.scene.frame_set(old_frame)
    after=sha(path)
    report["sha256_after"]=after
    group("source-file-unchanged",lambda: (need(before==after,"source .blend SHA changed") or {"sha256":after}))
    report["summary"]={"passed":sum(g["status"]=="PASS" for g in report["groups"]),"total":len(report["groups"])}
    if args.json:
        args.json.parent.mkdir(parents=True,exist_ok=True)
        args.json.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"SUMMARY {report['summary']['passed']}/{report['summary']['total']} groups",flush=True)
    need(report["summary"]["passed"]==report["summary"]["total"],"independent validation failed")
if __name__=="__main__":
    main()
