"""Disk space tools for agents: internal drives, WizTree folder sizes and BleachBit cleanup.

Pure helpers (parsing, filtering, cleaner policy) are separated from the code that runs
WizTree, BleachBit and PowerShell, so they can be tested without those programs.
"""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

GB = 1024**3

# --------------------------------------------------------------------------- drives

EXTERNAL_BUS_TYPES = {"USB", "SD", "MMC", "1394"}


def is_internal(bus_type: str | None) -> bool:
    """A drive on USB, SD/MMC or FireWire counts as external (removable storage)."""
    return (bus_type or "").upper() not in EXTERNAL_BUS_TYPES


def _windows_bus_types() -> dict[str, str]:
    script = (
        "Get-Partition | Where-Object DriveLetter | ForEach-Object {"
        " [pscustomobject]@{l=[string]$_.DriveLetter; b=[string](Get-Disk -Number $_.DiskNumber).BusType} }"
        " | ConvertTo-Json -Compress"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, text=True, timeout=30, shell=False,
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if not out:
        return {}
    data = json.loads(out)
    rows = data if isinstance(data, list) else [data]
    return {row["l"].upper(): row["b"] for row in rows if row.get("l")}


def internal_drives() -> list[dict]:
    """Internal drives with size and free space in GB; external (USB) drives are left out."""
    if sys.platform != "win32":
        usage = shutil.disk_usage("/")
        return [_drive_row("/", usage.total, usage.free, "internal")]
    rows = []
    for letter, bus in sorted(_windows_bus_types().items()):
        if not is_internal(bus):
            continue
        root = f"{letter}:\\"
        try:
            usage = shutil.disk_usage(root)
        except OSError:
            continue
        rows.append(_drive_row(letter, usage.total, usage.free, bus))
    return rows


def _drive_row(name: str, total: int, free: int, bus: str) -> dict:
    return {
        "drive": name,
        "bus": bus,
        "size_gb": round(total / GB, 1),
        "free_gb": round(free / GB, 1),
        "free_pct": round(100 * free / total) if total else 0,
    }


# --------------------------------------------------------------------------- WizTree

WIZTREE_CANDIDATES = (
    r"C:\Program Files\WizTree\WizTree64.exe",
    r"C:\Program Files\WizTree\WizTree.exe",
    r"C:\Program Files (x86)\WizTree\WizTree.exe",
)


def find_wiztree() -> str | None:
    found = shutil.which("WizTree64") or shutil.which("WizTree")
    if found:
        return found
    return next((p for p in WIZTREE_CANDIDATES if Path(p).is_file()), None)


@dataclass(frozen=True)
class Folder:
    path: str
    size: int  # allocated bytes (space actually used on disk)
    files: int
    modified: str


def parse_wiztree_csv(lines) -> list[Folder]:
    """Parse a WizTree export. The first line is a banner and the second a localized header,
    so columns are read by position: name, size, allocated, modified, attributes, files, folders."""
    rows = csv.reader(lines)
    folders = []
    for index, row in enumerate(rows):
        if index < 2 or len(row) < 6:
            continue
        try:
            folders.append(Folder(row[0], int(row[2] or row[1] or 0), int(row[5] or 0), row[3]))
        except ValueError:
            continue
    return folders


def _norm(path: str) -> str:
    path = path.replace("/", "\\")
    return path if path.endswith("\\") else path + "\\"


def children(folders: list[Folder], parent: str, top: int = 15) -> list[Folder]:
    """Immediate subfolders of [parent], largest first."""
    base = _norm(parent).lower()
    depth = base.count("\\")
    kids = [
        f for f in folders
        if f.path.lower().startswith(base) and f.path.lower() != base and _norm(f.path).count("\\") == depth + 1
    ]
    return sorted(kids, key=lambda f: f.size, reverse=True)[:top]


def find_folder(folders: list[Folder], path: str) -> Folder | None:
    target = _norm(path).lower()
    return next((f for f in folders if _norm(f.path).lower() == target), None)


def cache_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".cache")
    path = Path(base) / "varedura" / "disk"
    path.mkdir(parents=True, exist_ok=True)
    return path


def scan_drive(drive: str, max_age_min: int = 60, max_depth: int = 6) -> tuple[Path, float]:
    """Export the folder sizes of [drive] with WizTree, reusing a recent export.
    Returns the CSV path and its age in minutes."""
    letter = drive.strip().rstrip(":\\/")[:1].upper()
    out = cache_dir() / f"wiztree-{letter}.csv"
    if out.is_file():
        age = (time.time() - out.stat().st_mtime) / 60
        if age <= max_age_min:
            return out, age
    exe = find_wiztree()
    if not exe:
        raise FileNotFoundError("WizTree not found (install: winget install AntibodySoftware.WizTree)")
    tmp = out.with_suffix(".tmp.csv")
    tmp.unlink(missing_ok=True)
    subprocess.run(
        [exe, f"{letter}:\\", f"/export={tmp}", "/admin=0", "/exportfiles=0",
         "/exportfolders=1", f"/exportmaxdepth={max_depth}"],
        capture_output=True, timeout=900, shell=False,
    )
    if not tmp.is_file():
        raise RuntimeError("WizTree did not produce an export")
    tmp.replace(out)
    return out, 0.0


def load_scan(csv_path: Path) -> list[Folder]:
    with open(csv_path, encoding="utf-8-sig", errors="replace", newline="") as handle:
        return parse_wiztree_csv(handle)


# --------------------------------------------------------------------------- BleachBit

