"""Tests for monitor.netinfo default-gateway detection (subprocess mocked)."""

from monitor import netinfo
from monitor.netinfo import detect_active_network as REAL_DETECT_ACTIVE_NETWORK
from monitor.netinfo import list_network_adapters as REAL_LIST_NETWORK_ADAPTERS

# `route print -4 0.0.0.0` output with two valid default routes (metrics 35 and
# 25) plus a malformed gateway row that must be ignored.
_ROUTE_PRINT = """\
===========================================================================
Active Routes:
Network Destination        Netmask          Gateway       Interface  Metric
          0.0.0.0          0.0.0.0      192.168.0.1    192.168.0.50     35
          0.0.0.0          0.0.0.0      192.168.18.1   192.168.18.20    25
          0.0.0.0          0.0.0.0      not_an_ip      192.168.1.1       5
===========================================================================
"""


def _patch_run(monkeypatch, mapping):
    def fake_run(cmd):
        return mapping.get(" ".join(cmd), "")

    monkeypatch.setattr(netinfo, "_run", fake_run)


def test_detect_windows_picks_lowest_valid_metric(monkeypatch):
    _patch_run(monkeypatch, {"route print -4 0.0.0.0": _ROUTE_PRINT})
    # Lowest metric (25) wins; the metric-5 row is skipped (gateway not IPv4).
    assert netinfo._detect_windows() == "192.168.18.1"


def test_detect_windows_none_when_no_valid_route(monkeypatch):
    _patch_run(monkeypatch, {"route print -4 0.0.0.0": "no default route here\n"})
    assert netinfo._detect_windows() is None


def test_detect_unix_prefers_ip_route(monkeypatch):
    _patch_run(
        monkeypatch,
        {"ip route show default": "default via 192.168.1.1 dev eth0 proto dhcp\n"},
    )
    assert netinfo._detect_unix() == "192.168.1.1"


def test_detect_unix_falls_back_to_netstat(monkeypatch):
    _patch_run(
        monkeypatch,
        {
            "ip route show default": "",  # ip not available
            "ip route get 1.1.1.1": "",
            "termux-wifi-connectioninfo": "",
            "su -c ip route show table all": "",
            "netstat -rn": "Destination Gateway Flags\ndefault 10.0.0.1 UG en0\n",
        },
    )
    assert netinfo._detect_unix() == "10.0.0.1"


def test_detect_unix_falls_back_through_android_strategies(monkeypatch):
    _patch_run(
        monkeypatch,
        {
            "ip route show default": "",
            "ip route get 1.1.1.1": "1.1.1.1 via 192.168.43.1 dev wlan0 src 192.168.43.10\n",
        },
    )
    assert netinfo._detect_unix() == "192.168.43.1"

    _patch_run(
        monkeypatch,
        {
            "ip route show default": "",
            "ip route get 1.1.1.1": "",
            "termux-wifi-connectioninfo": '{"ip": "192.168.1.20", "gateway": "192.168.1.254"}',
        },
    )
    assert netinfo._detect_unix() == "192.168.1.254"

    _patch_run(
        monkeypatch,
        {
            "ip route show default": "",
            "ip route get 1.1.1.1": "",
            "termux-wifi-connectioninfo": "{}",
            "su -c ip route show table all": "default via 10.20.30.1 dev rmnet0 table rmnet0\n",
        },
    )
    assert netinfo._detect_unix() == "10.20.30.1"


def test_run_uses_errors_replace_for_non_utf8_output(monkeypatch):
    captured = {}

    def fake_subproc_run(cmd, **kwargs):
        captured.update(kwargs)

        class Res:
            stdout = "ok \ufffd"

        return Res()

    monkeypatch.setattr(netinfo.subprocess, "run", fake_subproc_run)
    out = netinfo._run(["route", "print"])
    assert out == "ok \ufffd"
    assert captured["errors"] == "replace"
    assert captured["text"] is True


def test_detect_default_gateway_dispatches_by_platform(monkeypatch):
    monkeypatch.setattr(netinfo.platform, "system", lambda: "Linux")
    _patch_run(monkeypatch, {"ip route show default": "default via 172.16.0.1 dev wg0\n"})
    assert netinfo.detect_default_gateway() == "172.16.0.1"


