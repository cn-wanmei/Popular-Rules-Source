from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path, PurePosixPath
from typing import Any
import yaml

SHA40=re.compile(r"^[0-9a-f]{40}$")
SHA256=re.compile(r"^[0-9a-f]{64}$")
FIELDS=("content_digest","evidence_digest","policy_digest","generator_digest","release_digest","release_identity_version")

def read_json(path:Path,label:str)->dict[str,Any]:
    try: value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc: raise RuntimeError(f"{label} cannot be read: {path}: {exc}") from exc
    if not isinstance(value,dict): raise RuntimeError(f"{label} must be a JSON object")
    return value

def digest(path:Path)->str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def seal_report(root:Path,source_ref:str)->dict[str,Any]:
    """Re-pin a complete durable seal to a commit containing lifecycle + Phase-2 SSOT."""
    if not SHA40.fullmatch(source_ref): raise RuntimeError("source_ref must be a lowercase 40-character Git SHA")
    rp=root/"reports/durable-bridge/latest.json"
    report=read_json(rp,"durable bridge report")
    if report.get("schema")!="popular_rules_source_durable_bridge_v3": raise RuntimeError("only durable bridge v3 seals can be refreshed")
    for field in ("run_completeness","batch_completeness","seal_completeness"):
        if report.get(field)!="COMPLETE": raise RuntimeError(f"refusing to refresh incomplete seal: {field}={report.get(field)!r}")
    services=report.get("services")
    if not isinstance(services,dict) or not services: raise RuntimeError("durable bridge services must be non-empty")
    try: persisted=int(report.get("persisted_count"))
    except (TypeError,ValueError) as exc: raise RuntimeError("persisted_count must be integer") from exc
    if persisted!=len(services) or report.get("incomplete") or report.get("missing_from_execution"):
        raise RuntimeError("refusing to refresh incomplete durable closure")
    old_ref=str(report.get("persistence_commit") or "")
    if not SHA40.fullmatch(old_ref): raise RuntimeError("original persistence_commit is invalid")

    p2path=root/"reports/generated/phase2_service_completion.json"
    p2=read_json(p2path,"Phase-2 report")
    p2_services=p2.get("services")
    if p2.get("schema")!="phase2_service_completion_derived_v1" or not isinstance(p2_services,dict):
        raise RuntimeError("unsupported or invalid Phase-2 completion report")
    lpath=root/"config/source_canary_state.yaml"
    try: lifecycle=yaml.safe_load(lpath.read_text(encoding="utf-8")) or {}
    except (OSError,yaml.YAMLError) as exc: raise RuntimeError(f"Source lifecycle SSOT cannot be read: {exc}") from exc
    ls=lifecycle.get("services")
    if lifecycle.get("schema")!="popular_rules_source_lifecycle_v1" or not isinstance(ls,dict):
        raise RuntimeError("unsupported or invalid Source lifecycle SSOT")
    missing_p2=sorted(set(services)-set(p2_services)); missing_l=sorted(set(services)-set(ls))
    if missing_p2 or missing_l: raise RuntimeError(f"exact-ref closure missing rows: phase2={missing_p2}, lifecycle={missing_l}")

    matched=[]; mismatched=[]
    for sid,item in sorted(services.items()):
        if not isinstance(item,dict) or item.get("status")!="PERSISTED": raise RuntimeError(f"{sid}: durable status is not PERSISTED")
        if item.get("source_ref")!=old_ref: raise RuntimeError(f"{sid}: service source_ref differs from previous persistence_commit")
        snap=str(item.get("snapshot_id") or ""); rel=f"releases/{sid}/{snap}/release.json"; rel_item=str(item.get("release_path") or "")
        parts=PurePosixPath(rel_item).parts
        if not snap or rel_item!=rel or ".." in parts or PurePosixPath(rel_item).is_absolute(): raise RuntimeError(f"{sid}: unsafe or mismatched release path")
        release=read_json(root/rel,f"{sid} release")
        if release.get("service_id")!=sid or release.get("snapshot_id")!=snap: raise RuntimeError(f"{sid}: release identity mismatch")
        for field in FIELDS:
            if str(release.get(field) or "")!=str(item.get(field) or ""): raise RuntimeError(f"{sid}: release {field} mismatch")
        checks=release.get("checksums")
        if not isinstance(checks,dict) or not checks: raise RuntimeError(f"{sid}: release checksums missing")
        snaproot=root/"snapshots"/snap
        for name,expected in sorted(checks.items()):
            if PurePosixPath(name).name!=name or name in {"",".",".."} or not isinstance(expected,str) or not SHA256.fullmatch(expected):
                raise RuntimeError(f"{sid}: invalid checksum entry {name!r}")
            path=snaproot/name
            if not path.is_file() or digest(path)!=expected: raise RuntimeError(f"{sid}: immutable checksum mismatch for {name}")
        domains_sha=str(checks.get("domains.txt") or "")
        if item.get("expected_sha256")!=domains_sha: raise RuntimeError(f"{sid}: durable domains checksum mismatch")
        generated=root/"generated"/"source"/sid/"domains.txt"
        if not generated.is_file() or digest(generated)!=domains_sha: raise RuntimeError(f"{sid}: generated domains checksum mismatch")
        p2item=p2_services[sid]; life=ls[sid]
        if not isinstance(p2item,dict) or not isinstance(life,dict): raise RuntimeError(f"{sid}: Phase-2/lifecycle records must be objects")
        aligned=(str(p2item.get("snapshot_id") or "")==snap
                 and str(p2item.get("release_digest") or "")==str(item.get("release_digest") or "")
                 and str(p2item.get("declared_state") or "").lower()==str(life.get("state") or "").lower())
        (matched if aligned else mismatched).append(sid)

    report["artifact_persistence_commit"]=str(report.get("artifact_persistence_commit") or old_ref)
    report["persistence_commit"]=source_ref
    report["lifecycle_status_commit"]=source_ref
    report["phase2_report_commit"]=source_ref
    report["phase2_alignment"]={
        "schema":"source_phase2_exact_ref_alignment_v1","matched_count":len(matched),
        "mismatched_count":len(mismatched),"matched_services":matched,"mismatched_services":mismatched,
        "phase2_report_sha256":digest(p2path),"lifecycle_config_sha256":digest(lpath)}
    refreshed={}
    for sid,original in services.items():
        item=dict(original); item["artifact_source_ref"]=str(item.get("artifact_source_ref") or old_ref); item["source_ref"]=source_ref
        refreshed[sid]=item
    report["services"]=refreshed
    rp.write_text(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return report

def main()->int:
    parser=argparse.ArgumentParser(); parser.add_argument("--source-ref",required=True); parser.add_argument("--root",type=Path,default=Path("."))
    args=parser.parse_args(); report=seal_report(args.root,args.source_ref); a=report["phase2_alignment"]
    print(f"durable_status_seal=PASS services={report['persisted_count']} source_ref={report['persistence_commit']} phase2_matched={a['matched_count']} phase2_mismatched={a['mismatched_count']}")
    return 0

if __name__=="__main__": raise SystemExit(main())
