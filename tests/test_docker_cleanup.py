import asyncio
import base64
import io
import json
import os
import re
import subprocess
import sys
import types

import pytest
from rich.console import Console

import cli.admin_tasks as admin_tasks
import cli.quick_cleanup as quick
import docker_cleaner.core as core
import mcp_server.server as mcp_server
from docker_cleaner.core import CleanupStepResult, WSLDockerCleaner


def test_docker_cleanup_preserves_running_containers(monkeypatch):
    cleaner = WSLDockerCleaner()
    commands = []

    monkeypatch.setattr(cleaner, "is_docker_running", lambda: True)
    monkeypatch.setattr(cleaner, "log", lambda *_args, **_kwargs: None)

    def fake_run_command(command: str, capture_output=True, shell=True):
        commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="Total reclaimed space: 0B", stderr="")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)

    assert cleaner.docker_cleanup() is True
    assert "docker ps -q" not in commands
    assert not any(command.startswith("docker stop ") for command in commands)
    assert commands == [
        "docker container prune -f",
        "docker image prune -af",
        "docker volume prune -f",
        "docker network prune -f",
        "docker system prune -af --volumes",
        "docker builder prune -af",
    ]


def test_container_step_only_prunes_stopped_containers(monkeypatch):
    cleaner = WSLDockerCleaner()
    commands = []

    monkeypatch.setattr(cleaner, "is_docker_running", lambda: True)
    monkeypatch.setattr(cleaner, "log", lambda *_args, **_kwargs: None)

    def fake_run_command(command: str, capture_output=True, shell=True):
        commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="Total reclaimed space: 0B", stderr="")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)

    assert cleaner.docker_cleanup(prune_only="containers") is True
    assert commands == ["docker container prune -f"]


def test_image_step_does_not_stop_containers_before_prune(monkeypatch):
    cleaner = WSLDockerCleaner()
    commands = []

    monkeypatch.setattr(cleaner, "is_docker_running", lambda: True)
    monkeypatch.setattr(cleaner, "log", lambda *_args, **_kwargs: None)

    def fake_run_command(command: str, capture_output=True, shell=True):
        commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="Total reclaimed space: 0B", stderr="")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)

    assert cleaner.docker_cleanup(prune_only="images") is True
    assert commands == ["docker image prune -af"]


def test_windows_elevated_command_uses_temp_files_not_start_process_redirects(monkeypatch):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    temp_paths = iter(["C:\\tmp\\out.txt", "C:\\tmp\\err.txt", "C:\\tmp\\code.txt"])
    monkeypatch.setattr(core, "_temp_file_path", lambda suffix: next(temp_paths))

    command = WSLDockerCleaner()._build_windows_elevated_command("diskpart.exe /s C:\\tmp\\compact.txt")
    encoded = command.rsplit(" ", 1)[1]
    parent_script = base64.b64decode(encoded).decode("utf-16le")

    assert "-Verb RunAs" in parent_script
    assert "RedirectStandardOutput" not in parent_script
    assert "RedirectStandardError" not in parent_script
    assert "C:\\tmp\\out.txt" in parent_script
    assert "C:\\tmp\\err.txt" in parent_script
    assert "C:\\tmp\\code.txt" in parent_script


def test_powershell_clixml_progress_is_removed_from_stderr():
    clixml = """#< CLIXML
<Objs Version="1.1.0.1" xmlns="http://schemas.microsoft.com/powershell/2004/04"><Obj S="progress"><MS><PR N="Record"><AV>Preparando módulos para primeiro uso.</AV></PR></MS></Obj></Objs>
"""

    assert core._strip_powershell_clixml(clixml) == ""


def test_stop_docker_wsl_uses_elevated_batch_without_process_errors(monkeypatch):
    monkeypatch.setattr(core, "IS_WINDOWS", True)

    cleaner = WSLDockerCleaner()
    captured_commands = []
    log_messages = []

    monkeypatch.setattr(cleaner, "is_admin", lambda: False)
    monkeypatch.setattr(
        cleaner,
        "log",
        lambda message, level="INFO": log_messages.append((level, message)),
    )
    monkeypatch.setattr(core.time, "sleep", lambda *_args, **_kwargs: None)

    def fake_run_elevated_command(command: str, stream_callback=None):
        captured_commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cleaner, "run_elevated_command", fake_run_elevated_command)

    assert cleaner.stop_docker_wsl() is True
    assert len(captured_commands) == 1

    command = captured_commands[0]
    assert 'taskkill /F /IM "Docker Desktop.exe" /T 2>$null' in command
    assert 'taskkill /F /IM "Docker.exe" /T 2>$null' in command
    assert command.endswith("wsl --shutdown")
    assert not any(level == "ERROR" for level, _message in log_messages)


