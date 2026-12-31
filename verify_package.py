"""Strict SHA/member-check of clean delivery package. Standard library, no writes."""
from pathlib import Path
import argparse,json,hashlib,sys
p=argparse.ArgumentParser();p.add_argument("root",nargs="?",type=Path,default=Path("."));args=p.parse_args()
root=args.root.resolve();manifest="MANIFEST_SHA256.json";errors=[]
try:
 m=json.loads((root/manifest).read_text(encoding="utf-8"))
 assert m["schema"]=="syncshift-gt-delivery-v1" and m["task_id"]=="23782"
 rows={}
 for e in m["members"]:
  n=e["file"];parts=n.split("/")
  assert n!=manifest and "\\" not in n and all(s and s not in (".","..") for s in parts) and n not in rows
  rows[n]=e
 actual={}
 for f in root.rglob("*"):
  if f.is_symlink():errors.append("link not allowed: "+f.relative_to(root).as_posix())
  if f.is_file() and f.relative_to(root).as_posix()!=manifest:actual[f.relative_to(root).as_posix()]=f
 for n in sorted(set(rows)-set(actual)):errors.append("missing: "+n)
 for n in sorted(set(actual)-set(rows)):errors.append("unexpected: "+n)
 for n in sorted(set(actual)&set(rows)):
  b=actual[n].read_bytes()
  if len(b)!=rows[n]["bytes"] or hashlib.sha256(b).hexdigest()!=rows[n]["sha256"]:errors.append("size/hash mismatch: "+n)
 ret={"result":"FAIL" if errors else "STRUCTURE_PASS","listed":len(rows),"actual":len(actual),"official_acceptance":"NOT_VERIFIED","errors":errors}
 print(json.dumps(ret,ensure_ascii=False,indent=2));sys.exit(1 if errors else 0)
except Exception as e:
 print(json.dumps({"result":"FAIL","error":str(e),"official_acceptance":"NOT_VERIFIED"}));sys.exit(1)
