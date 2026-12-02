#!/usr/bin/env python3
"""PhysGate zero-dependency stdlib engine: lock/verify tests, discover/validate packs, probe CLIs, and stage isolated runs."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
import tempfile

REL_LINK_RE = re.compile(r'(?:\]\(|src=["\'])(\.\.?/[^)"\'#\s]+)')
KEBAB_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
REQUIRED_PACK_KEYS = ("topic", "slug", "kind", "title", "summary", "keywords", "author")
BLIND_ALLOWED_RE = re.compile(r"(^|/)SPEC\.md$|(^|/)tests/test_[^/]+\.py$")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_git_ignore(project: pathlib.Path) -> None:
    if not (project / ".git").exists():
        return
    needed = [".physgate_local/", ".worktrees/"]
    gi = project / ".gitignore"
    target = gi
    if gi.exists():
        r = subprocess.run(["git", "status", "--porcelain", ".gitignore"], cwd=project, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            target = project / ".git" / "info" / "exclude"
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    missing = [e for e in needed if e not in existing.splitlines()]
    if missing:
        target.parent.mkdir(parents=True, exist_ok=True)
        prefix = "" if (not existing or existing.endswith("\n")) else "\n"
        target.write_text(existing + prefix + "\n".join(missing) + "\n", encoding="utf-8")


def user_packs_dir() -> pathlib.Path:
    if env := os.environ.get("PHYSGATE_PACKS_DIR"):
        return pathlib.Path(env).expanduser()
    sys_name = platform.system()
    if sys_name == "Darwin":
        return pathlib.Path.home() / "Library" / "Application Support" / "PhysGate" / "domain-packs"
    if sys_name == "Windows":
        base = pathlib.Path(os.environ.get("APPDATA", pathlib.Path.home() / "AppData" / "Roaming"))
        return base / "PhysGate" / "domain-packs"
    base = pathlib.Path(os.environ.get("XDG_DATA_HOME", pathlib.Path.home() / ".local" / "share"))
    return base / "physgate" / "domain-packs"


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def validate_pack(pack: pathlib.Path) -> list[str]:
    errs: list[str] = []
    text = pack.read_text(encoding="utf-8")
    meta = parse_frontmatter(text)
    if not meta:
        return [f"{pack}: missing YAML frontmatter"]
    for key in REQUIRED_PACK_KEYS:
        if not meta.get(key):
            errs.append(f"{pack}: missing required frontmatter key '{key}'")
    folder = pack.parent.name
    if not KEBAB_RE.match(folder):
        errs.append(f"{pack}: parent folder '{folder}' must be lowercase kebab-case")
    if meta.get("topic") and meta["topic"] != folder:
        errs.append(f"{pack}: frontmatter topic '{meta['topic']}' != parent folder '{folder}'")
    if meta.get("kind") not in ("constraint-pack", "utility"):
        errs.append(f"{pack}: kind must be 'constraint-pack' or 'utility'")
    if rels := REL_LINK_RE.findall(text):
        errs.append(f"{pack}: non-portable relative links found: {rels}")
    return errs


def cmd_lock(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    test_path = (project / args.test_file).resolve() if not pathlib.Path(args.test_file).is_absolute() else pathlib.Path(args.test_file).resolve()
    if not test_path.is_file():
        print(json.dumps({"status": "error", "message": f"Missing test file: {test_path}"}))
        return 1
    ensure_git_ignore(project)
    rel = test_path.relative_to(project).as_posix() if test_path.is_relative_to(project) else test_path.as_posix()
    digest = sha256_file(test_path)
    lockfile = project / ".physgate_local" / "test_physics.sha256"
    lockfile.parent.mkdir(parents=True, exist_ok=True)
    lockfile.write_text(f"{digest}  {rel}\n", encoding="utf-8")
    print(json.dumps({"status": "locked", "file": rel, "sha256": digest, "lockfile": ".physgate_local/test_physics.sha256"}, indent=2))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    lockfile = project / ".physgate_local" / "test_physics.sha256"
    if not lockfile.is_file():
        print(json.dumps({"status": "error", "message": f"Lockfile missing: {lockfile}"}))
        return 1
    line = lockfile.read_text(encoding="utf-8").strip().splitlines()[0]
    expected, rel = line.split(None, 1)
    target = (project / rel.strip()).resolve()
    if not target.is_file():
        print(json.dumps({"status": "tampered", "file": rel, "expected": expected, "actual": None}))
        return 1
    actual = sha256_file(target)
    ok = actual == expected
    print(json.dumps({"status": "ok" if ok else "tampered", "file": rel, "expected": expected, "actual": actual}, indent=2))
    return 0 if ok else 1


def cmd_packs(args: argparse.Namespace) -> int:
    if args.validate:
        errs = validate_pack(pathlib.Path(args.validate).resolve())
        print(json.dumps({"status": "ok" if not errs else "invalid", "errors": errs}, indent=2))
        return 0 if not errs else 1
    project = pathlib.Path(args.project).resolve()
    bundled = pathlib.Path(__file__).resolve().parents[2] / "physgate-packs" / "domain-packs"
    u_dir = user_packs_dir()
    roots = [("project", project / ".physgate_local" / "domain_packs"), ("user", u_dir), ("bundled", bundled)]
    found = []
    for tier, root in roots:
        if not root.is_dir():
            continue
        for pack in sorted(root.rglob("*.pack.md")):
            meta = parse_frontmatter(pack.read_text(encoding="utf-8"))
            found.append({
                "tier": tier,
                "topic": meta.get("topic", pack.parent.name),
                "slug": meta.get("slug", pack.stem.replace(".pack", "")),
                "kind": meta.get("kind", "constraint-pack"),
                "title": meta.get("title", pack.name),
                "summary": meta.get("summary", ""),
                "path": str(pack.resolve()),
            })
    print(json.dumps({"user_packs_dir": str(u_dir), "bundled_packs_dir": str(bundled), "packs": found}, indent=2, ensure_ascii=False))
    return 0


def enriched_path() -> str:
    extras = ["/opt/homebrew/bin", "/usr/local/bin", str(pathlib.Path.home() / ".local" / "bin")]
    cur = os.environ.get("PATH", "").split(os.pathsep)
    return os.pathsep.join(dict.fromkeys([*extras, *cur]))


def cmd_probe_cli(_args: argparse.Namespace) -> int:
    path_env = enriched_path()
    clis = {name: shutil.which(name, path=path_env) for name in ("claude", "gemini", "codex", "opencode")}
    sandboxes = {name: shutil.which(name, path=path_env) for name in ("docker", "podman", "bwrap", "sandbox-exec")}
    print(json.dumps({"clis": clis, "sandboxes": sandboxes}, indent=2))
    return 0


def cmd_stage(args: argparse.Namespace) -> int:
    project = pathlib.Path(os.path.realpath(args.project))
    stage_dir = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix=f"physgate_{args.role}_")))
    manifest = []
    try:
        for raw in args.files:
            src = (project / raw).resolve() if not pathlib.Path(raw).is_absolute() else pathlib.Path(raw).resolve()
            if not src.is_file():
                raise FileNotFoundError(f"Missing staged input: {raw}")
            rel = src.relative_to(project).as_posix() if src.is_relative_to(project) else src.name
            if args.role == "blind" and not BLIND_ALLOWED_RE.search(rel):
                raise PermissionError(f"Role violation: --for blind refuses '{rel}' (only SPEC.md and tests/test_*.py allowed)")
            dst = stage_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            manifest.append({"path": rel, "bytes": dst.stat().st_size, "sha256": sha256_file(dst)})

        sandbox_info: dict[str, object] = {"mode": "none"}
        if args.confidential:
            path_env = enriched_path()
            if shutil.which("docker", path=path_env) or shutil.which("podman", path=path_env):
                eng = "docker" if shutil.which("docker", path=path_env) else "podman"
                sandbox_info = {
                    "mode": eng,
                    "template": f'{eng} run --rm --mount type=bind,source="{stage_dir}",target=/work -w /work <image> <cmd>',
                }
            elif shutil.which("bwrap", path=path_env):
                sandbox_info = {
                    "mode": "bwrap",
                    "template": f'bwrap --unshare-all --share-net --dev /dev --proc /proc --ro-bind /etc /etc --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind-try /lib64 /lib64 --bind "{stage_dir}" "{stage_dir}" --chdir "{stage_dir}" <cmd>',
                }
            elif shutil.which("sandbox-exec", path=path_env):
                probe = project / ".physgate_local" / ".jail_probe"
                probe.parent.mkdir(parents=True, exist_ok=True)
                probe.write_text("physgate-jail-probe\n", encoding="utf-8")
                profile = (
                    f'(version 1)(allow default)'
                    f'(deny file-read* (subpath "{project}"))'
                    f'(deny file-write* (subpath "{project}"))'
                    f'(allow file-read* (subpath "{stage_dir}"))'
                    f'(allow file-write* (subpath "{stage_dir}"))'
                )
                r = subprocess.run(["sandbox-exec", "-p", profile, "/bin/cat", str(probe)], capture_output=True)
                if r.returncode == 0:
                    raise RuntimeError("FATAL: sandbox-exec leak probe read project file; aborting confidential stage")
                sandbox_info = {"mode": "sandbox-exec", "probe_verified": True, "profile": profile}
            else:
                raise RuntimeError("FATAL: Confidential external stage requires docker, podman, bwrap, or verified sandbox-exec")
    except Exception as exc:
        shutil.rmtree(stage_dir, ignore_errors=True)
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1

    print(json.dumps({"status": "staged", "role": args.role, "stage_dir": str(stage_dir), "manifest": manifest, "confidential": args.confidential, "sandbox": sandbox_info}, indent=2))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="gate.py", description="PhysGate deterministic helper")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_lock = sub.add_parser("lock")
    p_lock.add_argument("test_file")
    p_lock.add_argument("--project", default=".")
    p_lock.set_defaults(fn=cmd_lock)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--project", default=".")
    p_ver.set_defaults(fn=cmd_verify)

    p_pk = sub.add_parser("packs")
    p_pk.add_argument("--project", default=".")
    p_pk.add_argument("--validate", default="")
    p_pk.set_defaults(fn=cmd_packs)

    p_pr = sub.add_parser("probe-cli")
    p_pr.set_defaults(fn=cmd_probe_cli)

    p_st = sub.add_parser("stage")
    p_st.add_argument("--for", dest="role", choices=("blind", "examiner"), required=True)
    p_st.add_argument("--confidential", action="store_true")
    p_st.add_argument("--project", default=".")
    p_st.add_argument("files", nargs="+")
    p_st.set_defaults(fn=cmd_stage)

    args = p.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