def test_configure_wsl_sparse_elevates_manage_commands(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)

    cleaner = WSLDockerCleaner()
    captured_commands = []
    log_messages = []

    monkeypatch.setattr(cleaner, "is_admin", lambda: False)
    monkeypatch.setattr(
        cleaner,
        "log",
        lambda message, level="INFO": log_messages.append((level, message)),
    )

    monkeypatch.setattr(
        core.os.path,
        "expanduser",
        lambda path: str(tmp_path / ".wslconfig") if path == "~/.wslconfig" else path,
    )
    (tmp_path / ".wslconfig").write_text("[wsl2]\nmemory=8GB\nprocessors=6\n", encoding="utf-8")

    def fake_run_command(command: str, capture_output=True, shell=True):
        assert command == "wsl -l -v"
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="docker-desktop\n docker-desktop-data\n", stderr="")

    def fake_run_elevated_command(command: str, stream_callback=None):
        captured_commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)
    monkeypatch.setattr(cleaner, "run_elevated_command", fake_run_elevated_command)

    assert cleaner.configure_wsl_sparse() is True
    assert len(captured_commands) == 1

    command = captured_commands[0]
    assert 'wsl --manage "docker-desktop" --set-sparse true' in command
    assert 'wsl --manage "docker-desktop-data" --set-sparse true' in command
    wslconfig = (tmp_path / ".wslconfig").read_text(encoding="utf-8")
    assert "memory=8GB" in wslconfig
    assert "processors=6" in wslconfig
    assert "sparseVhd=true" in wslconfig
    assert not any(level == "ERROR" for level, _message in log_messages)


def test_configure_wsl_sparse_skips_missing_docker_distros_and_keeps_config(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)

    cleaner = WSLDockerCleaner()
    captured_commands = []
    log_messages = []

    monkeypatch.setattr(
        cleaner,
        "log",
        lambda message, level="INFO": log_messages.append((level, message)),
    )
    monkeypatch.setattr(
        core.os.path,
        "expanduser",
        lambda path: str(tmp_path / ".wslconfig") if path == "~/.wslconfig" else path,
    )

    def fake_run_command(command: str, capture_output=True, shell=True):
        assert command == "wsl -l -v"
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="Ubuntu\n", stderr="")

    def fake_run_elevated_command(command: str, stream_callback=None):
        captured_commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=1, stdout="", stderr="should not run")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)
    monkeypatch.setattr(cleaner, "run_elevated_command", fake_run_elevated_command)

    assert cleaner.configure_wsl_sparse() is True
    assert captured_commands == []
    assert "sparseVhd=true" in (tmp_path / ".wslconfig").read_text(encoding="utf-8")
    assert not any(level == "ERROR" for level, _message in log_messages)


def test_configure_wsl_sparse_warns_but_does_not_fail_when_manage_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)

    cleaner = WSLDockerCleaner()
    log_messages = []

    monkeypatch.setattr(cleaner, "is_admin", lambda: False)
    monkeypatch.setattr(
        cleaner,
        "log",
        lambda message, level="INFO": log_messages.append((level, message)),
    )
    monkeypatch.setattr(
        core.os.path,
        "expanduser",
        lambda path: str(tmp_path / ".wslconfig") if path == "~/.wslconfig" else path,
    )

    def fake_run_command(command: str, capture_output=True, shell=True):
        assert command == "wsl -l -v"
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="docker-desktop\n", stderr="")

    def fake_run_elevated_command(command: str, stream_callback=None):
        return subprocess.CompletedProcess(args=command, returncode=1, stdout="", stderr="set-sparse unsupported")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)
    monkeypatch.setattr(cleaner, "run_elevated_command", fake_run_elevated_command)

    assert cleaner.configure_wsl_sparse() is True
    assert "sparseVhd=true" in (tmp_path / ".wslconfig").read_text(encoding="utf-8")
    assert any(level == "WARNING" and "set-sparse unsupported" in message for level, message in log_messages)


def test_compact_vhdx_files_requests_elevation_and_falls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    monkeypatch.setenv("TEMP", str(tmp_path))

    cleaner = WSLDockerCleaner()
    captured_commands = []
    diskpart_scripts = []
    log_messages = []
    vhdx_path = tmp_path / "ext4.vhdx"
    vhdx_path.write_bytes(b"placeholder")

    monkeypatch.setattr(cleaner, "is_admin", lambda: False)
    monkeypatch.setattr(
        cleaner,
        "log",
        lambda message, level="INFO": log_messages.append((level, message)),
    )
    monkeypatch.setattr(cleaner, "_get_all_vhdx_paths", lambda: [str(vhdx_path)])
    monkeypatch.setattr(cleaner, "_diskpart_exe", lambda: r"C:\Windows\System32\diskpart.exe")
    monkeypatch.setattr(core.time, "sleep", lambda *_args, **_kwargs: None)

    def fake_run_command(command: str, capture_output=True, shell=True):
        if command == "wsl -l -v":
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")
        if command == "wsl --shutdown":
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")
        if command.startswith("wsl -d ") and "-- echo ok" in command:
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="ok", stderr="")
        if "Get-Command Optimize-VHD" in command:
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="Optimize-VHD\n", stderr="")
        raise AssertionError(command)

    def fake_run_elevated_command(command: str, stream_callback=None):
        captured_commands.append(command)
        if len(captured_commands) == 1:
            script_path = re.search(r'/s "([^"]+)"', command).group(1)
            diskpart_scripts.append((tmp_path / script_path).read_text(encoding="utf-8") if not re.match(r"^[A-Za-z]:", script_path) else open(script_path, encoding="utf-8").read())
            return subprocess.CompletedProcess(args=command, returncode=1, stdout="", stderr="diskpart failed")
        return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)
    monkeypatch.setattr(cleaner, "run_elevated_command", fake_run_elevated_command)

    assert cleaner.compact_vhdx_files() is True
    assert len(captured_commands) == 2
    assert captured_commands[0].startswith('& "C:\\Windows\\System32\\diskpart.exe" /s ')
    assert f'select vdisk file="{vhdx_path}"' in diskpart_scripts[0]
    assert "attach vdisk readonly" in diskpart_scripts[0]
    assert "compact vdisk" in diskpart_scripts[0]
    assert "detach vdisk" in diskpart_scripts[0]
    assert "Optimize-VHD -Path" in captured_commands[1]
    assert not any(level == "ERROR" for level, _message in log_messages)