BLEACHBIT_CANDIDATES = (
    str(Path(os.environ.get("LOCALAPPDATA", "")) / "BleachBit" / "bleachbit_console.exe"),
    r"C:\Program Files\BleachBit\bleachbit_console.exe",
    r"C:\Program Files (x86)\BleachBit\bleachbit_console.exe",
)

# Caches, temporary files and crash reports: everything here is rebuilt by the programs
# themselves, and no cookie, password, history, session or user file is touched.
SAFE_CLEANERS = (
    # "system.tmp" is left out on purpose: it empties %TEMP% including files that running
    # programs (and agents) are using right now. Old temp files go through clean_old_temp().
    "system.logs",
    "windows_explorer.thumbnails",
    "google_chrome.cache",
    "google_chrome.crash_reports",
    "microsoft_edge.cache",
    "microsoft_edge.crash_reports",
    "brave.cache",
    "firefox.cache",
    "firefox.crash_reports",
    "vscode.cache",
    "vscode.crash_reports",
    "discord.cache",
    "slack.cache",
    "java.cache",
    "adobe_reader.cache",
    "adobe_reader.tmp",
    "quick_wins.npm_cache",
)

# Never allowed through the agent tool: personal data, slow whole-disk wipes or memory dumps.
FORBIDDEN = re.compile(
    r"cookie|password|history|session|form|sync|site_data|site_preferences|search_engines"
    r"|empty_space|memory_dump|custom|clipboard|chat_logs|recent|mru|backup|deepscan\.(venv|node_modules|backup)",
    re.IGNORECASE,
)


def temp_dirs() -> list[Path]:
    dirs = [Path(os.environ.get("TEMP") or os.environ.get("TMPDIR") or "/tmp")]
    if sys.platform == "win32":
        dirs.append(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "Temp")
    return [d for d in dict.fromkeys(dirs) if d.is_dir()]


def clean_old_temp(days: int = 7, delete: bool = False, roots: list[Path] | None = None) -> dict:
    """Files in the temp folders not modified for [days] days. Recent files, which a running
    program may still use, are never touched. With delete=False it only measures."""
    cutoff = time.time() - days * 86400
    size = files = 0
    for root in roots if roots is not None else temp_dirs():
        for dirpath, dirnames, filenames in os.walk(root, topdown=False, onerror=lambda e: None):
            for name in filenames:
                path = Path(dirpath, name)
                try:
                    stat = path.stat()
                    if stat.st_mtime >= cutoff:
                        continue
                    if delete:
                        path.unlink()
                    size += stat.st_size
                    files += 1
                except OSError:
                    continue  # locked or no permission: leave it
    # Folders are kept: an empty folder costs nothing and may belong to a running program.
    return {"bytes": size, "gb": round(size / GB, 2), "files": files}


def find_bleachbit() -> str | None:
    found = shutil.which("bleachbit_console")
    if found:
        return found
    return next((p for p in BLEACHBIT_CANDIDATES if Path(p).is_file()), None)


def check_cleaners(requested: list[str] | None, available: set[str], allow_extra: bool) -> tuple[list[str], list[str]]:
    """Split the requested cleaners into (accepted, rejected with reason).
    Without a request, the safe list (as far as installed) is used."""
    wanted = requested or [c for c in SAFE_CLEANERS if c in available]
    accepted, rejected = [], []
    for name in dict.fromkeys(wanted):
        if FORBIDDEN.search(name):
            rejected.append(f"{name}: personal data or risky")
        elif available and name not in available:
            rejected.append(f"{name}: unknown cleaner")
        elif name not in SAFE_CLEANERS and not allow_extra:
            rejected.append(f"{name}: not in the safe list (pass allow_extra)")
        else:
            accepted.append(name)
    return accepted, rejected


_SIZE = re.compile(r"([\d.,]+)\s*([KMGT]?i?B)\b", re.IGNORECASE)
_UNITS = {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12, "KIB": 1024, "MIB": 1024**2, "GIB": GB, "TIB": 1024**4}


def parse_size(text: str) -> int | None:
    match = _SIZE.search(text)
    if not match:
        return None
    number = float(match.group(1).replace(",", "."))
    return round(number * _UNITS.get(match.group(2).upper(), 1))


def parse_bleachbit_summary(output: str) -> dict:
    """Read the last summary lines of BleachBit (any language): bytes and number of files.
    The bytes line is the summary line holding a size; the files line holds only a count."""
    tail = [line for line in output.strip().splitlines()[-6:] if ":" in line]
    size = files = None
    for line in tail:
        label, _, value = line.rpartition(":")
        value = value.strip()
        if size is None and _SIZE.fullmatch(value):
            size = parse_size(value)
        elif files is None and value.isdigit():
            files = int(value)
    return {"bytes": size or 0, "gb": round((size or 0) / GB, 2), "files": files or 0}


def list_cleaners(exe: str) -> set[str]:
    out = subprocess.run([exe, "--list-cleaners"], capture_output=True, text=True,
                         timeout=120, shell=False, errors="replace").stdout
    return {line.strip() for line in out.splitlines() if "." in line}


def run_bleachbit(exe: str, cleaners: list[str], clean: bool) -> dict:
    mode = "--clean" if clean else "--preview"
    started = time.time()
    result = subprocess.run([exe, mode, *cleaners], capture_output=True, text=True,
                            timeout=1800, shell=False, errors="replace")
    summary = parse_bleachbit_summary(result.stdout)
    summary["seconds"] = round(time.time() - started)
    if result.returncode != 0:
        lines = (result.stderr or result.stdout).strip().splitlines()
        summary["error"] = lines[-1] if lines else f"exit code {result.returncode}"
    return summary
