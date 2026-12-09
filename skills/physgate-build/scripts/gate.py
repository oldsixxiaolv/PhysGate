#!/usr/bin/env python3
"""PhysGate zero-dependency stdlib engine: paper init, per-task isolation, test locking, packs, CLI probe, and isolated staging."""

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
GUARDRAIL_START = "<!-- PHYSGATE:START -->"
GUARDRAIL_END = "<!-- PHYSGATE:END -->"
GUARDRAIL_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")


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


def paper_config_path(project: pathlib.Path) -> pathlib.Path:
    return project / ".physgate_local" / "paper.json"


def load_paper_config(project: pathlib.Path) -> dict[str, object]:
    p = paper_config_path(project)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_paper_config(project: pathlib.Path, cfg: dict[str, object]) -> None:
    p = paper_config_path(project)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def guardrail_block(lang: str, mode: str) -> str:
    return "\n".join([
        GUARDRAIL_START,
        "## PhysGate Paper Workspace Guardrails",
        "",
        "- **Quiet Focus (Default Mute for Other Skills)**: This folder is an isolated PhysGate scientific research workspace. Do **NOT** auto-trigger or invoke any non-`physgate-*` skills (e.g., brainstorming, generic planning, UI/media/unrelated skills) to interrupt or take over research sessions. Only invoke a non-`physgate-*` skill when the researcher **explicitly names or invokes it** (e.g., `/arxiv`, `/paper-compile`).",
        "- **Per-Task Isolation**: Keep each small physics task isolated under `physgate/<task-slug>/` (`DESIGN.md`, `SPEC.md`, `AUDIT_REPORT.md`, `tests/test_physics.py`) with its own lockfile in `.physgate_local/tasks/<task-slug>/`, without altering the paper's own `src/` or `data/` layout. Do **not** silently carry assumptions, units, or chat history across tasks or papers.",
        f"- **Paper Defaults**: Language=`{lang}` | Mode=`{mode}` (stored in `.physgate_local/paper.json`; `confidential` automatically enables Confidential Mode for every task in this paper).",
        GUARDRAIL_END,
    ])


def upsert_guardrail(path: pathlib.Path, block: str) -> str:
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        s_idx = text.find(GUARDRAIL_START)
        e_idx = text.find(GUARDRAIL_END)
        if s_idx != -1 and e_idx != -1 and e_idx >= s_idx:
            updated = text[:s_idx] + block + text[e_idx + len(GUARDRAIL_END):]
            path.write_text(updated, encoding="utf-8")
            return "updated"
        sep = "\n\n" if text.strip() else ""
        path.write_text(text.rstrip() + sep + block + "\n", encoding="utf-8")
        return "appended"
    path.write_text(block + "\n", encoding="utf-8")
    return "created"


def task_progress(project: pathlib.Path, slug: str, active_task: str) -> dict[str, object]:
    tdir = project / "physgate" / slug
    ldir = project / ".physgate_local" / "tasks" / slug
    has_design = (tdir / "DESIGN.md").is_file()
    has_spec = (tdir / "SPEC.md").is_file()
    has_lock = (ldir / "test_physics.sha256").is_file()
    audit_path = tdir / "AUDIT_REPORT.md"
    has_audit = audit_path.is_file()
    has_gate5 = has_audit and ("## 5. Stage 7" in audit_path.read_text(encoding="utf-8", errors="ignore"))
    if has_gate5:
        stage, label = "closed", "Closed (Gate 5 ✓)"
    elif has_audit:
        stage, label = "audited", "Audited (Stage 5-6)"
    elif has_spec and has_lock:
        stage, label = "locked", "Tests Locked (Stage 3b-4)"
    elif has_design:
        stage, label = "designed", "Designed (Stage 2)"
    else:
        stage, label = "empty", "Empty (New)"
    return {
        "slug": slug,
        "active": slug == active_task,
        "stage": stage,
        "label": label,
        "path": f"physgate/{slug}",
        "files": {
            "design": has_design,
            "spec": has_spec,
            "lock": has_lock,
            "audit": has_audit,
            "gate5": has_gate5,
        },
    }


def resolve_task_slug(project: pathlib.Path, task_arg: str, test_rel: str | None = None, for_verify: bool = False) -> tuple[str, str | None]:
    if task_arg:
        if not KEBAB_RE.match(task_arg):
            return "", f"Invalid task slug '{task_arg}': must be lowercase kebab-case"
        return task_arg, None
    if test_rel:
        parts = pathlib.PurePosixPath(test_rel).parts
        if len(parts) >= 3 and parts[0] == "physgate" and KEBAB_RE.match(parts[1]):
            return parts[1], None
    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "").strip()
    if active and KEBAB_RE.match(active):
        t_lock = project / ".physgate_local" / "tasks" / active / "test_physics.sha256"
        root_lock = project / ".physgate_local" / "test_physics.sha256"
        if for_verify:
            if t_lock.is_file() or not root_lock.is_file():
                return active, None
        elif (project / "physgate" / active).is_dir():
            return active, None
    return "", None


def lockfile_for(project: pathlib.Path, slug: str) -> pathlib.Path:
    if slug:
        return project / ".physgate_local" / "tasks" / slug / "test_physics.sha256"
    return project / ".physgate_local" / "test_physics.sha256"


