# SyncShift R2 — supplemental readable delivery evidence (private candidate)

This is a **private candidate**, not a new submission or platform acceptance. It is an additive visibility supplement to #23782 (original award $70), for the **already-submitted** R2 release. The native scene, video, original archive, and original public commit remain unchanged.

- Original immutable public release: [commit 88340897cabe1795133be0168016bd35bdf9fe60](https://github.com/textpixellotto/syncshift-blender-gt/tree/88340897cabe1795133be0168016bd35bdf9fe60).
- Full original R2 ZIP SHA-256: `532c5643b47f6b8555be4bfecb70984af69f6caa64529e5715da8d4abac671fe` (64 members; every one of 63 declared members SHA-256 checked in an independent fresh extraction).
- Native .blend SHA-256: `a4351e81fbe0343963fa9f015754a92889f861baefb55b9590f8d810e5c4049e`.
- Original preview.mp4 SHA-256: `201fb7066547407803fe01c1754eca5bb558ed68562b0f01828b3d9ecffdcac5`.
- Every copied document, script, log and image is byte-identical to the exact already-delivered R2 archive. See `SUPPLEMENT_MANIFEST_SHA256.json` for paths, byte sizes and hashes.
- Existing public repository R2 root README, ZIP, .blend and MP4 are not replaced or duplicated here. If the platform eventually permits supplementing, these additive files can be made separately readable while retaining that exact release.

## Six official acceptance criteria and evidence

| No. | Requirement | Direct evidence in supplement and original release | Scope |
|---|---|---|---|
| 1 | One editable native Blender dynamic mechanical-linkage GT | Original fixed .blend; GT_TASK.md; archived evidence/INDEPENDENT_BLEND_RESULTS.json | Fresh same-SHA Blender 4.5.3 rerun 11/11 |
| 2 | Complete resources; no missing external dependency | ACCEPTANCE_MATRIX.md; SOURCES.md; archived resource check; original ZIP manifest | Original archive CRC and 63/63 SHA verified again |
| 3 | Native editability | GT_TASK.md; source/rig/rig.py; validate.py; actual archived native-driver/constraint/modifier checks | Fresh normal independent 7/7; exact native SHA |
| 4 | Sufficient medium complexity | Four original 720p keyframes; preview.mp4 at original release; technical-media-independent.json; ACCEPTANCE_MATRIX.md | Four actual rendered views, original 4-second preview, no claim of manufacturing fidelity |
| 5 | Derivable and verifiable task | GT_TASK.md; validate.py; run_negative.py; source/qa/independent_blend_acceptance.py; actual original logs and report; evidence/AUDIT_RECOMPUTED_R2.json | Archived 242/242 data recomputed; fresh native 11/11, actual reverse reopen 5/5, and 6/6 negative controls rejected |
| 6 | Clear origin and authorization | SOURCES.md; source/rig/rig.py and source/visual/visual.py | Same original scope of buyer authorization; no asserted new rights or unknown third-party rights |

## Reproduction instructions
Use official Blender 4.5.3 LTS, disable automatic Python execution. No new external assets or paid dependencies are needed for the .blend. Obtain the native file/root README and original package at the fixed commit above.
Run the original whole-package verification only in a fresh extraction of the FULL original R2 ZIP, not in this deliberately smaller evidence-only supplement:
```text
python -B verify_package.py .
blender --disable-autoexec -b SyncShift_GT.blend --python-exit-code 1 -P validate.py
```
For six negative controls, use an isolated writable copy with a new output directory:
```text
python -B run_negative.py <path-to-blender> SyncShift_GT.blend negative-replay
```
The independent negative-phase challenge validator is explained in GT_TASK.md and in the original README.

The original mathematical report records forward and reverse 121 frames each. A fresh, separate arithmetic check of all 242 recorded frames, against the original frozen contract, found a maximum absolute discrepancy of ~1.6093254e-6 in both directions, below the original validator threshold 3e-5. This separate arithmetic rerun confirms the archived data. After the first arithmetic recheck, we located the installed Blender 4.5.3 LTS and performed new independent native tests against the exact same SHA. Native 11/11 (both full 121-frame directions), independent normal 7/7, real separate reverse copy reopened 5/5, six deliberately faulty variants all rejected 6/6, no mutation of original source, and strict original manifest still passes 63/63. Fresh machine-readable reports are under evidence/fresh-native/ and summarized in evidence/AUDIT_RECOMPUTED_R2.json. No fresh rendering or video encoding was performed; media evidence refers to the original unchanged MP4 and keyframes. These results are local technical verification, not buyer review.

This supplement's own manifest only verifies the additive files selected from the original archive and new independent reports and evidence notes. The original full-package verifier deliberately rejects an incomplete package. Original data, images and scope are unchanged. Actual buyer/platform acceptance and settlement remain unverified.