def test_compact_vhdx_reports_failure_when_diskpart_fails_without_optimize_vhd(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    monkeypatch.setenv("TEMP", str(tmp_path))

    cleaner = WSLDockerCleaner()
    captured_commands = []
    log_messages = []
    vhdx_path = tmp_path / "ext4.vhdx"
    vhdx_path.write_bytes(b"placeholder")

    monkeypatch.setattr(cleaner, "is_admin", lambda: False)
    monkeypatch.setattr(
        cleaner,
        "log",
        lambda message, level="INFO": log_messages.append((level, message)),
    )
    monkeypatch.setattr(cleaner, "_get_all_vhdx_paths", lambda: [str(vhdx_path)])
    monkeypatch.setattr(cleaner, "_diskpart_exe", lambda: r"C:\Windows\System32\diskpart.exe")
    monkeypatch.setattr(core.time, "sleep", lambda *_args, **_kwargs: None)

    def fake_run_command(command: str, capture_output=True, shell=True):
        if command == "wsl -l -v":
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")
        if command == "wsl --shutdown":
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")
        if command.startswith("wsl -d ") and "-- echo ok" in command:
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="ok", stderr="")
        if "Get-Command Optimize-VHD" in command:
            return subprocess.CompletedProcess(args=command, returncode=0, stdout="", stderr="")
        raise AssertionError(command)

    def fake_run_elevated_command(command: str, stream_callback=None):
        captured_commands.append(command)
        return subprocess.CompletedProcess(args=command, returncode=1, stdout="", stderr="diskpart failed")

    monkeypatch.setattr(cleaner, "run_command", fake_run_command)
    monkeypatch.setattr(cleaner, "run_elevated_command", fake_run_elevated_command)

    assert cleaner.compact_vhdx_files() is False
    assert len(captured_commands) == 1
    assert any(level == "ERROR" and "Optimize-VHD" in message for level, message in log_messages)


def test_quick_cleanup_reuses_central_cleaner(monkeypatch):
    calls = []

    class FakeCleaner:
        def __init__(self, console=None):
            self.console = console

        def docker_cleanup(self, steps=None):
            calls.append(("docker_cleanup", steps))
            return True

        def stop_docker_wsl(self):
            calls.append(("stop_docker_wsl", None))
            return True

        def compact_vhdx_files(self):
            calls.append(("compact_vhdx_files", None))
            return True

    monkeypatch.setattr(quick, "WSLDockerCleaner", FakeCleaner)

    assert quick.quick_cleanup(Console(file=io.StringIO())) is True
    assert calls == [
        ("docker_cleanup", ("containers", "images", "volumes", "networks", "system", "builder")),
        ("stop_docker_wsl", None),
        ("compact_vhdx_files", None),
    ]


def test_mcp_quick_cleanup_reuses_central_cleaner(monkeypatch):
    calls = []

    class FakeCleaner:
        def __init__(self):
            self.last_cleanup_results = [
                CleanupStepResult(
                    step="containers",
                    success=True,
                    command="docker container prune -f",
                    returncode=0,
                )
            ]

        def docker_cleanup(self, steps=None):
            calls.append(steps)
            self.steps = steps
            return True

    monkeypatch.setattr(mcp_server, "WSLDockerCleaner", FakeCleaner)
    monkeypatch.setattr(mcp_server, "_is_docker_running", lambda: True)

    payload = json.loads(mcp_server.docker_quick_cleanup(confirmed=True))

    assert payload["executed"] is True
    assert payload["success"] is True
    assert payload["running_containers_preserved"] is True
    assert payload["steps"][0]["command"] == "docker container prune -f"
    assert calls == [("containers", "images", "volumes", "networks", "system", "builder")]


