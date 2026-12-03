from __future__ import annotations
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

IDENTITY_FIELDS = ("service_id", "snapshot_id", "content_digest", "evidence_digest",
                   "policy_digest", "generator_digest", "release_digest", "release_identity_version")
CORE_FILES = ("domains.txt", "snapshot_content.json")
SNAPSHOT_FILES = ("domains.txt", "manifest.json", "provenance.json", "checksums.json", "snapshot_content.json")


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} is not a JSON object")
    return value


def same_identity(left: dict, right: dict) -> bool:
    if any(left.get(k) in (None, "") or right.get(k) in (None, "") for k in IDENTITY_FIELDS):
        return False
    if any(str(left[k]) != str(right[k]) for k in IDENTITY_FIELDS):
        return False
    a, b = left.get("generator_inputs"), right.get("generator_inputs")
    return not (a is not None and b is not None and a != b)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def verified_snapshot(root: Path):
    manifest = read_json(root / "manifest.json")
    provenance = read_json(root / "provenance.json")
    checksums = read_json(root / "checksums.json")
    if not same_identity(manifest, provenance) or manifest.get("snapshot_id") != root.name:
        raise ValueError(f"{root}: snapshot identity mismatch")
    for name in SNAPSHOT_FILES:
        path = root / name
        if not path.is_file():
            raise ValueError(f"{root}: required immutable file is missing: {name}")
        if name == "checksums.json":
            continue
        expected = str(checksums.get(name) or "")
        if not expected or sha(path.read_bytes()) != expected:
            raise ValueError(f"{root}: checksum invalid for {name}")
    return manifest, checksums


def snapshots_equivalent(existing: Path, incoming: Path) -> bool:
    try:
        old, old_sums = verified_snapshot(existing)
        new, new_sums = verified_snapshot(incoming)
    except (OSError, ValueError, json.JSONDecodeError):
        return False
    return same_identity(old, new) and all(old_sums.get(k) == new_sums.get(k) for k in CORE_FILES)


def releases_equivalent(existing: Path, incoming: Path) -> bool:
    try:
        old, new = read_json(existing), read_json(incoming)
    except (OSError, ValueError, json.JSONDecodeError):
        return False
    return same_identity(old, new) and old.get("checksums") == new.get("checksums")


def generated_equivalent(existing: Path, incoming: Path) -> bool:
    try:
        old = read_json(existing / "provenance.json")
        new = read_json(incoming / "provenance.json")
        return same_identity(old, new) and (
            (existing / "domains.txt").read_bytes() == (incoming / "domains.txt").read_bytes()
        )
    except (OSError, ValueError, json.JSONDecodeError):
        return False


def copy_tree(source: Path, target: Path) -> None:
    if source.is_dir():
        shutil.copytree(source, target)
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def copy_verified_artifact(source: Path, target: Path, relative: Path) -> str:
    if not target.exists():
        copy_tree(source, target)
        return "copied"
    parts = relative.parts
    if parts and parts[0] == "snapshots":
        if snapshots_equivalent(target, source):
            return "reused-canonical-snapshot"
        raise RuntimeError(f"immutable snapshot ID collision; refusing overwrite: {relative}")
    if parts and parts[0] == "releases":
        if releases_equivalent(target / "release.json", source / "release.json"):
            return "reused-canonical-release"
        raise RuntimeError(f"immutable release ID collision; refusing overwrite: {relative}")
    if parts[:2] == ("generated", "source"):
        if generated_equivalent(target, source):
            return "reused-canonical-generated-view"
        try:
            old = read_json(target / "provenance.json")
            new = read_json(source / "provenance.json")
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"cannot compare generated view {relative}: {exc}") from exc
        old_stamp, new_stamp = str(old.get("created_at") or ""), str(new.get("created_at") or "")
        if not old_stamp or not new_stamp or new_stamp <= old_stamp:
            raise RuntimeError(f"generated view is not strictly newer; refusing overwrite: {relative}")
        shutil.rmtree(target)
        copy_tree(source, target)
        return "updated-newer-generated-view"
    raise RuntimeError(f"unexpected existing artifact path; refusing overwrite: {relative}")


def git_show(stage: int, path: str):
    result = subprocess.run(["git", "show", f":{stage}:{path}"], capture_output=True, check=False)
    return result.stdout if result.returncode == 0 else None


def stage_file(stage: int, path: str):
    value = git_show(stage, path)
    return value if value is not None else git_show(0, path)


def decode_json(raw, label: str):
    if raw is None:
        raise RuntimeError(f"cannot verify rebase conflict: missing {label}")
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"cannot verify rebase conflict: invalid {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"cannot verify rebase conflict: {label} is not an object")
    return value


