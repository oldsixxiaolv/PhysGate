"""Unified OS sandbox detection, Seatbelt/bwrap/Docker probing, and read-only pack self-check execution."""

from __future__ import annotations

import os
import pathlib
import platform
import shutil
import site
import subprocess
import sys
import sysconfig
import tempfile

from common import enriched_path


def sbpl_escape(path_str: str) -> str:
    if any(ch in path_str for ch in ("\x00", "\n", "\r")):
        raise ValueError(f"Unsupported control character in sandbox path: {path_str!r}")
    return path_str.replace("\\", "\\\\").replace('"', '\\"')


def detect_sandboxes(path_env: str | None = None) -> dict[str, str | None]:
    pe = path_env if path_env is not None else enriched_path()
    return {name: shutil.which(name, path=pe) for name in ("bwrap", "sandbox-exec", "docker", "podman")}


def build_bwrap_readonly_base(bwrap_bin: str) -> list[str]:
    argv = [
        bwrap_bin, "--unshare-all", "--die-with-parent", "--new-session",
        "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
        "--ro-bind", "/usr", "/usr", "--ro-bind", "/bin", "/bin",
        "--ro-bind", "/lib", "/lib", "--ro-bind-try", "/lib64", "/lib64",
    ]
    for py_root in sorted({os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix)}):
        if py_root and not py_root.startswith(("/usr", "/bin", "/lib")) and pathlib.Path(py_root).is_dir():
            argv.extend(["--ro-bind", py_root, py_root])
    return argv


def live_probe_sandbox(sandboxes: dict[str, str | None] | None = None) -> str:
    """Live-probe the local OS sandbox runtime and return 'ok', 'failed', or 'skipped'."""
    sb = sandboxes if sandboxes is not None else detect_sandboxes()
    sys_name = platform.system()
    if sys_name == "Darwin" and sb.get("sandbox-exec"):
        try:
            r_dp = subprocess.run(
                [
                    sb["sandbox-exec"], "-p",
                    '(version 1)(deny default)(import "bsd.sb")(allow process-exec)'
                    '(allow file-read* (subpath "/bin")(subpath "/usr")(subpath "/System")(subpath "/Library/Frameworks")(subpath "/dev"))',
                    "/bin/echo", "ok",
                ],
                capture_output=True, text=True, timeout=5,
            )
            return "ok" if (r_dp.returncode == 0 and "ok" in r_dp.stdout) else "failed"
        except Exception:
            return "failed"
    if sys_name == "Linux":
        if sb.get("bwrap"):
            try:
                argv = [*build_bwrap_readonly_base(sb["bwrap"]), "/bin/echo", "ok"]
                r_dp = subprocess.run(argv, capture_output=True, text=True, timeout=5)
                if r_dp.returncode == 0 and "ok" in r_dp.stdout:
                    return "ok"
            except Exception:
                pass
        if sb.get("docker"):
            try:
                r_dk = subprocess.run(
                    [sb["docker"], "run", "--rm", "--network=none", "alpine", "/bin/echo", "ok"],
                    capture_output=True, text=True, timeout=10,
                )
                if r_dk.returncode == 0 and "ok" in r_dk.stdout:
                    return "ok"
            except Exception:
                pass
        if sb.get("bwrap") or sb.get("docker"):
            return "failed"
    return "skipped"


