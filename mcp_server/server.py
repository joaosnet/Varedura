"""
Varedura MCP Server

Exposes Varedura tools to AI agents over the Model Context Protocol: Docker cleanup,
disk space (internal drives, WizTree folder sizes, BleachBit cleanup), port scanning
and logs, using the same logic as the TUI.

Answers are compact JSON (no indentation, short keys, bounded lists) so each call
costs the agent few tokens.

Usage:
    uv run python -m mcp_server          # stdio transport (default)
"""

from collections.abc import Sequence
import json
import shlex
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from rich.console import Console
from docker_cleaner.core import WSLDockerCleaner
from varedura import disk_tools

mcp = FastMCP(
    "Varedura",
    version="1.1.0",
    description="Docker cleanup, disk space, port scanning and logs",
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _j(data: Any) -> str:
    """Compact JSON: the agent pays for every character it reads."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)


def _run_cmd(command: Sequence[str] | str, timeout: int = 120) -> dict[str, Any]:
    """Run a command without a shell and return structured result."""
    cmd = shlex.split(command) if isinstance(command, str) else list(command)
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            shell=False,
            timeout=timeout,
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": f"Timeout after {timeout}s"}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}


def _is_docker_running() -> bool:
    """Check whether Docker daemon is reachable."""
    r = _run_cmd(["docker", "ps"], timeout=15)
    return r["returncode"] == 0


def _confirmation_required(tool: str, actions: list[str]) -> str:
    """A destructive tool called without confirmation: nothing ran.

    The calling agent MUST surface these actions to the human user (or act within an
    explicit standing authorization) before calling again with ``confirmed=True``.
    """
    return _j(
        {
            "executed": False,
            "requires_confirmation": True,
            "tool": tool,
            "destructive": True,
            "actions": actions,
            "message": "Not executed. Get the user's explicit approval, then call again with confirmed=true.",
        }
    )


def _dry_run_preview(tool: str, actions: list[str], extra: dict[str, Any] | None = None) -> str:
    """Response returned for a dry run: lists impact without executing anything."""
    payload: dict[str, Any] = {
        "executed": False,
        "dry_run": True,
        "tool": tool,
        "destructive": True,
        "actions": actions,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    if extra:
        payload.update(extra)
    return _j(payload)


# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------

@mcp.tool()
def docker_status() -> str:
    """Docker disk usage (`docker system df`) and running containers."""
    if not _is_docker_running():
        return _j({"error": "Docker is not running"})

    df = _run_cmd(["docker", "system", "df"])
    ps = _run_cmd(["docker", "ps", "--format", "{{.ID}}  {{.Image}}  {{.Status}}  {{.Names}}"])

    return _j(
        {
            "disk_usage": df["stdout"],
            "running_containers": ps["stdout"] or "No running containers",
        }
    )


_QUICK_CLEANUP_ACTIONS = [
    "Remove all stopped containers",
    "Remove unused (dangling) images",
    "Remove unused volumes",
    "Remove unused networks",
    "Prune build cache",
]


@mcp.tool()
def docker_quick_cleanup(confirmed: bool = False, dry_run: bool = False) -> str:
    """DESTRUCTIVE: prune stopped containers, unused images, volumes, networks and build cache
    (running containers are kept). Runs only with confirmed=true after the user's approval;
    dry_run=true previews with current usage."""
    if dry_run:
        usage = _run_cmd(["docker", "system", "df"])["stdout"] if _is_docker_running() else None
        return _dry_run_preview(
            "docker_quick_cleanup",
            _QUICK_CLEANUP_ACTIONS,
            {"current_disk_usage": usage or "Docker is not running"},
        )

    if not confirmed:
        return _confirmation_required("docker_quick_cleanup", _QUICK_CLEANUP_ACTIONS)

    if not _is_docker_running():
        return _j({"executed": False, "success": False, "error": "Docker is not running"})

    cleaner = WSLDockerCleaner()
    if hasattr(cleaner, "console"):
        cleaner.console = Console(stderr=True)
    try:
        success = cleaner.docker_cleanup(
            steps=("containers", "images", "volumes", "networks", "system", "builder")
        )
        return _j(
            {
                "executed": True,
                "success": success,
                "running_containers_preserved": True,
                "steps": [result.to_dict() for result in cleaner.last_cleanup_results],
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            }
        )
    finally:
        if hasattr(cleaner, "close"):
            cleaner.close()


_FULL_CLEANUP_ACTIONS = [
    *_QUICK_CLEANUP_ACTIONS,
    "Stop Docker Desktop and shut down WSL",
    "Compact VHDX disk files (Windows, requires administrator privileges)",
]


@mcp.tool()
def docker_full_cleanup(confirmed: bool = False, dry_run: bool = False) -> str:
    """DESTRUCTIVE, needs admin on Windows: quick cleanup, then stop Docker/WSL and compact
    the VHDX files (Linux/macOS: restart Docker). Runs only with confirmed=true after the
    user's approval; dry_run=true previews."""
    if dry_run:
        return _dry_run_preview("docker_full_cleanup", _FULL_CLEANUP_ACTIONS)

    if not confirmed:
        return _confirmation_required("docker_full_cleanup", _FULL_CLEANUP_ACTIONS)

    if not _is_docker_running():
        return _j({"executed": False, "success": False, "error": "Docker is not running"})

    cleaner = WSLDockerCleaner()
    if hasattr(cleaner, "console"):
        cleaner.console = Console(stderr=True)
    try:
        quick_success = cleaner.docker_cleanup(
            steps=("containers", "images", "volumes", "networks", "system", "builder")
        )
        quick_steps = [result.to_dict() for result in cleaner.last_cleanup_results]
        stop_success = cleaner.stop_docker_wsl()
        compact_success = cleaner.compact_vhdx_files()

        return _j(
            {
                "executed": True,
                "success": quick_success and stop_success and compact_success,
                "running_containers_preserved": True,
                "quick_cleanup": {"success": quick_success, "steps": quick_steps},
                "docker_wsl_shutdown": {"success": stop_success},
                "vhdx_compaction": {
                    "success": compact_success,
                    "steps": [result.to_dict() for result in cleaner.last_compaction_results],
                },
                "timestamp": datetime.now().isoformat(timespec="seconds"),
            }
        )
    finally:
        if hasattr(cleaner, "close"):
            cleaner.close()


# ---------------------------------------------------------------------------
# Disk space (internal drives only; USB drives are left out)
# ---------------------------------------------------------------------------

@mcp.tool()
def disk_overview() -> str:
    """Internal drives with size, free GB and free %. External (USB) drives are excluded."""
    return _j({"drives": disk_tools.internal_drives()})


@mcp.tool()
def disk_top(path: str = "C:\\", top: int = 15, refresh: bool = False) -> str:
    """Largest subfolders of `path` (allocated GB, file count), from a WizTree scan of its
    drive. The scan (~2 min) is cached for 60 min, so drilling down is instant; pass
    refresh=true after a cleanup."""
    top = min(max(1, top), 50)
    try:
        csv_path, age = disk_tools.scan_drive(path, max_age_min=0 if refresh else 60)
    except (FileNotFoundError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        return _j({"error": str(e)})
    folders = disk_tools.load_scan(csv_path)
    current = disk_tools.find_folder(folders, path)
    rows = disk_tools.children(folders, path, top)
    return _j(
        {
            "path": path,
            "gb": round(current.size / disk_tools.GB, 2) if current else None,
            "scan_age_min": round(age),
            "cols": ["path", "gb", "files"],
            "top": [[f.path, round(f.size / disk_tools.GB, 2), f.files] for f in rows],
        }
    )


@mcp.tool()
def disk_cleanup(
    cleaners: list[str] | None = None,
    clean: bool = False,
    confirmed: bool = False,
    allow_extra: bool = False,
    temp_days: int = 7,
) -> str:
    """Cleanup with BleachBit plus old temp files. Default: preview only (bytes and files it
    would free) for the safe list: logs, thumbnails, browser/app caches, crash reports, and
    temp files untouched for `temp_days` days (0 skips them; recent ones are never deleted).
    Cookies, passwords, history and sessions are always refused. clean=true deletes and
    needs confirmed=true; cleaners outside the safe list need allow_extra=true."""
    exe = disk_tools.find_bleachbit()
    available = disk_tools.list_cleaners(exe) if exe else set()
    accepted, rejected = disk_tools.check_cleaners(cleaners, available, allow_extra) if exe else ([], [])
    if not exe:
        rejected = ["BleachBit not found (install: winget install BleachBit.BleachBit)"]
    use_temp = temp_days > 0 and cleaners is None
    if not accepted and not use_temp:
        return _j({"executed": False, "rejected": rejected})
    if clean and not confirmed:
        actions = [f"BleachBit --clean {name}" for name in accepted]
        if use_temp:
            actions.append(f"Delete temp files not modified for {temp_days} days")
        return _confirmation_required("disk_cleanup", actions)

    parts = {}
    if accepted:
        parts["bleachbit"] = disk_tools.run_bleachbit(exe, accepted, clean=clean)
    if use_temp:
        parts["old_temp"] = disk_tools.clean_old_temp(temp_days, delete=clean)
    total = sum(part["bytes"] for part in parts.values())
    return _j(
        {
            "executed": clean,
            "mode": "clean" if clean else "preview",
            "gb": round(total / disk_tools.GB, 2),
            "cleaners": accepted,
            "rejected": rejected or None,
            **parts,
        }
    )


# ---------------------------------------------------------------------------
# Network and logs
# ---------------------------------------------------------------------------

@mcp.tool()
def port_scan(limit: int = 20) -> str:
    """Listening TCP/UDP ports (up to `limit` each) and top processes by connections."""
    limit = min(max(1, limit), 100)
    try:
        from monitor.port_scanner import run_full_scan

        state = run_full_scan()
        return _j(
            {
                "total_tcp": state.total_tcp,
                "total_udp": state.total_udp,
                "total_established": state.total_established,
                "last_scan_time": state.last_scan_time,
                "cols": ["port", "process", "address"],
                "listening_tcp": [[p.porta, p.processo, p.endereco] for p in state.listening_tcp[:limit]],
                "listening_udp": [[p.porta, p.processo, p.endereco] for p in state.listening_udp[:limit]],
                "top_connections": [
                    {"process": pc.nome, "connections": pc.conexoes, "ram_mb": round(pc.memoria_mb, 1)}
                    for pc in state.top_connections
                ],
            }
        )
    except Exception as e:
        return _j({"error": str(e)})


@mcp.tool()
def get_logs(lines: int = 50) -> str:
    """Last `lines` (1-500) of the newest Varedura log in logs/."""
    lines_count = min(max(1, lines), 500)
    logs_dir = Path("logs")
    if not logs_dir.exists():
        return _j({"message": "No logs directory found"})

    log_files = sorted(logs_dir.glob("*.log"), reverse=True)
    if not log_files:
        return _j({"message": "No log files found"})

    log_file = log_files[0]
    try:
        all_lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        recent = all_lines[-lines_count:]
        return _j(
            {
                "file": str(log_file),
                "total_lines": len(all_lines),
                "returned_lines": len(recent),
                "content": "\n".join(recent),
            }
        )
    except Exception as e:
        return _j({"error": str(e)})


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
