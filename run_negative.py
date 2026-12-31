"""Run six real --disable-autoexec Blender reopens with in-memory mutations only.
Run with normal Python: python run_negative.py BLENDER EXAMPLE.blend OUTPUT_DIR
Does not change the source file. No network.
"""
import argparse, json, hashlib, subprocess
from pathlib import Path

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
parser=argparse.ArgumentParser()
parser.add_argument("blender",type=Path)
parser.add_argument("blend",type=Path)
parser.add_argument("out",type=Path)
a=parser.parse_args()
a.out.mkdir(parents=True,exist_ok=False)
script=Path(__file__).with_name("validate.py")
controls={
   "rod-length":"all-121-forward-evaluated-frames",
   "phase-step":"editable-native-animation",
   "absent-constraint":"native-copy-track-constraints",
   "muted-driver":"native-driver-dependencies",
   "unpacked-image":"packed-resources-no-external-inputs",
   "hidden-core":"editable-mesh-live-modifiers-materials",
}
before=sha(a.blend)
reports={}
for key,expected in controls.items():
    output=a.out/(key+".json")
    cmd=[str(a.blender),"--disable-autoexec","-b",str(a.blend),"--python-exit-code","1","-P",str(script),"--","--json",str(output),"--negative-control",key]
    p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=p.stdout.decode("utf-8",errors="replace")
    # Preserve execution evidence, without disclosing the owner's machine paths.
    for s,placeholder in [(str(a.blender),"<blender>"),(str(a.blend),a.blend.name),(str(script),"validate.py"),(str(output),output.name)]:
        log=log.replace(s,placeholder)
    (a.out/(key+".log")).write_text(log,encoding="utf-8")
    data=json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
    targets=[g for g in data.get("groups",[]) if g["name"]==expected]
    actual=targets[0] if len(targets)==1 else {}
    caught=p.returncode!=0 and actual.get("status")=="FAIL"
    print(f"{key}: expected {expected} FAIL, exit={p.returncode}, caught={caught}")
    reports[key]={"expected_group":expected,"actual":actual.get("status"),"reason":actual.get("reason"),
                  "exit":p.returncode,"caught":caught,"json":output.name,"log":key+".log"}
summary={"blend":a.blend.name,"blend_sha256_before":before,"blend_sha256_after":sha(a.blend),
         "validator_sha256":sha(script),"negative_results":reports,"caught":sum(r["caught"] for r in reports.values()),"total":len(reports)}
summary["file_unchanged"]=summary["blend_sha256_before"]==summary["blend_sha256_after"]
(a.out/"NEGATIVE_SUMMARY.json").write_text(json.dumps(summary,indent=2)+"\n","utf-8")
print("SUMMARY",summary["caught"],"/",summary["total"],"source file unchanged",summary["file_unchanged"])
raise SystemExit(0 if summary["caught"]==summary["total"] and summary["file_unchanged"] else 1)