def test_mcp_quick_cleanup_requires_confirmation(monkeypatch):
    """The destructive tool must not run without explicit confirmation."""
    calls = []

    class FakeCleaner:
        def __init__(self):
            self.last_cleanup_results = []

        def docker_cleanup(self, steps=None):
            calls.append(steps)
            return True

    monkeypatch.setattr(mcp_server, "WSLDockerCleaner", FakeCleaner)
    monkeypatch.setattr(mcp_server, "_is_docker_running", lambda: True)

    # Default call: no confirmation -> nothing executed.
    payload = json.loads(mcp_server.docker_quick_cleanup())
    assert payload["executed"] is False
    assert payload["requires_confirmation"] is True
    assert calls == []

    # Dry run: preview only -> still nothing executed.
    preview = json.loads(mcp_server.docker_quick_cleanup(dry_run=True))
    assert preview["executed"] is False
    assert preview["dry_run"] is True
    assert calls == []


def test_mcp_full_cleanup_requires_confirmation(monkeypatch):
    """Full cleanup is destructive + admin and must gate on confirmation."""
    monkeypatch.setattr(
        mcp_server, "WSLDockerCleaner", lambda: pytest.fail("must not instantiate cleaner")
    )

    payload = json.loads(mcp_server.docker_full_cleanup())
    assert payload["executed"] is False
    assert payload["requires_confirmation"] is True
    # VHDX compaction must appear in the disclosed action list.
    assert any("VHDX" in action or "Compact" in action for action in payload["actions"])


def test_parse_wsl_distros_drops_shell_metacharacters():
    """Distro names are interpolated into shell=True commands, so any name with
    shell metacharacters must be rejected (command-injection hardening)."""
    cleaner = WSLDockerCleaner()
    output = "\n".join(
        [
            "  NAME              STATE   VERSION",
            "* docker-desktop    Running 2",
            "  docker-desktop-data Running 2",
            "  evil`touch pwned`   Running 2",
            "  bad;rm -rf /        Running 2",
            "  $(whoami)           Running 2",
        ]
    )

    distros = cleaner._parse_wsl_distros(output)

    assert "docker-desktop" in distros
    assert "docker-desktop-data" in distros
    assert all(
        token not in distros
        for token in ("evil`touch", "bad;rm", "$(whoami)", "evil`touch pwned`")
    )
    assert all(re.match(r"^[A-Za-z0-9._-]+$", name) for name in distros)


@pytest.mark.skipif(
    sys.platform != "win32",
    reason="Exercises Windows %VAR% expansion and the WSL2 VHDX disk layout "
    "(os.path.expandvars only expands %VAR% on Windows)",
)
def test_get_docker_vhdx_paths_discovers_disk_layout(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)

    profile_root = tmp_path / "Users" / "fulano"
    localappdata_root = profile_root / "AppData" / "Local"
    docker_wsl_root = localappdata_root / "Docker" / "wsl"
    (docker_wsl_root / "data").mkdir(parents=True)
    (docker_wsl_root / "disk").mkdir(parents=True)

    docker_data_path = docker_wsl_root / "disk" / "docker_data.vhdx"
    ext4_path = docker_wsl_root / "data" / "ext4.vhdx"
    docker_data_path.write_bytes(b"docker-data")
    ext4_path.write_bytes(b"ext4-data")

    monkeypatch.setenv("LOCALAPPDATA", str(localappdata_root))
    monkeypatch.setenv("USERPROFILE", str(profile_root))

    paths = core.get_docker_vhdx_paths()

    assert paths == [str(docker_data_path), str(ext4_path)]


def test_cleanup_temp_files_never_touches_docker_config_or_containers(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", False)
    fake_tmp = tmp_path / "sys_tmp"
    fake_tmp.mkdir()
    (fake_tmp / "junk.tmp").write_text("x", encoding="utf-8")

    fake_home_docker = tmp_path / "home" / ".docker"
    fake_home_docker.mkdir(parents=True)
    config_file = fake_home_docker / "config.json"
    config_file.write_text('{"auths":{}}', encoding="utf-8")

    monkeypatch.setattr(core.tempfile, "gettempdir", lambda: str(fake_tmp))
    monkeypatch.setattr(
        core.os.path,
        "expanduser",
        lambda p: str(fake_home_docker) if p == "~/.docker" else p,
    )

    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)

    paths = cleaner._get_temp_paths()
    assert str(fake_home_docker) not in paths
    assert "/var/lib/docker/containers" not in paths

    assert cleaner.cleanup_temp_files() is True
    assert config_file.exists()
    assert not (fake_tmp / "junk.tmp").exists()


def test_cleanup_temp_files_async_uses_to_thread_and_returns_true_when_clean(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", False)
    empty_tmp = tmp_path / "empty_tmp"
    empty_tmp.mkdir()

    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "_get_temp_paths", lambda: [str(empty_tmp)])

    to_thread_calls = []
    real_to_thread = asyncio.to_thread

    async def spy_to_thread(func, *args, **kwargs):
        to_thread_calls.append(getattr(func, "__name__", repr(func)))
        return await real_to_thread(func, *args, **kwargs)

    monkeypatch.setattr(core.asyncio, "to_thread", spy_to_thread)

    result = asyncio.run(cleaner.cleanup_temp_files_async())
    assert result is True
    assert "_clean_temp_directory" in to_thread_calls


