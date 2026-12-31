"""Compare actual decoded endpoint renders in Blender using the bundled NumPy."""
import bpy, numpy as np, argparse, sys, json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--frames",required=True);p.add_argument("--json",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
folder=Path(a.frames)
def load(name):
    im=bpy.data.images.load(str((folder/name).resolve()),check_existing=False)
    assert tuple(im.size)==(1280,720),tuple(im.size)
    out=np.empty(len(im.pixels),dtype=np.float32);im.pixels.foreach_get(out)
    bpy.data.images.remove(im)
    return out.reshape((-1,4))[:,:3]
f1=load("frame-0001.png");f121=load("frame-0121.png")
delta=np.abs(f1-f121)
info={"metric":"Blender decoded RGBA RGB component float difference (same import mapping)",
      "mean_abs":float(delta.mean()),"max_abs":float(delta.max()),
      "pct_pixels_any_channel_gt_0p02":float((delta.max(axis=1)>.02).mean()*100),
      "exact_pixel_equality":bool(np.array_equal(f1,f121)),
      "result":"PASS" if delta.mean()<.004 and (delta.max(axis=1)>.02).mean()<.02 else "REVIEW"}
Path(a.json).write_text(json.dumps(info,indent=2))
print("ENDPOINT_RENDER_COMPARISON",json.dumps(info))
if info['result']!='PASS':raise RuntimeError("endpoint visible mismatch requires review")