def cmd_init(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    ensure_git_ignore(project)
    for rel in ("physgate", ".physgate_local/domain_packs", ".physgate_local/holdout", ".physgate_local/tasks"):
        (project / rel).mkdir(parents=True, exist_ok=True)
    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "")
    if args.task:
        if not KEBAB_RE.match(args.task):
            print(json.dumps({"status": "error", "message": f"Invalid task slug '{args.task}': must be lowercase kebab-case"}))
            return 1
        (project / "physgate" / args.task / "tests").mkdir(parents=True, exist_ok=True)
        (project / ".physgate_local" / "tasks" / args.task).mkdir(parents=True, exist_ok=True)
        active = args.task
    cfg.update({
        "version": "0.8.0",
        "language": args.lang,
        "experience": args.level,
        "mode": args.mode,
        "active_task": active,
    })
    save_paper_config(project, cfg)
    block = guardrail_block(args.lang, args.mode)
    guardrails = {name: upsert_guardrail(project / name, block) for name in GUARDRAIL_FILES}
    print(json.dumps({
        "status": "initialized",
        "project": str(project),
        "paper": cfg,
        "guardrails": guardrails,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_task(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "")
    tasks_root = project / "physgate"

    if args.action == "list":
        items = []
        if tasks_root.is_dir():
            for d in sorted(p for p in tasks_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name)):
                items.append(task_progress(project, d.name, active))
        print(json.dumps({
            "initialized": paper_config_path(project).is_file(),
            "paper": cfg,
            "active_task": active or None,
            "tasks": items,
        }, indent=2, ensure_ascii=False))
        return 0

    slug = (args.slug or "").strip()
    if not slug or not KEBAB_RE.match(slug):
        print(json.dumps({"status": "error", "message": f"Invalid or missing task slug '{slug}': must be lowercase kebab-case"}))
        return 1

    tdir = tasks_root / slug
    if args.action == "new":
        existed = tdir.is_dir()
        ensure_git_ignore(project)
        (tdir / "tests").mkdir(parents=True, exist_ok=True)
        (project / ".physgate_local" / "tasks" / slug).mkdir(parents=True, exist_ok=True)
        cfg.setdefault("version", "0.8.0")
        cfg.setdefault("language", "en")
        cfg.setdefault("experience", "experienced")
        cfg.setdefault("mode", "open")
        cfg["active_task"] = slug
        save_paper_config(project, cfg)
        print(json.dumps({
            "status": "exists" if existed else "created",
            "task": task_progress(project, slug, slug),
        }, indent=2, ensure_ascii=False))
        return 0

    if not tdir.is_dir():
        print(json.dumps({"status": "error", "message": f"Task not found: physgate/{slug}"}))
        return 1
    cfg["active_task"] = slug
    save_paper_config(project, cfg)
    print(json.dumps({
        "status": "active",
        "task": task_progress(project, slug, slug),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_lock(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    test_path = (project / args.test_file).resolve() if not pathlib.Path(args.test_file).is_absolute() else pathlib.Path(args.test_file).resolve()
    if not test_path.is_file():
        print(json.dumps({"status": "error", "message": f"Missing test file: {test_path}"}))
        return 1
    ensure_git_ignore(project)
    rel = test_path.relative_to(project).as_posix() if test_path.is_relative_to(project) else test_path.as_posix()
    slug, err = resolve_task_slug(project, args.task, test_rel=rel, for_verify=False)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    digest = sha256_file(test_path)
    lockfile = lockfile_for(project, slug)
    lockfile.parent.mkdir(parents=True, exist_ok=True)
    lockfile.write_text(f"{digest}  {rel}\n", encoding="utf-8")
    lock_rel = lockfile.relative_to(project).as_posix()
    print(json.dumps({"status": "locked", "task": slug or None, "file": rel, "sha256": digest, "lockfile": lock_rel}, indent=2))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    slug, err = resolve_task_slug(project, args.task, for_verify=True)
    if err:
        print(json.dumps({"status": "error", "message": err}))
        return 1
    lockfile = lockfile_for(project, slug)
    if not lockfile.is_file():
        print(json.dumps({"status": "error", "task": slug or None, "message": f"Lockfile missing: {lockfile}"}))
        return 1
    line = lockfile.read_text(encoding="utf-8").strip().splitlines()[0]
    expected, rel = line.split(None, 1)
    target = (project / rel.strip()).resolve()
    if not target.is_file():
        print(json.dumps({"status": "tampered", "task": slug or None, "file": rel, "expected": expected, "actual": None}))
        return 1
    actual = sha256_file(target)
    ok = actual == expected
    print(json.dumps({"status": "ok" if ok else "tampered", "task": slug or None, "file": rel, "expected": expected, "actual": actual}, indent=2))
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

    p_init = sub.add_parser("init")
    p_init.add_argument("--lang", choices=("zh", "en"), default="en")
    p_init.add_argument("--level", choices=("beginner", "experienced"), default="experienced")
    p_init.add_argument("--mode", choices=("open", "confidential"), default="open")
    p_init.add_argument("--task", default="")
    p_init.add_argument("--project", default=".")
    p_init.set_defaults(fn=cmd_init)

    p_task = sub.add_parser("task")
    p_task.add_argument("action", choices=("list", "new", "use"))
    p_task.add_argument("slug", nargs="?", default="")
    p_task.add_argument("--project", default=".")
    p_task.set_defaults(fn=cmd_task)

    p_lock = sub.add_parser("lock")
    p_lock.add_argument("test_file")
    p_lock.add_argument("--task", default="")
    p_lock.add_argument("--project", default=".")
    p_lock.set_defaults(fn=cmd_lock)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--task", default="")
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
