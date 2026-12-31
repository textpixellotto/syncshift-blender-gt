"""Render actual scene frames as PNGs with no audio/video alteration."""
import bpy,argparse,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--single",type=int);p.add_argument("--scale",type=int,default=100)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
s=bpy.context.scene
assert (s.frame_start,s.frame_end,s.render.fps)==(1,121,30),"must preserve 1..121 native scene"
out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.use_file_extension=True;s.render.resolution_percentage=a.scale;s.render.use_sequencer=False
if a.single is not None:
    assert 1<=a.single<=121
    s.frame_set(a.single)
    s.render.filepath=str(out/("preview-%04d.png"%a.single))
    bpy.ops.render.render(write_still=True)
else:
    assert a.scale==100 and s.render.resolution_x==1280 and s.render.resolution_y==720
    s.render.filepath=str(out/"frame-")
    # Render endpoint 121 too, while preview uses first 120 only.
    bpy.ops.render.render(animation=True)
print("ACTUAL_RENDER_OK",s.render.engine,out.name)
