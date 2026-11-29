import datetime
import glob

from i18n import t
from monitor.stalker import (
    get_last_export_path,
    get_speed_tester,
    prompt_export_report,
    wait_for_export,
)


def test_prompt_export_cancel(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    now = datetime.datetime.now()
    monkeypatch.setattr("monitor.stalker.full_ping_history", [(now, 10.0, 20.0)])

    res = prompt_export_report(simulated_choice="n")
    assert (
        t("stalker.export_cancelled") in res
        or "cancelada" in res.lower()
        or "cancelled" in res.lower()
    )
    assert not glob.glob(str(tmp_path / "exports" / "relatorio_formal_*.pdf"))


def test_prompt_export_confirm_triggers_export(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    now = datetime.datetime.now()
    monkeypatch.setattr(
        "monitor.stalker.full_ping_history",
        [(now, 10.0 + i, 20.0 + i) for i in range(10)],
    )

    tester = get_speed_tester()
    tester.stats.test_count = 0
    tester.stats.history_down.clear()
    tester.stats.history_up.clear()
    tester.stats.timestamps.clear()

    res = prompt_export_report(simulated_choice="s")
    assert wait_for_export(timeout=15.0)
    assert (
        t("stalker.exporting_full") in res
        or "exportando" in res.lower()
        or "exporting" in res.lower()
    )
    last_path = get_last_export_path()
    assert last_path is not None
    assert glob.glob(str(tmp_path / "exports" / "relatorio_formal_*.pdf"))
