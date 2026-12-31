"""Integrate independent authored rig and visual modules into an editable .blend.
Run from Blender background, --disable-autoexec --python-exit-code 1.
No network, no external asset, no deleting native drivers/constraints/modifiers."""
import bpy,sys,importlib.util,argparse,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def import_file(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",default=str(ROOT/"output"/"SyncShift_GT.blend"))
    a=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    out=Path(a.out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.name="GT_SyncShift_23782"
    rig=import_file("authored_rig_23782",ROOT/"rig"/"rig.py")
    visual=import_file("authored_visual_23782",ROOT/"visual"/"visual.py")
    studio=import_file("studio_23782",ROOT/"integration"/"render_config.py")
    refs=rig.build_rig()
    assert isinstance(refs,dict)
    for k in ("phase","O","A","B","rod","crank","slider"):
        assert k in refs, ("missing core rig reference",k)
    visual.build_visual(refs)
    studio.configure(scene,refs)
    scene.frame_set(1)
    assert (scene.frame_start,scene.frame_end,scene.render.fps)==(1,121,30)
    # No auto-running embedded scripts; simple native driver expressions remain.
    for t in bpy.data.texts:
        if hasattr(t,"use_module"):t.use_module=False
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    print("BUILD_OK",json.dumps({"blend":out.name,"objects":len(scene.objects),
         "meshes":len(bpy.data.meshes),"materials":len(bpy.data.materials),
         "resolution":[scene.render.resolution_x,scene.render.resolution_y],
         "engine":scene.render.engine,"frame_start":scene.frame_start,"frame_end":scene.frame_end,
         "fps":scene.render.fps,"camera":scene.camera.name},ensure_ascii=False))
if __name__=="__main__":main()
