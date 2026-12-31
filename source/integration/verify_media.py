"""Offline verification of rendered PNG sequence and H.264 MP4 container.
Stdlib only; no ffmpeg download or network. Does not decode MP4 frame pixels."""
import argparse,hashlib,json,struct
from pathlib import Path
def b32(b,o=0):return struct.unpack_from(">I",b,o)[0]
def b64(b,o=0):return struct.unpack_from(">Q",b,o)[0]
def atoms(data,lo=0,hi=None):
    hi=len(data) if hi is None else hi
    p=lo
    while p+8<=hi:
        n=b32(data,p);kind=data[p+4:p+8].decode("ascii","replace");h=8
        if n==1:
            n=b64(data,p+8);h=16
        elif n==0:n=hi-p
        assert n>=h and p+n<=hi,(kind,p,n,hi)
        yield kind,p+h,p+n
        p+=n
    assert p==hi,(p,hi)
def child(data,region,name):
    t=[(l,r) for k,l,r in atoms(data,*region) if k==name]
    assert len(t)==1,(name,t);return t[0]
def payload(data,region,name):
    l,r=child(data,region,name);return data[l:r]
def verify_movie(p):
    b=p.read_bytes();top=(0,len(b));moov=child(b,top,"moov");tracks=[]
    for k,l,r in atoms(b,*moov):
        if k!="trak":continue
        tr=(l,r);tkhd=payload(b,tr,"tkhd");mdia=child(b,tr,"mdia");hdlr=payload(b,mdia,"hdlr");kind=hdlr[8:12].decode("ascii")
        mdhd=payload(b,mdia,"mdhd")
        scale=b32(mdhd,20 if mdhd[0]==1 else 12)
        dur=b64(mdhd,24) if mdhd[0]==1 else b32(mdhd,16)
        stbl=child(b,child(b,mdia,"minf"),"stbl")
        stts=payload(b,stbl,"stts");entries=b32(stts,4)
        counts=[(b32(stts,8+i*8),b32(stts,12+i*8)) for i in range(entries)]
        samples=sum(x for x,d in counts);ticks=sum(x*d for x,d in counts)
        stsd=payload(b,stbl,"stsd");codec=stsd[12:16].decode("ascii","replace")
        tracks.append({"handler":kind,"codec":codec,"width":b32(tkhd,len(tkhd)-8)/65536,
              "height":b32(tkhd,len(tkhd)-4)/65536,"timescale":scale,"duration_ticks":dur,
              "duration_seconds":dur/scale,"sample_count":samples,"sample_timing_ticks":ticks,
              "sample_fps":samples*scale/ticks})
    assert len(tracks)==1 and tracks[0]["handler"]=="vide",tracks
    t=tracks[0]
    assert t["codec"] in ("avc1","avc3") and (t["width"],t["height"])==(1280,720),t
    assert t["sample_count"]==120 and abs(t["sample_fps"]-30)<1e-8 and abs(t["duration_seconds"]-4)<1e-6,t
    return {"file":p.name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"tracks":tracks,"audio_tracks":0}
def verify_pngs(path):
    names=["frame-%04d.png"%i for i in range(1,122)]
    files=list(path.glob("frame-*.png"))
    assert sorted(x.name for x in files)==names
    rows=[]
    for name in names:
        b=(path/name).read_bytes()
        assert b[:8]==b"\x89PNG\r\n\x1a\n" and b[12:16]==b"IHDR"
        assert struct.unpack_from(">II",b,16)==(1280,720),name
        rows.append({"file":name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()})
    return rows
def main():
    p=argparse.ArgumentParser();p.add_argument("--frames",required=True,type=Path);p.add_argument("--mp4",required=True,type=Path);p.add_argument("--json",required=True,type=Path);a=p.parse_args()
    frames=verify_pngs(a.frames);movie=verify_movie(a.mp4)
    result={"result":"PASS","rendered_png_count":len(frames),"preview_used_frames":"1..120","end_frame_preserved":121,
        "first_last_png_byte_equal":frames[0]["sha256"]==frames[-1]["sha256"],"frames":frames,"video":movie,
        "limits":"PNG headers/checksums and actual MP4 metadata/timing; scene geometry and visual QA separately."}
    a.json.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("MEDIA_PASS 121 rendered PNGs; 120 H264 frames; 1280x720; 30fps; 4.0s; no audio track")
    print(json.dumps(movie,ensure_ascii=False))
if __name__=="__main__":main()
