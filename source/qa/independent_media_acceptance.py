"""Independent decode of final encoded customer MP4 (not Blender/source previews).
Explicit inputs: mp4, new output directory, existing ffmpeg.exe, 3–4 actual image paths.
Visual verdict after inspecting the emitted contact sheet; no source modification.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageStat
import argparse,subprocess,json,hashlib,statistics
p=argparse.ArgumentParser()
p.add_argument("--mp4",required=True,type=Path)
p.add_argument("--out",required=True,type=Path)
p.add_argument("--ffmpeg",required=True,type=Path)
p.add_argument("--images",required=True,nargs="+",type=Path)
a=p.parse_args()
assert len(a.images) in (3,4), "exactly 3–4 true final-frame images promised"
assert all(x.is_file() for x in [a.mp4,a.ffmpeg,*a.images])
a.out.mkdir(exist_ok=False,parents=True)
fp=a.ffmpeg.with_name("ffprobe.exe");assert fp.is_file()
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
meta=json.loads(subprocess.check_output([str(fp),"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(a.mp4)]))
vs=[s for s in meta["streams"] if s["codec_type"]=="video"];aud=[s for s in meta["streams"] if s["codec_type"]=="audio"]
assert len(vs)==1 and not aud, "exactly one video stream and no audio stream"
v=vs[0];assert (v["width"],v["height"])==(1280,720), "720p landscape expected"
assert v["avg_frame_rate"]=="30/1" and int(v["nb_read_frames"])==120
assert abs(float(meta["format"]["duration"])-4.0)<.01
proc=subprocess.Popen([str(a.ffmpeg),"-hide_banner","-loglevel","error","-i",str(a.mp4),"-vf","scale=640:360:flags=lanczos","-pix_fmt","rgb24","-f","rawvideo","-"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
N=640*360*3
ticks=[0,15,30,45,60,75,90,105,119]
frames={};ds=[];prev=None;first=None
def diff(x,y):return sum(ImageStat.Stat(ImageChops.difference(x,y)).mean)/3
for i in range(120):
    b=proc.stdout.read(N);assert len(b)==N,f"decoded frame {i} truncated"
    im=Image.frombytes("RGB",(640,360),b)
    if first is None:first=im
    if prev is not None:ds.append(round(diff(prev,im),6))
    prev=im
    if i in ticks:frames[i]=im;im.save(a.out/f"decoded-{i:03}.png")
assert not proc.stdout.read(1)
err=proc.stderr.read().decode("utf8","replace")
assert proc.wait()==0 and not err.strip(),err
assert max(ds)>.1 and sum(d>.01 for d in ds)>60,"video too static; actual visual inspection still required"
sheet=Image.new("RGB",(640*3,382*3),"#101d25")
draw=ImageDraw.Draw(sheet)
for i,f in enumerate(ticks):
    x=i%3*640;y=i//3*382
    sheet.paste(frames[f],(x,y));draw.text((x+9,y+362),f"decoded video {f/30:.3f}s | videoF{f} = BlenderF{f+1}",fill="white")
sheet.save(a.out/"decoded-video-sequence.png")
shots=[]
ss=Image.new("RGB",(640*2,382*2),"#101d25");dr=ImageDraw.Draw(ss)
for i,x in enumerate(a.images):
    im=Image.open(x);dims=im.size;im.verify();im=Image.open(x).convert("RGB")
    assert dims[0]>=960 and dims[1]>=540 and dims[0]>dims[1],"image is too small or wrong portrait"
    im.thumbnail((640,360),Image.Resampling.LANCZOS)
    xx=i%2*640;yy=i//2*382;ss.paste(im,(xx+(640-im.width)//2,yy+(360-im.height)//2))
    dr.text((xx+6,yy+362),x.name,fill="white")
    matches=[]
    # compare dimensions-independent same viewpoint where possible; visual creator may supply genuine detail camera shots.
    cmp=im.resize((640,360),Image.Resampling.LANCZOS)
    for f,fr in frames.items():matches.append((round(diff(cmp,fr),4),f))
    best=min(matches)
    shots.append({"file":x.name,"sha256":sha(x),"dimensions":list(dims),"nearest_sample_rgb_mae":[best[1],best[0]],"note":"sample matching informative only; image may genuine distinct camera detail"})
ss.save(a.out/"actual-key-image-sheet.png")
q={"official":"NOT_VERIFIED","mp4":{"file":a.mp4.name,"sha256":sha(a.mp4),"bytes":a.mp4.stat().st_size,"codec":v["codec_name"],"resolution":[v["width"],v["height"]],"fps":v["avg_frame_rate"],"duration":meta["format"]["duration"],"decoded_frames":120,"audio_streams":len(aud),"decode_errors":0},"video_frame_sample_indices_zero_based":ticks,"motion":{"pairs_gt_0_01":sum(d>.01 for d in ds),"median_adjacent_rgb_mae":statistics.median(ds),"maximum_adjacent_rgb_mae":max(ds),"first_last_display_frame_rgb_mae":round(diff(first,prev),6),"note":"frame121 excluded from encoded loop; first vs display frame120 not required identical"},"images":shots,"scope":"technical decode and actual extracted contact sheets; visual final verdict separate"}
(a.out/"technical-media-independent.json").write_text(json.dumps(q,indent=2,ensure_ascii=False),encoding="utf8")
print(json.dumps(q,ensure_ascii=False))
print("INDEPENDENT MEDIA TECHNICAL PASS")
