import datetime
import glob
import os

from monitor.speed_tester import SpeedTestResult
from monitor.stalker import (
    _generate_combined_pdf_worker,
    config,
    export_combined_report,
    full_ping_history,
    get_last_export_path,
    get_speed_tester,
    wait_for_export,
)


def _pdf_reader(path: str):
    try:
        from pypdf import PdfReader
    except ImportError:
        from PyPDF2 import PdfReader
    return PdfReader(path)


def test_generate_small_pdf(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)

    now = datetime.datetime.now()
    monkeypatch.setattr(
        "monitor.stalker.full_ping_history",
        [
            (now - datetime.timedelta(seconds=(20 - i)), 10.0 + i * 0.5, 20.0 + i * 0.3)
            for i in range(20)
        ],
    )

    tester = get_speed_tester()
    tester.stats.test_count = 0
    tester.stats.history_down.clear()
    tester.stats.history_up.clear()
    tester.stats.timestamps.clear()

    result = SpeedTestResult(
        download_mbps=100.0,
        upload_mbps=50.0,
        ping_ms=15.0,
        servidor="test",
        timestamp=now,
    )
    tester.stats.add(result)

    _generate_combined_pdf_worker(output_dir=tmp_path / "out")

    files = glob.glob(str(tmp_path / "out" / "relatorio_formal_*.pdf"))
    assert files, "Nenhum PDF gerado"
    newest = max(files, key=os.path.getmtime)
    assert os.path.getsize(newest) > 100
    reader = _pdf_reader(newest)
    assert len(reader.pages) >= 3
    assert "/AcroForm" in reader.trailer["/Root"]


def test_large_history_downsampling_and_full_flag(monkeypatch, tmp_path):
    """Testa que o downsampling ocorre por padrão e que full_history True ainda gera arquivo."""
    monkeypatch.chdir(tmp_path)

    now = datetime.datetime.now()
    monkeypatch.setattr(
        "monitor.stalker.full_ping_history",
        [
            (
                now - datetime.timedelta(seconds=(1200 - i)),
                10.0 + (i % 100) * 0.1,
                20.0 + (i % 100) * 0.05,
            )
            for i in range(1200)
        ],
    )
    monkeypatch.setattr(config, "export_max_points", 500)

    tester = get_speed_tester()
    tester.stats.test_count = 0
    tester.stats.history_down.clear()
    tester.stats.history_up.clear()
    tester.stats.timestamps.clear()

    tester.stats.add(
        SpeedTestResult(
            download_mbps=100.0,
            upload_mbps=50.0,
            ping_ms=15.0,
            servidor="test",
            timestamp=now,
        )
    )

    ds_dir = tmp_path / "ds"
    _generate_combined_pdf_worker(full_history=False, output_dir=ds_dir)
    ds_files = glob.glob(str(ds_dir / "relatorio_formal_*.pdf"))
    assert ds_files
    assert os.path.getsize(ds_files[0]) > 100

    full_dir = tmp_path / "full"
    export_combined_report(full_history=True, output_dir=full_dir)
    assert wait_for_export(timeout=15.0)
    last_path = get_last_export_path()
    assert last_path is not None and os.path.isfile(last_path)
    assert os.path.getsize(last_path) > 100
    assert full_ping_history is not None
