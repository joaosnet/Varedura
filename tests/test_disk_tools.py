import json

import mcp_server.server as server
from varedura import disk_tools as dt

WIZTREE_CSV = [
    "Gerado por WizTree 4.34 06/12/2026 12:31:00 (banner)\n",
    "Nome do Arquivo,Tamanho,Alocado,Modificado,Atributos,Arquivos,Pastas\n",
    '"C:\\",370753240707,370925875200,2026/12/06 12:30:42,0,2710920,650316\n',
    '"C:\\Users\\",200000000000,201000000000,2026/12/06 10:00:00,16,900000,90000\n',
    '"C:\\Users\\joao\\",150000000000,150500000000,2026/12/06 10:00:00,16,800000,80000\n',
    '"C:\\Windows\\",40000000000,41000000000,2026/12/06 09:00:00,16,300000,30000\n',
    '"C:\\Program Files\\",30000000000,30500000000,2026/12/06 09:00:00,17,100000,9000\n',
]


def test_wiztree_csv_is_read_by_position_whatever_the_language():
    folders = dt.parse_wiztree_csv(WIZTREE_CSV)
    assert [f.path for f in folders][:2] == ["C:\\", "C:\\Users\\"]
    assert folders[1].size == 201000000000  # allocated, not logical size
    assert folders[1].files == 900000


def test_children_are_direct_subfolders_largest_first():
    folders = dt.parse_wiztree_csv(WIZTREE_CSV)
    assert [f.path for f in dt.children(folders, "C:\\", 10)] == ["C:\\Users\\", "C:\\Windows\\", "C:\\Program Files\\"]
    assert [f.path for f in dt.children(folders, "c:\\users", 10)] == ["C:\\Users\\joao\\"]
    assert dt.find_folder(folders, "C:/Users").files == 900000


def test_usb_drives_count_as_external():
    assert dt.is_internal("NVMe") and dt.is_internal("SATA") and dt.is_internal(None)
    assert not dt.is_internal("USB") and not dt.is_internal("sd")


def test_cleaner_policy_keeps_personal_data_out():
    available = {"system.tmp", "google_chrome.cache", "google_chrome.cookies", "google_chrome.passwords",
                 "system.recycle_bin", "deepscan.venv"}
    accepted, rejected = dt.check_cleaners(None, available, allow_extra=False)
    assert accepted == ["system.tmp", "google_chrome.cache"]
    assert rejected == []

    accepted, rejected = dt.check_cleaners(
        ["google_chrome.cookies", "google_chrome.passwords", "deepscan.venv", "system.recycle_bin", "nope.x"],
        available, allow_extra=True,
    )
    assert accepted == ["system.recycle_bin"]
    assert len(rejected) == 4

    accepted, rejected = dt.check_cleaners(["system.recycle_bin"], available, allow_extra=False)
    assert accepted == [] and "safe list" in rejected[0]


def test_bleachbit_summary_in_portuguese_and_english():
    pt = "Apagar 0B C:\\WINDOWS\\temp\\Intel\nEspaço em disco a ser recuperado: 5.3GB\nArquivos a serem apagados: 105837\n"
    en = "Delete 1kB C:\\x\nDisk space to be recovered: 512.4MB\nFiles to be deleted: 42\n"
    assert dt.parse_bleachbit_summary(pt) == {"bytes": 5300000000, "gb": 4.94, "files": 105837}
    assert dt.parse_bleachbit_summary(en)["files"] == 42
    assert dt.parse_bleachbit_summary(en)["bytes"] == 512400000


def test_mcp_cleanup_needs_confirmation_and_previews_by_default(monkeypatch):
    calls = []
    monkeypatch.setattr(dt, "find_bleachbit", lambda: "bb.exe")
    monkeypatch.setattr(dt, "list_cleaners", lambda exe: {"system.tmp", "google_chrome.cookies"})
    monkeypatch.setattr(dt, "run_bleachbit", lambda exe, c, clean: calls.append(clean) or {"bytes": 1, "gb": 0.0, "files": 1})

    blocked = json.loads(server.disk_cleanup(clean=True))
    assert blocked["requires_confirmation"] is True and calls == []

    preview = json.loads(server.disk_cleanup())
    assert preview["mode"] == "preview" and preview["cleaners"] == ["system.tmp"] and calls == [False]

    refused = json.loads(server.disk_cleanup(cleaners=["google_chrome.cookies"], clean=True, confirmed=True))
    assert refused["executed"] is False and calls == [False]

    done = json.loads(server.disk_cleanup(clean=True, confirmed=True))
    assert done["executed"] is True and calls == [False, True]


def test_mcp_answers_are_compact(monkeypatch):
    monkeypatch.setattr(dt, "internal_drives", lambda: [{"drive": "C", "free_gb": 91.1}])
    text = server.disk_overview()
    assert "\n" not in text and ": " not in text