def verify_snapshot_stages(snapshot_id: str):
    prefix = f"snapshots/{snapshot_id}/"
    manifests, provenances, checksums = {}, {}, {}
    for stage in (2, 3):
        manifests[stage] = decode_json(stage_file(stage, prefix + "manifest.json"), "manifest")
        provenances[stage] = decode_json(stage_file(stage, prefix + "provenance.json"), "provenance")
        checksums[stage] = decode_json(stage_file(stage, prefix + "checksums.json"), "checksums")
        if not same_identity(manifests[stage], provenances[stage]):
            raise RuntimeError(f"{snapshot_id}: manifest/provenance identity differs")
    if not same_identity(manifests[2], manifests[3]):
        raise RuntimeError(f"{snapshot_id}: concurrent release identity differs")
    for name in CORE_FILES:
        if checksums[2].get(name) != checksums[3].get(name):
            raise RuntimeError(f"{snapshot_id}: {name} checksum differs")
        a, b = stage_file(2, prefix + name), stage_file(3, prefix + name)
        if a is None or b is None or a != b or sha(a) != checksums[2].get(name):
            raise RuntimeError(f"{snapshot_id}: {name} payload differs")
    for stage in (2, 3):
        for name in ("manifest.json", "provenance.json"):
            raw = stage_file(stage, prefix + name)
            if raw is None or sha(raw) != checksums[stage].get(name):
                raise RuntimeError(f"{snapshot_id}: {name} checksum mismatch on stage {stage}")


def verify_generated_conflict(path: str):
    left = decode_json(stage_file(2, path), "main provenance")
    right = decode_json(stage_file(3, path), "incoming provenance")
    if not same_identity(left, right):
        raise RuntimeError(f"{path}: generated provenance identity differs")
    domains = str(Path(path).parent / "domains.txt")
    a, b = stage_file(2, domains), stage_file(3, domains)
    if a is None or b is None or a != b:
        raise RuntimeError(f"{path}: generated domains differ")


def resolve_rebase_conflicts():
    result = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U", "-z"],
                             capture_output=True, check=True)
    paths = [x.decode() for x in result.stdout.split(b"\0") if x]
    if not paths:
        raise RuntimeError("rebase failed without unmerged files; refusing blind retry")
    snapshots, generated = set(), set()
    for path in paths:
        parts = Path(path).parts
        if len(parts) == 3 and parts[0] == "snapshots":
            if parts[2] not in {"manifest.json", "provenance.json", "checksums.json", "domains.txt", "snapshot_content.json"}:
                raise RuntimeError(f"unexpected snapshot conflict path: {path}")
            snapshots.add(parts[1])
        elif len(parts) == 4 and parts[:2] == ("generated", "source") and parts[3] in {"provenance.json", "domains.txt"}:
            generated.add(path)
        elif len(parts) == 4 and parts[0] == "releases" and parts[3] == "release.json":
            a = decode_json(stage_file(2, path), "canonical release")
            b = decode_json(stage_file(3, path), "incoming release")
            if not same_identity(a, b) or a.get("checksums") != b.get("checksums"):
                raise RuntimeError(f"{path}: immutable release differs")
        else:
            raise RuntimeError(f"unexpected rebase conflict; fail closed: {path}")
    for snapshot_id in snapshots:
        verify_snapshot_stages(snapshot_id)
    for path in generated:
        if path.endswith("/provenance.json"):
            verify_generated_conflict(path)
        else:
            prov_path = str(Path(path).parent / "provenance.json")
            a = decode_json(stage_file(2, prov_path), "main generated provenance")
            b = decode_json(stage_file(3, prov_path), "incoming generated provenance")
            if not same_identity(a, b):
                raise RuntimeError(f"{path}: generated identity differs")
            x, y = stage_file(2, path), stage_file(3, path)
            if x is None or y is None or x != y:
                raise RuntimeError(f"{path}: generated domains differ")
    # In rebase, --ours is the canonical current-main side. Keep it only after checks above.
    for path in paths:
        subprocess.run(["git", "checkout", "--ours", "--", path], check=True)
        subprocess.run(["git", "add", "--", path], check=True)
    unresolved = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U"],
                                capture_output=True, text=True, check=True).stdout.strip()
    if unresolved:
        raise RuntimeError("unresolved conflicts remain:\n" + unresolved)
    print(f"durable_rebase_conflicts=RESOLVED canonical_main_files={len(paths)}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] != "resolve-rebase-conflicts":
        raise SystemExit("usage: python scripts/durable_bridge_persist.py resolve-rebase-conflicts")
    resolve_rebase_conflicts()
