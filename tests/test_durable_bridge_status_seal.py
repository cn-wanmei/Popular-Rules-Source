from __future__ import annotations
import hashlib,json
from pathlib import Path
import pytest,yaml
from scripts.durable_bridge_status_seal import seal_report

def sha(data:bytes)->str: return hashlib.sha256(data).hexdigest()

def fixture(root:Path):
    sid,snap,old,new="example-service","snap-example-service-abc","1"*40,"2"*40
    snapshot=root/"snapshots"/snap; snapshot.mkdir(parents=True)
    files={"domains.txt":b"example.org\n","manifest.json":b"{}\n","provenance.json":b"{}\n","snapshot_content.json":b'{"assets":[],"evidence":[]}\n'}
    for name,raw in files.items(): (snapshot/name).write_bytes(raw)
    sums={name:sha(raw) for name,raw in files.items()}
    release={"service_id":sid,"snapshot_id":snap,"content_digest":"a"*64,"evidence_digest":"b"*64,"policy_digest":"c"*64,"generator_digest":"d"*64,"release_digest":"e"*64,"release_identity_version":"2","checksums":sums}
    rp=root/"releases"/sid/snap/"release.json"; rp.parent.mkdir(parents=True); rp.write_text(json.dumps(release))
    gen=root/"generated"/"source"/sid; gen.mkdir(parents=True); (gen/"domains.txt").write_bytes(files["domains.txt"])
    item={"status":"PERSISTED","source_ref":old,"snapshot_id":snap,"release_path":f"releases/{sid}/{snap}/release.json","expected_sha256":sums["domains.txt"],**{k:release[k] for k in ("content_digest","evidence_digest","policy_digest","generator_digest","release_digest","release_identity_version")}}
    report={"schema":"popular_rules_source_durable_bridge_v3","run_completeness":"COMPLETE","batch_completeness":"COMPLETE","seal_completeness":"COMPLETE","persisted_count":1,"incomplete":[],"missing_from_execution":[],"persistence_commit":old,"services":{sid:item}}
    p=root/"reports"/"durable-bridge"/"latest.json"; p.parent.mkdir(parents=True); p.write_text(json.dumps(report))
    p2=root/"reports"/"generated"/"phase2_service_completion.json"; p2.parent.mkdir(parents=True); p2.write_text(json.dumps({"schema":"phase2_service_completion_derived_v1","services":{sid:{"snapshot_id":snap,"release_digest":release["release_digest"],"declared_state":"review","verified":True}}}))
    lp=root/"config"/"source_canary_state.yaml"; lp.parent.mkdir(parents=True); lp.write_text(yaml.safe_dump({"schema":"popular_rules_source_lifecycle_v1","services":{sid:{"state":"review","enabled":True}}}))
    return old,new

def test_reseal_points_to_exact_ref_and_preserves_artifact_commit(tmp_path:Path):
    old,new=fixture(tmp_path); report=seal_report(tmp_path,new); item=report["services"]["example-service"]
    assert report["artifact_persistence_commit"]==old and report["persistence_commit"]==new
    assert report["phase2_report_commit"]==new and report["lifecycle_status_commit"]==new
    assert item["artifact_source_ref"]==old and item["source_ref"]==new
    assert report["phase2_alignment"]["matched_services"]==["example-service"]
    assert yaml.safe_load((tmp_path/"config/source_canary_state.yaml").read_text())["services"]["example-service"]["state"]=="review"

def test_reseal_rejects_partial_report(tmp_path:Path):
    _,new=fixture(tmp_path); p=tmp_path/"reports/durable-bridge/latest.json"; d=json.loads(p.read_text()); d["seal_completeness"]="PARTIAL"; p.write_text(json.dumps(d))
    with pytest.raises(RuntimeError,match="incomplete"): seal_report(tmp_path,new)

def test_reseal_rejects_checksum_drift(tmp_path:Path):
    _,new=fixture(tmp_path); (tmp_path/"snapshots/snap-example-service-abc/domains.txt").write_text("tampered.example\n")
    with pytest.raises(RuntimeError,match="checksum mismatch"): seal_report(tmp_path,new)

def test_phase2_mismatch_is_recorded(tmp_path:Path):
    _,new=fixture(tmp_path); p=tmp_path/"reports/generated/phase2_service_completion.json"; d=json.loads(p.read_text()); d["services"]["example-service"]["snapshot_id"]="older-snapshot"; p.write_text(json.dumps(d))
    report=seal_report(tmp_path,new); assert report["phase2_alignment"]["mismatched_services"]==["example-service"]