def test_compact_vhdx_skips_recreate_unless_opted_in_and_tracks_partial_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    vhdx1 = tmp_path / "disk1.vhdx"
    vhdx2 = tmp_path / "disk2.vhdx"
    vhdx1.write_bytes(b"a")
    vhdx2.write_bytes(b"b")

    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "is_admin", lambda: True)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)
    monkeypatch.setattr(cleaner, "_get_all_vhdx_paths", lambda: [str(vhdx1), str(vhdx2)])
    monkeypatch.setattr(cleaner, "_ensure_wsl_distros_running", lambda: [])
    monkeypatch.setattr(cleaner, "_fstrim_wsl_distros", lambda: True)
    monkeypatch.setattr(cleaner, "_wait_for_vhdx_unlock", lambda *_a, **_kw: True)
    monkeypatch.setattr(cleaner, "_is_optimize_vhd_available", lambda: False)
    monkeypatch.setattr(core.time, "sleep", lambda *_a, **_kw: None)
    monkeypatch.setattr(cleaner, "run_command", lambda *_a, **_kw: subprocess.CompletedProcess("", 0, "", ""))

    recreate_calls = []
    monkeypatch.setattr(cleaner, "_recreate_vhdx", lambda p: recreate_calls.append(p) or True)

    # Return huge size_before (>2 GB) with 0 savings on disk1, failure on disk2
    sizes = {str(vhdx1): 3 * 1024**3, str(vhdx2): 3 * 1024**3}
    monkeypatch.setattr(core.os.path, "getsize", lambda p: sizes[p])

    call_idx = {"n": 0}

    def fake_elevated(cmd: str):
        call_idx["n"] += 1
        rc = 0 if call_idx["n"] == 1 else 1
        return subprocess.CompletedProcess(cmd, rc, "", "err" if rc else "")

    monkeypatch.setattr(cleaner, "run_elevated_command", fake_elevated)

    # Partial failure -> False, and no _recreate_vhdx without opt-in
    assert cleaner.compact_vhdx_files() is False
    assert recreate_calls == []

    # Opt-in recreate when disk1 succeeds with <10% savings
    call_idx["n"] = 0
    monkeypatch.setattr(cleaner, "_get_all_vhdx_paths", lambda: [str(vhdx1)])
    assert cleaner.compact_vhdx_files(allow_destructive_recreate=True) is True
    assert recreate_calls == [str(vhdx1)]


def test_compact_vhdx_async_skips_recreate_by_default_and_nonblocking(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    vhdx1 = tmp_path / "disk1.vhdx"
    vhdx2 = tmp_path / "disk2.vhdx"
    vhdx1.write_bytes(b"a")
    vhdx2.write_bytes(b"b")

    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "is_admin", lambda: True)
    monkeypatch.setattr(cleaner, "_get_all_vhdx_paths", lambda: [str(vhdx1), str(vhdx2)])

    async def noop_running(**_kw):
        return []

    async def ok_fstrim(**_kw):
        return True

    async def ok_unlock(*_a, **_kw):
        return True

    async def fake_sleep(*_a, **_kw):
        return None

    async def fake_run_cmd(*_a, **_kw):
        return subprocess.CompletedProcess("", 0, "", "")

    monkeypatch.setattr(cleaner, "_ensure_wsl_distros_running_async", noop_running)
    monkeypatch.setattr(cleaner, "_fstrim_wsl_distros_async", ok_fstrim)
    monkeypatch.setattr(cleaner, "_wait_for_vhdx_unlock_async", ok_unlock)
    monkeypatch.setattr(cleaner, "_is_optimize_vhd_available", lambda: False)
    monkeypatch.setattr(core.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(cleaner, "run_command_async", fake_run_cmd)

    recreate_async_calls = []

    async def fake_recreate_async(path, stream_callback=None):
        recreate_async_calls.append(path)
        return True

    monkeypatch.setattr(cleaner, "_recreate_vhdx_async", fake_recreate_async)
    monkeypatch.setattr(
        cleaner,
        "_recreate_vhdx",
        lambda *_a, **_kw: pytest.fail("sync _recreate_vhdx must not be called from async"),
    )

    monkeypatch.setattr(core.os.path, "getsize", lambda _p: 3 * 1024**3)
    call_idx = {"n": 0}

    async def fake_elevated_async(cmd: str, stream_callback=None):
        call_idx["n"] += 1
        rc = 0 if call_idx["n"] == 1 else 1
        return subprocess.CompletedProcess(cmd, rc, "", "err" if rc else "")

    monkeypatch.setattr(cleaner, "run_elevated_command_async", fake_elevated_async)

    assert asyncio.run(cleaner.compact_vhdx_files_async()) is False
    assert recreate_async_calls == []

    call_idx["n"] = 0
    monkeypatch.setattr(cleaner, "_get_all_vhdx_paths", lambda: [str(vhdx1)])
    assert asyncio.run(cleaner.compact_vhdx_files_async(allow_destructive_recreate=True)) is True
    assert recreate_async_calls == [str(vhdx1)]


def test_recreate_vhdx_handles_existing_bak_and_async_never_calls_blocking_sleep(monkeypatch, tmp_path):
    vhdx = tmp_path / "ext4.vhdx"
    vhdx.write_bytes(b"old-vhdx")
    existing_bak = tmp_path / "ext4.vhdx.bak"
    existing_bak.write_bytes(b"stale-bak")

    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)
    monkeypatch.setattr(core.time, "sleep", lambda *_a, **_kw: None)
    monkeypatch.setattr(cleaner, "run_command", lambda *_a, **_kw: subprocess.CompletedProcess("", 0, "", ""))

    def fake_popen(cmd, shell=False):
        vhdx.write_bytes(b"new")
        return types.SimpleNamespace(pid=1)

    monkeypatch.setattr(core.subprocess, "Popen", fake_popen)
    real_exists = os.path.exists
    monkeypatch.setattr(core.os.path, "exists", lambda p: True if "Docker Desktop.exe" in str(p) else real_exists(p))

    assert cleaner._recreate_vhdx(str(vhdx)) is True
    assert vhdx.read_bytes() == b"new"
    assert existing_bak.exists()  # stale .bak was not overwritten or crashed on

    # Async variant must not call blocking time.sleep
    async def fake_async_sleep(*_a, **_kw):
        return None

    async def fake_run_async(*_a, **_kw):
        return subprocess.CompletedProcess("", 0, "", "")

    monkeypatch.setattr(core.time, "sleep", lambda *_a, **_kw: pytest.fail("blocking time.sleep called"))
    monkeypatch.setattr(core.asyncio, "sleep", fake_async_sleep)
    monkeypatch.setattr(cleaner, "run_command_async", fake_run_async)

    assert asyncio.run(cleaner._recreate_vhdx_async(str(vhdx))) is True


