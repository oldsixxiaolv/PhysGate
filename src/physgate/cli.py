"""PEP 621 console entry point (`physgate`) dispatching cleanly to `gate.main()`."""

from __future__ import annotations

import importlib
import sys
from collections.abc import Sequence
from types import ModuleType

from physgate import find_scripts_dir


def _load_gate_module() -> ModuleType:
    scripts_dir = str(find_scripts_dir())
    if sys.path[:1] != [scripts_dir]:
        if scripts_dir in sys.path:
            sys.path.remove(scripts_dir)
        sys.path.insert(0, scripts_dir)
    return importlib.import_module("gate")


def main(argv: Sequence[str] | None = None) -> int:
    """Invoke the PhysGate CLI engine (`gate.main()`), fast-pathing `mcp` to the stdio MCP server."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "mcp":
        from physgate.mcp_server import main as mcp_main  # noqa: PLC0415

        return int(mcp_main(args[1:]))
    gate = _load_gate_module()
    if argv is None:
        return int(gate.main())
    prev_argv = sys.argv
    sys.argv = ["physgate", *argv]
    try:
        return int(gate.main())
    finally:
        sys.argv = prev_argv


if __name__ == "__main__":
    raise SystemExit(main())
