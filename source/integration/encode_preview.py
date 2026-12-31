"""Encode actual rendered PNGs 1..120 as a silent 4-second H.264 MP4.
Blender's bundled FFmpeg/VSE. Does not rerender geometry or import audio."""
import bpy,sys,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--out",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
folder=Path(a.frames).resolve();out=Path(a.out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
names=["frame-%04d.png"%i for i in range(1,121)]
assert all((folder/n).is_file() for n in names)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.frame_start=1;s.frame_end=120
s.render.resolution_x=1280;s.render.resolution_y=720;s.render.resolution_percentage=100
s.render.fps=30;s.render.fps_base=1.0
q=s.sequence_editor_create()
seq=getattr(q,"strips",None)
if seq is None:seq=q.sequences
strip=seq.new_image(name="Actual_Rendered_PNG_Sequence",filepath=str(folder/names[0]),channel=1,frame_start=1)
for n in names[1:]:strip.elements.append(n)
assert len(strip.elements)==120,(len(strip.elements),)
assert int(strip.frame_final_duration)==120,strip.frame_final_duration
s.render.use_sequencer=True
s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.audio_codec='NONE'
s.render.film_transparent=False
# PNG frames are already display-rendered. No extra creative change/relighting.
s.view_settings.view_transform='Standard'
s.view_settings.exposure=0.0;s.view_settings.gamma=1.0
s.render.use_file_extension=True
# Blender may append frame range to animation filenames, locate that exact output.
s.render.filepath=str(out.with_suffix(""))
bpy.ops.render.render(animation=True)
print("ENCODE_ACTUAL_FRAMES_OK",len(strip.elements),s.frame_start,s.frame_end,s.render.fps,s.render.ffmpeg.codec,s.render.ffmpeg.audio_codec)