def test_windows_elevated_command_encodes_child_and_cleans_temp_files(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "is_admin", lambda: False)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)

    created = [
        tmp_path / "out.out",
        tmp_path / "err.err",
        tmp_path / "code.code",
    ]
    for p in created:
        p.write_text("leftover", encoding="utf-8")

    it = iter([str(p) for p in created])
    monkeypatch.setattr(core, "_temp_file_path", lambda _suffix: next(it))

    ps_cmd = cleaner._build_windows_elevated_command('taskkill /IM "Docker Desktop.exe"')
    parent_script = base64.b64decode(ps_cmd.rsplit(" ", 1)[1]).decode("utf-16le")
    assert '"-EncodedCommand", $encodedChild' in parent_script
    encoded_match = re.search(r"\$encodedChild = '([A-Za-z0-9+/=]+)'", parent_script)
    assert encoded_match is not None
    child_script = base64.b64decode(encoded_match.group(1)).decode("utf-16le")
    assert 'taskkill /IM "Docker Desktop.exe"' in child_script

    # Reset temp iterator and verify Python try...finally cleans up on failure
    for p in created:
        p.write_text("leftover", encoding="utf-8")
    it2 = iter([str(p) for p in created])
    monkeypatch.setattr(core, "_temp_file_path", lambda _suffix: next(it2))
    monkeypatch.setattr(cleaner, "run_command", lambda *_a, **_kw: (_ for _ in ()).throw(RuntimeError("boom")))

    with pytest.raises(RuntimeError, match="boom"):
        cleaner.run_elevated_command("echo hi")

    assert all(not p.exists() for p in created)


def test_elevated_command_skips_uac_when_already_admin_and_uses_exec_on_unix(monkeypatch):
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)

    # Windows + already admin -> direct _powershell_encoded_command, no _build_windows_elevated_command
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    monkeypatch.setattr(cleaner, "is_admin", lambda: True)
    monkeypatch.setattr(
        cleaner,
        "_build_windows_elevated_command",
        lambda *_a, **_kw: pytest.fail("must not build UAC RunAs wrapper when already admin"),
    )

    seen_sync = []
    monkeypatch.setattr(
        cleaner,
        "run_command",
        lambda cmd, **kw: seen_sync.append((cmd, kw)) or subprocess.CompletedProcess(cmd, 0, "", ""),
    )
    res = cleaner.run_elevated_command("Write-Output ok")
    assert res.returncode == 0
    assert seen_sync[0][0] == core._powershell_encoded_command("Write-Output ok")

    seen_async = []

    async def fake_async(cmd, **kw):
        seen_async.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(cleaner, "run_command_async", fake_async)
    res_async = asyncio.run(cleaner.run_elevated_command_async("Write-Output ok"))
    assert res_async.returncode == 0
    assert seen_async[0][0] == core._powershell_encoded_command("Write-Output ok")

    # Unix -> ["sudo", "bash", "-c", command] with shell=False (handles single quotes safely)
    monkeypatch.setattr(core, "IS_WINDOWS", False)
    seen_sync.clear()
    seen_async.clear()
    injected = "echo 'hello'; id"
    cleaner.run_elevated_command(injected)
    assert seen_sync[0] == (["sudo", "bash", "-c", injected], {"shell": False})

    asyncio.run(cleaner.run_elevated_command_async(injected))
    assert seen_async[0][0] == ["sudo", "bash", "-c", injected]
    assert seen_async[0][1]["shell"] is False


