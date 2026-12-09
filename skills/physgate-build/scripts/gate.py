#!/usr/bin/env python3
"""PhysGate zero-dependency stdlib engine: paper init, per-task isolation, test locking, packs, CLI probe, and isolated staging."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

VERSION = "0.9.0"
REL_LINK_RE = re.compile(r'(?:\]\(|src=["\'])(\.\.?/[^)"\'#\s]+)')
LEAKED_PATH_RE = re.compile(r"(?:^|[\s(`\"'])(?:/Users/[^\s`\"')]+|/home/[^\s`\"')]+|[A-Za-z]:\\Users\\[^\s`\"')]+)")
KEBAB_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
REQUIRED_PACK_KEYS = ("topic", "slug", "kind", "title", "summary", "keywords", "author")
BLIND_ALLOWED_RE = re.compile(r"(^|/)SPEC\.md$|(^|/)tests/test_[^/]+\.py$")
EXAMINER_DENIED_RE = re.compile(r"(^|/)\.physgate_local(/|$)|(^|/)DESIGN\.md$|(^|/)AUDIT_REPORT\.md$")
GATE5_CONFIRM_RE = re.compile(r"Human-Confirmed:\s*YES\b", re.IGNORECASE)
GUARDRAIL_START = "<!-- PHYSGATE:START -->"
GUARDRAIL_END = "<!-- PHYSGATE:END -->"
GUARDRAIL_FILES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_exclude_path(project: pathlib.Path) -> pathlib.Path | None:
    r = subprocess.run(
        ["git", "rev-parse", "--git-path", "info/exclude"],
        cwd=project,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 or not r.stdout.strip():
        return None
    p = pathlib.Path(r.stdout.strip())
    return p if p.is_absolute() else (project / p).resolve()


def ensure_git_ignore(project: pathlib.Path, always_write: bool = False) -> None:
    has_git = (project / ".git").exists()
    if not has_git and not always_write:
        return
    needed = [".physgate_local/", ".worktrees/"]
    gi = project / ".gitignore"
    target = gi
    if has_git and gi.exists():
        r = subprocess.run(["git", "status", "--porcelain", ".gitignore"], cwd=project, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            excl = git_exclude_path(project)
            if excl is not None:
                target = excl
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


def parse_keywords(raw: str) -> list[str]:
    s = raw.strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    items = [part.strip().strip('"').strip("'") for part in s.split(",")]
    return [i for i in items if i]


def parse_frontmatter(text: str) -> dict[str, object]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    meta: dict[str, object] = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            key = k.strip()
            val = v.strip()
            if key == "keywords":
                meta[key] = parse_keywords(val)
            else:
                meta[key] = val.strip('"').strip("'")
    return meta


def validate_pack(pack: pathlib.Path) -> list[str]:
    errs: list[str] = []
    text = pack.read_text(encoding="utf-8")
    meta = parse_frontmatter(text)
    if not meta:
        return [f"{pack}: missing YAML frontmatter"]
    for key in REQUIRED_PACK_KEYS:
        val = meta.get(key)
        if not val or (key == "keywords" and not isinstance(val, list)):
            errs.append(f"{pack}: missing or invalid frontmatter key '{key}'")
    folder = pack.parent.name
    if not KEBAB_RE.match(folder):
        errs.append(f"{pack}: parent folder '{folder}' must be lowercase kebab-case")
    if meta.get("topic") and meta["topic"] != folder:
        errs.append(f"{pack}: frontmatter topic '{meta['topic']}' != parent folder '{folder}'")
    kind = str(meta.get("kind") or "")
    if kind not in ("constraint-pack", "utility"):
        errs.append(f"{pack}: kind must be 'constraint-pack' or 'utility'")
    else:
        req_sections = ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.") if kind == "constraint-pack" else ("## 1.", "## 2.")
        for sec in req_sections:
            if sec not in text:
                errs.append(f"{pack}: missing required section heading '{sec}'")
    if rels := REL_LINK_RE.findall(text):
        errs.append(f"{pack}: non-portable relative links found: {rels}")
    if leaked := LEAKED_PATH_RE.findall(text):
        errs.append(f"{pack}: personal/local absolute paths found: {leaked}")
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
        # Remove all complete blocks cleanly; if an orphan START exists without END, strip from START to EOF.
        block_re = re.compile(re.escape(GUARDRAIL_START) + r".*?" + re.escape(GUARDRAIL_END), re.DOTALL)
        had_marker = (GUARDRAIL_START in text) or (GUARDRAIL_END in text)
        cleaned = block_re.sub("", text)
        if GUARDRAIL_START in cleaned:
            cleaned = cleaned[: cleaned.find(GUARDRAIL_START)]
        cleaned = cleaned.replace(GUARDRAIL_END, "").rstrip()
        sep = "\n\n" if cleaned else ""
        path.write_text(cleaned + sep + block + "\n", encoding="utf-8")
        return "updated" if had_marker else "appended"
    path.write_text(block + "\n", encoding="utf-8")
    return "created"


def verify_lockfile(project: pathlib.Path, lockfile: pathlib.Path) -> tuple[str, str | None, str | None, str | None]:
    """Return (status, rel, expected, actual) where status in {'missing', 'invalid', 'ok', 'tampered'}."""
    if not lockfile.is_file():
        return "missing", None, None, None
    lines = [ln.strip() for ln in lockfile.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return "invalid", None, None, None
    parts = lines[0].split(None, 1)
    if len(parts) != 2:
        return "invalid", None, None, None
    expected, rel = parts[0], parts[1].strip()
    target = (project / rel).resolve()
    if not target.is_relative_to(project.resolve()):
        return "invalid", rel, expected, None
    if not target.is_file():
        return "tampered", rel, expected, None
    actual = sha256_file(target)
    return ("ok" if actual == expected else "tampered"), rel, expected, actual


def task_progress(project: pathlib.Path, slug: str, active_task: str) -> dict[str, object]:
    tdir = project / "physgate" / slug
    lockfile = project / ".physgate_local" / "tasks" / slug / "test_physics.sha256"
    has_design = (tdir / "DESIGN.md").is_file()
    has_spec = (tdir / "SPEC.md").is_file()
    lock_status, _, _, _ = verify_lockfile(project, lockfile)
    has_lock = lock_status == "ok"
    is_tampered = lock_status in ("tampered", "invalid")
    audit_path = tdir / "AUDIT_REPORT.md"
    has_audit = audit_path.is_file()
    audit_text = audit_path.read_text(encoding="utf-8", errors="ignore") if has_audit else ""
    has_stage7_hdr = "## 5. Stage 7" in audit_text
    has_gate5 = has_stage7_hdr and bool(GATE5_CONFIRM_RE.search(audit_text[audit_text.find("## 5. Stage 7") :]))

    if is_tampered:
        stage, label = "tampered", "Tampered ❌ (Re-verify)"
    elif has_gate5:
        stage, label = "closed", "Closed (Gate 5 ✓)"
    elif has_stage7_hdr:
        stage, label = "awaiting_gate5", "Awaiting Gate 5 Sign-Off"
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
            "lock_status": lock_status,
            "audit": has_audit,
            "gate5": has_gate5,
        },
    }


def resolve_task_slug(
    project: pathlib.Path,
    task_arg: str,
    test_rel: str | None = None,
    for_verify: bool = False,
) -> tuple[str, str | None]:
    path_slug = ""
    if test_rel:
        parts = pathlib.PurePosixPath(test_rel).parts
        if len(parts) >= 3 and parts[0] == "physgate" and KEBAB_RE.match(parts[1]):
            path_slug = parts[1]

    if task_arg:
        if not KEBAB_RE.match(task_arg):
            return "", f"Invalid task slug '{task_arg}': must be lowercase kebab-case"
        if path_slug and path_slug != task_arg:
            return "", f"Cross-task mismatch: --task '{task_arg}' cannot lock file under 'physgate/{path_slug}/'"
        if not for_verify and not (project / "physgate" / task_arg).is_dir():
            return "", f"Task directory missing: physgate/{task_arg} (run 'gate.py task new {task_arg}' first)"
        return task_arg, None

    if path_slug:
        return path_slug, None

    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "").strip()
    if active and KEBAB_RE.match(active) and (project / "physgate" / active).is_dir():
        # Never silently fall back to legacy root lock when an initialized active task exists.
        return active, None
    return "", None


def lockfile_for(project: pathlib.Path, slug: str) -> pathlib.Path:
    if slug:
        return project / ".physgate_local" / "tasks" / slug / "test_physics.sha256"
    return project / ".physgate_local" / "test_physics.sha256"


def sbpl_escape(path_str: str) -> str:
    if any(ch in path_str for ch in ("\x00", "\n", "\r")):
        raise ValueError(f"Unsupported control character in sandbox path: {path_str!r}")
    return path_str.replace("\\", "\\\\").replace('"', '\\"')


def cmd_init(args: argparse.Namespace) -> int:
    project = pathlib.Path(args.project).resolve()
    ensure_git_ignore(project, always_write=True)
    for rel in ("physgate", ".physgate_local/domain_packs", ".physgate_local/holdout", ".physgate_local/tasks"):
        (project / rel).mkdir(parents=True, exist_ok=True)
    cfg = load_paper_config(project)
    active = str(cfg.get("active_task") or "")
    if active and not (project / "physgate" / active).is_dir():
        active = ""
    if args.task:
        if not KEBAB_RE.match(args.task):
            print(json.dumps({"status": "error", "message": f"Invalid task slug '{args.task}': must be lowercase kebab-case"}))
            return 1
        tdir = project / "physgate" / args.task
        existed = tdir.is_dir()
        (tdir / "tests").mkdir(parents=True, exist_ok=True)
        ldir = project / ".physgate_local" / "tasks" / args.task
        ldir.mkdir(parents=True, exist_ok=True)
        if not existed:
            stale = ldir / "test_physics.sha256"
            if stale.exists():
                stale.unlink()
        active = args.task
    cfg.update({
        "version": VERSION,
        "initialized": True,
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
    raw_active = str(cfg.get("active_task") or "").strip()
    tasks_root = project / "physgate"
    active = raw_active if (raw_active and (tasks_root / raw_active).is_dir()) else ""
    dangling = raw_active if (raw_active and not active) else None

    if args.action == "list":
        items = []
        if tasks_root.is_dir():
            for d in sorted(p for p in tasks_root.iterdir() if p.is_dir() and KEBAB_RE.match(p.name)):
                items.append(task_progress(project, d.name, active))
        out: dict[str, object] = {
            "initialized": bool(cfg.get("initialized")),
            "paper": cfg,
            "active_task": active or None,
            "tasks": items,
        }
        if dangling:
            out["dangling_active_task"] = dangling
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    slug = (args.slug or "").strip()
    if not slug or not KEBAB_RE.match(slug):
        print(json.dumps({"status": "error", "message": f"Invalid or missing task slug '{slug}': must be lowercase kebab-case"}))
        return 1

    tdir = tasks_root / slug
    if args.action == "new":
        existed = tdir.is_dir()
        ensure_git_ignore(project, always_write=True)
        (tdir / "tests").mkdir(parents=True, exist_ok=True)
        ldir = project / ".physgate_local" / "tasks" / slug
        ldir.mkdir(parents=True, exist_ok=True)
        if not existed:
            stale = ldir / "test_physics.sha256"
            if stale.exists():
                stale.unlink()
        cfg.setdefault("version", VERSION)
        cfg.setdefault("initialized", False)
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
    raw_test = pathlib.Path(args.test_file)
    candidate = (project / raw_test) if not raw_test.is_absolute() else raw_test
    if candidate.is_symlink():
        print(json.dumps({"status": "error", "message": f"Refusing symlink test file: {args.test_file}"}))
        return 1
    test_path = candidate.resolve()
    if not test_path.is_file():
        print(json.dumps({"status": "error", "message": f"Missing test file: {test_path}"}))
        return 1
    if not test_path.is_relative_to(project):
        print(json.dumps({"status": "error", "message": f"Test file must reside inside project: {test_path}"}))
        return 1
    ensure_git_ignore(project)
    rel = test_path.relative_to(project).as_posix()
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
    status, rel, expected, actual = verify_lockfile(project, lockfile)
    if status == "missing":
        print(json.dumps({"status": "error", "task": slug or None, "message": f"Lockfile missing: {lockfile}"}))
        return 1
    if status == "invalid":
        print(json.dumps({"status": "error", "task": slug or None, "message": f"Malformed or out-of-project lockfile: {lockfile}"}))
        return 1
    print(json.dumps({"status": status, "task": slug or None, "file": rel, "expected": expected, "actual": actual}, indent=2))
    return 0 if status == "ok" else 1


def cmd_packs(args: argparse.Namespace) -> int:
    if args.validate:
        errs = validate_pack(pathlib.Path(args.validate).resolve())
        print(json.dumps({"status": "ok" if not errs else "invalid", "errors": errs}, indent=2))
        return 0 if not errs else 1
    project = pathlib.Path(args.project).resolve()
    bundled = pathlib.Path(__file__).resolve().parents[2] / "physgate-packs" / "domain-packs"
    u_dir = user_packs_dir()
    roots = [("project", project / ".physgate_local" / "domain_packs"), ("user", u_dir), ("bundled", bundled)]
    topic_filter = (args.topic or "").strip().lower()
    query_filter = (args.query or "").strip().lower()
    seen: set[tuple[str, str]] = set()
    found = []
    for tier, root in roots:
        if not root.is_dir():
            continue
        for pack in sorted(root.rglob("*.pack.md")):
            meta = parse_frontmatter(pack.read_text(encoding="utf-8"))
            topic = str(meta.get("topic") or pack.parent.name)
            slug = str(meta.get("slug") or pack.stem.replace(".pack", ""))
            key = (topic, slug)
            if not args.all and key in seen:
                continue
            keywords = meta.get("keywords") if isinstance(meta.get("keywords"), list) else []
            item = {
                "tier": tier,
                "topic": topic,
                "slug": slug,
                "kind": str(meta.get("kind") or "constraint-pack"),
                "title": str(meta.get("title") or pack.name),
                "summary": str(meta.get("summary") or ""),
                "keywords": keywords,
                "path": str(pack.resolve()),
            }
            if topic_filter and topic.lower() != topic_filter:
                continue
            if query_filter:
                hay = " ".join([topic, slug, str(item["title"]), str(item["summary"]), *map(str, keywords)]).lower()
                if query_filter not in hay:
                    continue
            seen.add(key)
            found.append(item)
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
    python_env = {
        "executable": sys.executable,
        "pytest": importlib.util.find_spec("pytest") is not None,
        "numpy": importlib.util.find_spec("numpy") is not None,
    }
    print(json.dumps({"clis": clis, "sandboxes": sandboxes, "python_env": python_env}, indent=2))
    return 0


def has_symlink_component(path: pathlib.Path, stop_at: pathlib.Path) -> bool:
    cur = path
    while True:
        if cur.is_symlink():
            return True
        if cur == stop_at or cur == cur.parent:
            return False
        cur = cur.parent


def cmd_stage(args: argparse.Namespace) -> int:
    project = pathlib.Path(os.path.realpath(args.project))
    stage_dir = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix=f"physgate_{args.role}_")))
    manifest = []
    probe: pathlib.Path | None = None
    try:
        for raw in args.files:
            raw_path = pathlib.Path(raw)
            cand = (project / raw_path) if not raw_path.is_absolute() else raw_path
            if cand.is_symlink() or (cand.is_relative_to(project) and has_symlink_component(cand, project)):
                raise PermissionError(f"Refusing symlink in staged input: {raw}")
            src = cand.resolve()
            if not src.is_file():
                raise FileNotFoundError(f"Missing staged input: {raw}")
            if not src.is_relative_to(project):
                raise PermissionError(f"Refusing out-of-project staged input: {raw}")
            rel = src.relative_to(project).as_posix()
            if args.role == "blind" and not BLIND_ALLOWED_RE.search(rel):
                raise PermissionError(f"Role violation: --for blind refuses '{rel}' (only SPEC.md and tests/test_*.py allowed)")
            if args.role == "examiner" and EXAMINER_DENIED_RE.search(rel):
                raise PermissionError(f"Role violation: --for examiner refuses '{rel}' (no .physgate_local/, DESIGN.md, or prior AUDIT_REPORT.md)")
            dst = stage_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            manifest.append({"path": rel, "bytes": dst.stat().st_size, "sha256": sha256_file(dst)})

        sandbox_info: dict[str, object] = {"mode": "none"}
        if args.confidential:
            path_env = enriched_path()
            q_stage = shlex.quote(str(stage_dir))
            if shutil.which("docker", path=path_env) or shutil.which("podman", path=path_env):
                eng = "docker" if shutil.which("docker", path=path_env) else "podman"
                sandbox_info = {
                    "mode": eng,
                    "probe_verified": False,
                    "note": "Template only (not auto-executed). Keep --network none for local runners; remove only when explicitly authorized at GATE 4.",
                    "template": f"{eng} run --rm --network none --read-only --tmpfs /tmp --mount type=bind,source={q_stage},target=/work -w /work <image> <cmd>",
                }
            elif shutil.which("bwrap", path=path_env):
                sandbox_info = {
                    "mode": "bwrap",
                    "probe_verified": False,
                    "note": "Template only (not auto-executed). Network is isolated by --unshare-all; add --share-net only if explicitly approved at GATE 4.",
                    "template": f"bwrap --unshare-all --dev /dev --proc /proc --ro-bind /usr /usr --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind-try /lib64 /lib64 --bind {q_stage} {q_stage} --chdir {q_stage} <cmd>",
                }
            elif shutil.which("sandbox-exec", path=path_env):
                probe = project / ".physgate_local" / ".jail_probe"
                probe.parent.mkdir(parents=True, exist_ok=True)
                probe.write_text("physgate-jail-probe\n", encoding="utf-8")
                esc_proj = sbpl_escape(str(project))
                esc_stage = sbpl_escape(str(stage_dir))
                home_dir = pathlib.Path(os.path.realpath(str(pathlib.Path.home())))
                extra_denies = "".join(
                    f'(deny file-read* (subpath "{sbpl_escape(str(home_dir / sub))}"))'
                    for sub in (".ssh", ".aws", ".gnupg")
                )
                profile = (
                    f"(version 1)(allow default)"
                    f'(deny file-read* (subpath "{esc_proj}"))'
                    f'(deny file-write* (subpath "{esc_proj}"))'
                    f"{extra_denies}"
                    f'(allow file-read* (subpath "{esc_stage}"))'
                    f'(allow file-write* (subpath "{esc_stage}"))'
                )
                r_syn = subprocess.run(["sandbox-exec", "-p", profile, "/usr/bin/true"], capture_output=True, text=True)
                if r_syn.returncode != 0:
                    raise RuntimeError(f"FATAL: sandbox-exec profile failed syntax/run check (exit {r_syn.returncode}): {r_syn.stderr.strip()}")
                r_probe = subprocess.run(["sandbox-exec", "-p", profile, "/bin/cat", str(probe)], capture_output=True, text=True)
                if r_probe.returncode == 0:
                    raise RuntimeError("FATAL: sandbox-exec leak probe read project file; aborting confidential stage")
                sandbox_info = {
                    "mode": "sandbox-exec",
                    "probe_verified": True,
                    "note": "Verified blocks paper root plus ~/.ssh, ~/.aws, ~/.gnupg. Delete stage_dir after audit.",
                    "profile": profile,
                }
            else:
                raise RuntimeError("FATAL: Confidential external stage requires docker, podman, bwrap, or verified sandbox-exec")
    except Exception as exc:
        shutil.rmtree(stage_dir, ignore_errors=True)
        print(json.dumps({"status": "error", "message": str(exc)}))
        return 1
    finally:
        if probe is not None and probe.exists():
            try:
                probe.unlink()
            except OSError:
                pass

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
    p_pk.add_argument("--topic", default="")
    p_pk.add_argument("--query", default="")
    p_pk.add_argument("--all", action="store_true")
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