def _build_macos_deny_default_sbpl(
    project: pathlib.Path,
    stage_dir: pathlib.Path,
    sandbox_tmp: pathlib.Path,
    allow_network: bool,
) -> str:
    """Build a true (deny default) macOS Seatbelt profile allowing only OS runtimes + stage_dir + sandbox_tmp."""
    home_real = pathlib.Path(os.path.realpath(str(pathlib.Path.home())))
    py_real = os.path.realpath(sys.executable)
    py_lib_dirs: list[str] = []
    for key in ("stdlib", "platstdlib", "purelib", "platlib"):
        val = sysconfig.get_path(key)
        if val:
            py_lib_dirs.append(val)
    get_site = getattr(site, "getsitepackages", None)
    if callable(get_site):
        try:
            py_lib_dirs.extend(p for p in get_site() if isinstance(p, str))
        except Exception:
            pass
    if getattr(site, "ENABLE_USER_SITE", False):
        get_user_site = getattr(site, "getusersitepackages", None)
        if callable(get_user_site):
            try:
                usp = get_user_site()
                if isinstance(usp, str) and usp:
                    py_lib_dirs.append(usp)
            except Exception:
                pass
    candidates = [
        sys.prefix,
        sys.base_prefix,
        sys.exec_prefix,
        sys.base_exec_prefix,
        os.path.dirname(os.path.dirname(py_real)),
        *py_lib_dirs,
    ]
    sys_roots: set[str] = set()
    for raw in candidates:
        if not raw:
            continue
        rp = pathlib.Path(os.path.realpath(raw))
        if not rp.exists():
            continue
        rp_str = str(rp)
        if rp_str in ("/", "/Users", "/home", str(home_real)):
            continue
        if project.is_relative_to(rp) or rp.is_relative_to(project):
            continue
        if rp.is_relative_to(home_real / "Library") and "Python" not in rp.parts:
            continue
        sys_roots.add(rp_str)

    allow_roots = sorted(
        {
            "/System",
            "/usr",
            "/bin",
            "/sbin",
            "/dev",
            "/Library/Frameworks",
            "/private/var/db",
            "/private/etc",
        }
        | sys_roots
    )
    stage_real = os.path.realpath(str(stage_dir))
    tmp_real = os.path.realpath(str(sandbox_tmp))
    parent_literals = {"/"}
    for root in [*allow_roots, stage_real, tmp_real]:
        cur = pathlib.Path(root).parent
        while str(cur) != "/":
            parent_literals.add(str(cur))
            cur = cur.parent

    mach_services = [
        "com.apple.system.logger",
        "com.apple.system.opendirectoryd.libinfo",
        "com.apple.CoreServices.coreservicesd",
    ]
    if allow_network:
        mach_services.extend([
            "com.apple.SecurityServer",
            "com.apple.trustd.agent",
            "com.apple.SystemConfiguration.configd",
            "com.apple.networkd",
        ])
    mach_rule = "(allow mach-lookup " + " ".join(f'(global-name "{s}")' for s in mach_services) + ")"
    lines = [
        "(version 1)",
        "(deny default)",
        '(import "bsd.sb")',
        "(allow network*)" if allow_network else "(deny network*)",
        "(deny file-read-metadata)",
        "(allow process-exec process-fork)",
        "(allow sysctl-read)",
        mach_rule,
        '(allow file-ioctl (subpath "/dev"))',
        "(allow file-map-executable)",
    ]
    for lit in sorted(parent_literals):
        lines.append(f'(allow file-read-metadata (literal "{sbpl_escape(lit)}"))')
    for root in allow_roots:
        lines.append(f'(allow file-read-metadata file-read* (subpath "{sbpl_escape(root)}"))')
    lines.append('(deny file-read* file-read-metadata (literal "/etc/passwd") (literal "/private/etc/passwd") (literal "/etc/master.passwd") (literal "/private/etc/master.passwd"))')
    lines.append(f'(allow file-read-metadata file-read* (subpath "{sbpl_escape(stage_real)}"))')
    lines.append(f'(allow file-read-metadata file-read* file-write* (subpath "{sbpl_escape(tmp_real)}"))')
    lines.append(f'(deny file-read* file-read-metadata file-write* (subpath "{sbpl_escape(str(project))}"))')
    return "\n".join(lines) + "\n"


def _run_pack_check_sandboxed(code: str) -> tuple[subprocess.CompletedProcess[str] | None, str]:
    """Run an AST-audited pack physics check strictly inside a network-denied read-only OS sandbox (never falls through unsandboxed)."""
    sandboxes = detect_sandboxes()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    sbx_bin = sandboxes.get("sandbox-exec")
    bwrap_bin = sandboxes.get("bwrap")
    td = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="physgate_packchk_")))
    try:
        sb_tmp = td / ".tmp"
        sb_tmp.mkdir(parents=True, exist_ok=True)
        if bwrap_bin:
            argv = [*build_bwrap_readonly_base(bwrap_bin), "--chdir", "/tmp", sys.executable, "-c", code]
            r = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=15.0)
            if r.returncode == 0 or "bwrap:" not in r.stderr:
                return r, "bwrap"
        if sbx_bin:
            prof = _build_macos_deny_default_sbpl(td / "_no_project", td, sb_tmp, allow_network=False)
            r = subprocess.run(
                [sbx_bin, "-p", prof, sys.executable, "-c", code],
                cwd=td,
                env=dict(env, TMPDIR=str(sb_tmp)),
                capture_output=True,
                text=True,
                timeout=15.0,
            )
            return r, "sandbox-exec"
        return None, "ast_only_no_os_sandbox"
    finally:
        shutil.rmtree(td, ignore_errors=True)