def test_fstrim_wsl_distros_checks_dd_trap_and_returncode(monkeypatch):
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)
    seen = []

    def fake_run(cmd, capture_output=True, shell=True):
        seen.append(cmd)
        if cmd == "wsl -l -v":
            return subprocess.CompletedProcess(cmd, 0, "  docker-desktop\n", "")
        if "fstrim /" in cmd:
            return subprocess.CompletedProcess(cmd, 1, "", "not supported")
        return subprocess.CompletedProcess(cmd, 1, "", "dd not found")

    monkeypatch.setattr(cleaner, "run_command", fake_run)
    assert cleaner._fstrim_wsl_distros() is False
    dd_cmd = seen[-1]
    assert "command -v dd" in dd_cmd
    assert "trap 'rm -f /zero.tmp' EXIT INT TERM" in dd_cmd

    async def fake_run_async(cmd, **kwargs):
        if cmd == "wsl -l -v":
            return subprocess.CompletedProcess(cmd, 0, "  docker-desktop\n", "")
        if "fstrim /" in cmd:
            return subprocess.CompletedProcess(cmd, 1, "", "not supported")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(cleaner, "run_command_async", fake_run_async)
    assert asyncio.run(cleaner._fstrim_wsl_distros_async()) is True


def test_run_command_async_handles_long_lines_tuples_and_cancellation():
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    cleaner.daily_log_writer = None

    # >64 KiB single line without LimitOverrunError + tuple command
    res = asyncio.run(
        cleaner.run_command_async(
            (sys.executable, "-c", "import sys; sys.stdout.write('A' * 80000)"),
            shell=False,
        )
    )
    assert res.returncode == 0
    assert len(res.stdout) == 80000

    # Quoted string command with shell=False using shlex.split
    res2 = asyncio.run(
        cleaner.run_command_async(
            f'"{sys.executable}" -c "print(\'hello world\')"' if sys.platform != "win32" else (sys.executable, "-c", "print('hello world')"),
            shell=False,
        )
    )
    assert res2.returncode == 0
    assert res2.stdout == "hello world"

    # Cancellation kills & reaps child process and propagates CancelledError
    async def run_and_cancel():
        task = asyncio.create_task(
            cleaner.run_command_async(
                (sys.executable, "-c", "import time; time.sleep(30)"),
                shell=False,
            )
        )
        await asyncio.sleep(0.2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run_and_cancel())


def test_normalize_cleanup_steps_preserves_explicit_empty_list(monkeypatch):
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    monkeypatch.setattr(cleaner, "log", lambda *_a, **_kw: None)
    monkeypatch.setattr(cleaner, "run_command", lambda *_a, **_kw: pytest.fail("must not run"))

    assert cleaner._normalize_cleanup_steps(steps=[]) == ()
    assert cleaner.docker_cleanup(steps=[]) is False
    assert asyncio.run(cleaner.docker_cleanup_async(steps=[])) is False


def test_run_as_admin_checks_shellexecute_rc_cwd_argv_and_modes(monkeypatch):
    monkeypatch.setattr(core, "IS_WINDOWS", True)
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    cleaner.console = Console(file=io.StringIO())

    calls = []

    class FakeShell32:
        def __init__(self, rc):
            self.rc = rc

        def ShellExecuteW(self, hwnd, op, file, params, directory, show):
            calls.append((hwnd, op, file, params, directory, show))
            return self.rc

    fake_ctypes = types.SimpleNamespace(windll=types.SimpleNamespace(shell32=FakeShell32(5)))
    monkeypatch.setitem(sys.modules, "ctypes", fake_ctypes)
    monkeypatch.setattr(core, "ctypes", fake_ctypes, raising=False)
    monkeypatch.setattr(sys, "argv", ["script.py", "--flag", "val with space"])
    monkeypatch.setitem(sys.modules["__main__"].__dict__, "__spec__", None)

    with pytest.raises(SystemExit) as exc:
        cleaner.run_as_admin()
    assert exc.value.code == 1

    # Success with -m spec
    calls.clear()
    fake_ctypes.windll.shell32 = FakeShell32(42)
    monkeypatch.setattr(sys.modules["__main__"], "__spec__", types.SimpleNamespace(name="cli.admin_tasks"), raising=False)
    monkeypatch.setattr(sys, "argv", ["ignored.py", "compact_vhdx"])
    with pytest.raises(SystemExit) as exc2:
        cleaner.run_as_admin()
    assert exc2.value.code == 0
    assert calls[0][2] == sys.executable
    assert "-m cli.admin_tasks compact_vhdx" == calls[0][3]
    assert calls[0][4] == os.getcwd()

    # Success with .exe
    calls.clear()
    monkeypatch.setattr(sys, "argv", [r"C:\bin\varedura.exe", "--quiet"])
    with pytest.raises(SystemExit) as exc3:
        cleaner.run_as_admin()
    assert exc3.value.code == 0
    assert calls[0][2].lower().endswith("varedura.exe")
    assert calls[0][3] == "--quiet"


