import subprocess
from pathlib import Path

import pytest
from textual.app import App
from textual.widgets import Button, Input, Static

from cli import ui_shared
from cli.network_ui import ExportDestinationScreen, merge_visible_selection
from i18n import init as i18n_init


def test_filtered_target_changes_preserve_hidden_selections():
    current = {"cloudflare_ipv4", "google_ipv4"}
    visible = {"cloudflare_ipv4"}

    assert merge_visible_selection(current, visible, set()) == {"google_ipv4"}
    assert merge_visible_selection(current, visible, visible) == current


@pytest.mark.asyncio
async def test_export_destination_screen_validates_and_handles_browse_fallback(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(ui_shared, "PREFS_FILE", tmp_path / "prefs.json")
    i18n_init("en")
    saved_dir = tmp_path / "saved_exports"
    ui_shared.save_export_dir_pref(str(saved_dir))

    bad_file = tmp_path / "not_a_dir.txt"
    bad_file.write_text("x", encoding="utf-8")

    # Simulate headless / tkinter failure
    def fail_run(*args, **kwargs):
        raise OSError("no display")

    monkeypatch.setattr(subprocess, "run", fail_run)

    chosen: list[Path | None] = []

    class HostApp(App):
        def on_mount(self) -> None:
            self.push_screen(ExportDestinationScreen(), chosen.append)

    app = HostApp()
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        screen = app.screen
        assert isinstance(screen, ExportDestinationScreen)
        assert screen.query_one("#export-dir-input", Input).value == str(saved_dir)

        # Browse button fails gracefully without crashing
        await pilot.click("#export-browse")
        await pilot.pause()
        assert "manual" in str(screen.query_one("#export-message", Static).render()).lower()

        # File path instead of directory is rejected
        screen.query_one("#export-dir-input", Input).value = str(bad_file)
        screen.query_one("#export-confirm", Button).press()
        await pilot.pause()
        assert chosen == []
        assert screen.query_one("#export-message", Static).has_class("ping-bad")

        # Valid directory dismisses with Path
        valid_dir = tmp_path / "out_reports"
        screen.query_one("#export-dir-input", Input).value = str(valid_dir)
        screen.query_one("#export-confirm", Button).press()
        for _ in range(40):
            await pilot.pause()
            if chosen:
                break
        assert chosen == [valid_dir]
        assert valid_dir.is_dir()