def test_detect_default_gateway_returns_none_on_total_failure(monkeypatch):
    monkeypatch.setattr(netinfo.platform, "system", lambda: "Linux")
    _patch_run(monkeypatch, {})  # every command yields empty output
    assert netinfo.detect_default_gateway() is None


def test_route_adapter_decides_wired_or_wifi_on_windows(monkeypatch):
    from monitor.plan_profiles import NetworkKind

    assert netinfo.parse_route_adapter("1000000000|802.3\n") == ("ethernet", 1000.0)
    assert netinfo.parse_route_adapter("260000000|Native 802.11") == ("wifi", 260.0)
    assert netinfo.parse_route_adapter("lixo") == ("", 0.0)

    monkeypatch.setattr(netinfo.platform, "system", lambda: "Windows")
    monkeypatch.setattr(netinfo, "detect_default_gateway", lambda: "192.168.0.1")
    outputs = {"netsh": "", "powershell": "260000000|Native 802.11\n"}
    monkeypatch.setattr(netinfo, "_run", lambda cmd: outputs.get(cmd[0], ""))

    # Windows 11 esconde o SSID sem permissão de localização: ainda é Wi-Fi.
    hidden = REAL_DETECT_ACTIVE_NETWORK()
    assert (hidden.kind, hidden.ssid, hidden.link_mbps) == (NetworkKind.WIFI, "", 260.0)

    # Cabo e Wi-Fi ligados juntos: vale o adaptador da rota padrão.
    outputs["netsh"] = "    State : connected\n    SSID : Casa\n"
    outputs["powershell"] = "100000000|802.3\n"
    wired = REAL_DETECT_ACTIVE_NETWORK()
    assert (wired.kind, wired.ssid, wired.link_mbps) == (NetworkKind.ETHERNET, "", 100.0)

    # Sem PowerShell, mantém o comportamento antigo (SSID ou gateway).
    outputs["powershell"] = ""
    assert REAL_DETECT_ACTIVE_NETWORK().kind is NetworkKind.WIFI


def test_adapters_report_current_and_supported_link(monkeypatch):
    listing = (
        "R|Wi-Fi\n"
        "A|Wi-Fi|Realtek 8821CE Wireless LAN 802.11ac PCI-E NIC|Up|260000000|Native 802.11|\n"
        "A|Ethernet|Realtek PCIe GbE Family Controller|Not Present|0|802.3|"
        "Auto;10 Mbps Half Duplex;100 Mbps Full Duplex;1.0 Gbps Full Duplex\n"
        "A|Bluetooth|BT PAN|Disconnected|3000000|BlueTooth|\n"
    )
    drivers = "Tipos de rádio com suporte : 802.11n 802.11g 802.11b 802.11ac 802.11n 802.11a"
    monkeypatch.setattr(netinfo.platform, "system", lambda: "Windows")
    monkeypatch.setattr(
        netinfo, "_run", lambda cmd: listing if cmd[0] == "powershell" else drivers
    )
    wifi, cable = REAL_LIST_NETWORK_ADAPTERS()
    assert (wifi.medium, wifi.active, wifi.connected, wifi.link_mbps) == (
        "wifi", True, True, 260.0,
    )
    assert wifi.standards[0] == "802.11ac" and wifi.max_mbps == 0.0
    assert (cable.medium, cable.active, cable.connected, cable.link_mbps, cable.max_mbps) == (
        "ethernet", False, False, 0.0, 1000.0,
    )

    from monitor.contract_view import adapter_rows

    first, second = adapter_rows([cable, wifi], 500)
    assert first.active and first.status == "warn"  # em uso vem primeiro
    assert "260 Mbps" in first.text and "Wi-Fi 5 (802.11ac)" in first.text
    assert "500 Mbps" in first.text
    assert second.status == "info" and "1000 Mbps" in second.text
    # Cabo de 100 Mbps num plano de 500: o adaptador não comporta.
    slow = netinfo.AdapterInfo("eth0", "", "ethernet", True, 100.0, 100.0, (), True)
    assert adapter_rows([slow], 500)[0].status == "warn"
    assert adapter_rows([], 500) == ()

    monkeypatch.setattr(netinfo, "_run", lambda cmd: 1 / 0)
    assert REAL_LIST_NETWORK_ADAPTERS() == []