@pytest.mark.parametrize("encoding", ["utf-16-le", "utf-16-be", "utf-8-sig"])
def test_ensure_sparse_wslconfig_handles_bom_encodings(monkeypatch, tmp_path, encoding):
    wslconfig = tmp_path / ".wslconfig"
    bom = {"utf-16-le": b"\xff\xfe", "utf-16-be": b"\xfe\xff", "utf-8-sig": b"\xef\xbb\xbf"}[encoding]
    body = "[wsl2]\nmemory=4GB\n".encode(encoding if encoding != "utf-8-sig" else "utf-8")
    wslconfig.write_bytes(bom + body)

    monkeypatch.setattr(core.os.path, "expanduser", lambda p: str(wslconfig) if p == "~/.wslconfig" else p)
    cleaner = WSLDockerCleaner(daily_log_writer=None)
    cleaner._ensure_sparse_wslconfig()

    written = wslconfig.read_text(encoding="utf-8")
    assert "memory=4GB" in written
    assert "[experimental]\nsparseVhd=true" in written


def test_cleaner_lazy_daily_log_writer_and_context_manager(monkeypatch, tmp_path):
    created = []

    class FakeDailyLogWriter:
        def __init__(self):
            self.closed = False
            self.lines = []
            created.append(self)

        def write(self, text):
            self.lines.append(text)
            return len(text)

        def flush(self):
            pass

        def close(self):
            self.closed = True

    import cli.richlog as richlog

    monkeypatch.setattr(richlog, "DailyLogWriter", FakeDailyLogWriter)

    # Instantiation must not create DailyLogWriter eagerly
    with WSLDockerCleaner(console=Console(file=io.StringIO())) as cleaner:
        assert created == []
        cleaner.log("first message")
        assert len(created) == 1
        assert len(created[0].lines) == 1
    assert created[0].closed is True

    # daily_log_writer=None disables creation even on log()
    created.clear()
    with WSLDockerCleaner(console=Console(file=io.StringIO()), daily_log_writer=None) as cleaner2:
        cleaner2.log("no file log")
        assert created == []


def test_mcp_server_uses_stderr_console_and_shell_false_commands(monkeypatch, capsys):
    # Ensure docker_status passes list args with shell=False
    sub_calls = []

    def fake_run(cmd, **kw):
        sub_calls.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, 0, "ok", "")

    monkeypatch.setattr(mcp_server.subprocess, "run", fake_run)
    status = json.loads(mcp_server.docker_status())
    assert status["disk_usage"] == "ok"
    assert all(kw["shell"] is False for _c, kw in sub_calls)
    assert any(
        isinstance(cmd, list) and "{{.ID}}  {{.Image}}  {{.Status}}  {{.Names}}" in cmd
        for cmd, _kw in sub_calls
    )

    # Ensure docker_quick_cleanup & docker_full_cleanup route Rich console to stderr and close cleaner
    closed = []

    class SpyCleaner(WSLDockerCleaner):
        def __init__(self):
            super().__init__(daily_log_writer=None)
            self.last_cleanup_results = []
            self.last_compaction_results = []

        def docker_cleanup(self, steps=None):
            self.log("should go to stderr only")
            return True

        def stop_docker_wsl(self):
            return True

        def compact_vhdx_files(self):
            return True

        def close(self):
            closed.append(True)
            super().close()

    monkeypatch.setattr(mcp_server, "WSLDockerCleaner", SpyCleaner)
    monkeypatch.setattr(mcp_server, "_is_docker_running", lambda: True)

    res_quick = json.loads(mcp_server.docker_quick_cleanup(confirmed=True))
    assert res_quick["success"] is True
    res_full = json.loads(mcp_server.docker_full_cleanup(confirmed=True))
    assert res_full["success"] is True
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "should go to stderr only" in captured.err
    assert len(closed) == 2

    # docker_full_cleanup checks _is_docker_running()
    monkeypatch.setattr(mcp_server, "_is_docker_running", lambda: False)
    not_running = json.loads(mcp_server.docker_full_cleanup(confirmed=True))
    assert not_running["executed"] is False
    assert not_running["error"] == "Docker is not running"


def test_quick_cleanup_main_guards_tty_and_exit_code(monkeypatch):
    monkeypatch.setattr(quick, "quick_cleanup", lambda console=None: True)
    monkeypatch.setattr(quick.sys, "stdin", io.StringIO(""))
    monkeypatch.setattr(
        "builtins.input",
        lambda *_a: pytest.fail("input() must not be called when stdin is not a tty"),
    )
    assert quick.main() == 0

    monkeypatch.setattr(quick, "quick_cleanup", lambda console=None: False)
    assert quick.main() == 1

    # TTY with EOFError must not crash
    class FakeTTY:
        def isatty(self):
            return True

    monkeypatch.setattr(quick.sys, "stdin", FakeTTY())
    monkeypatch.setattr("builtins.input", lambda *_a: (_ for _ in ()).throw(EOFError()))
    assert quick.main() == 1


def test_admin_tasks_closes_cleaner_in_finally(monkeypatch):
    closed = []

    class FakeAdminCleaner:
        def is_admin(self):
            return False

        def close(self):
            closed.append(True)

    monkeypatch.setattr(admin_tasks, "WSLDockerCleaner", FakeAdminCleaner)
    assert admin_tasks.main(["compact_vhdx"]) == 1
    assert closed == [True]
