"""Lightweight network information helpers (gateway autodetection)."""

from __future__ import annotations

import json
import platform
import re
import subprocess
from dataclasses import dataclass
from typing import Optional

_IPV4 = re.compile(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$")


def _run(cmd: list[str]) -> str:
    """Run a command quietly and return stdout (empty string on failure)."""
    try:
        startupinfo = None
        if platform.system().lower() == "windows":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        result = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            startupinfo=startupinfo,
            timeout=5,
        )
        return result.stdout or ""
    except Exception:
        return ""


def _detect_windows() -> Optional[str]:
    """Parse `route print` for the default route (locale-independent)."""
    out = _run(["route", "print", "-4", "0.0.0.0"])
    best_ip: Optional[str] = None
    best_metric = float("inf")
    for line in out.splitlines():
        parts = line.split()
        # Active default route row: 0.0.0.0  0.0.0.0  <gateway>  <iface>  <metric>
        if len(parts) >= 5 and parts[0] == "0.0.0.0" and parts[1] == "0.0.0.0":
            gateway = parts[2]
            if not _IPV4.match(gateway):
                continue
            try:
                metric = int(parts[4])
            except ValueError:
                metric = 0
            if metric < best_metric:
                best_metric, best_ip = metric, gateway
    return best_ip


def _detect_unix() -> Optional[str]:
    """Parse `ip route`, Termux Wi-Fi info, rooted route table, or `netstat -rn`."""
    out = _run(["ip", "route", "show", "default"])
    match = re.search(r"default via (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", out)
    if match and _IPV4.match(match.group(1)):
        return match.group(1)

    out = _run(["ip", "route", "get", "1.1.1.1"])
    match = re.search(r"\bvia\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b", out)
    if match and _IPV4.match(match.group(1)):
        return match.group(1)

    out = _run(["termux-wifi-connectioninfo"])
    if out.strip():
        try:
            payload = json.loads(out)
            if isinstance(payload, dict):
                gw = str(payload.get("gateway") or "").strip()
                if _IPV4.match(gw):
                    return gw
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    out = _run(["su", "-c", "ip route show table all"])
    match = re.search(
        r"\bdefault\s+via\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b", out
    )
    if match and _IPV4.match(match.group(1)):
        return match.group(1)

    out = _run(["netstat", "-rn"])
    for line in out.splitlines():
        parts = line.split()
        if parts and parts[0] in ("default", "0.0.0.0") and len(parts) >= 2:
            if _IPV4.match(parts[1]):
                return parts[1]
    return None


def detect_default_gateway() -> Optional[str]:
    """Best-effort detection of the default gateway IP, or None if unknown."""
    try:
        if platform.system().lower() == "windows":
            return _detect_windows()
        return _detect_unix()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Rede ativa (tipo, SSID e gateway) — usada para escolher o perfil de plano.
# ---------------------------------------------------------------------------
_MOBILE_IFACE = re.compile(r"^(rmnet|ccmni|wwan|pdp|usb_rmnet|v4-rmnet)", re.IGNORECASE)
_WIFI_IFACE = re.compile(r"^(wlan|swlan|wl|wifi|ath|ra)", re.IGNORECASE)
_UNKNOWN_SSIDS = {"", "<unknown ssid>", "unknown ssid", "0x"}


def _clean_ssid(value: object) -> str:
    ssid = str(value or "").strip().strip('"')
    return "" if ssid.casefold() in _UNKNOWN_SSIDS else ssid[:64]


def parse_route_get(output: str) -> tuple[str, str]:
    """Extrai ``(interface, gateway)`` da saída de ``ip route get``."""
    dev = re.search(r"\bdev\s+(\S+)", output)
    via = re.search(r"\bvia\s+(\d{1,3}(?:\.\d{1,3}){3})\b", output)
    return (dev.group(1) if dev else "", via.group(1) if via else "")


def parse_netsh_wlan(output: str) -> str:
    """SSID conectado na saída de ``netsh wlan show interfaces`` (qualquer idioma)."""
    connected = False
    ssid = ""
    for line in output.splitlines():
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key, value = key.strip().casefold(), value.strip()
        if key in {"state", "estado"}:
            connected = value.casefold() in {"connected", "conectado"}
        elif key == "ssid" and not ssid:
            ssid = value
    return _clean_ssid(ssid) if connected else ""


def _kind_from_interface(interface: str):
    from monitor.plan_profiles import NetworkKind

    if not interface:
        return NetworkKind.UNKNOWN
    if _MOBILE_IFACE.match(interface):
        return NetworkKind.MOBILE
    if _WIFI_IFACE.match(interface):
        return NetworkKind.WIFI
    if re.match(r"^(eth|en|em)", interface, re.IGNORECASE):
        return NetworkKind.ETHERNET
    return NetworkKind.UNKNOWN


def detect_active_network():
    """Best-effort: por qual rede o tráfego sai agora (nunca levanta exceção)."""
    from monitor.plan_profiles import ActiveNetwork, NetworkKind

    try:
        if platform.system().lower() == "windows":
            gateway = detect_default_gateway() or ""
            ssid = parse_netsh_wlan(_run(["netsh", "wlan", "show", "interfaces"]))
            adapter_kind, link_mbps = _windows_route_adapter()
            if adapter_kind == "ethernet":
                # Cabo e Wi-Fi ligados juntos: vale o meio da rota padrão.
                kind, ssid = NetworkKind.ETHERNET, ""
            elif adapter_kind == "wifi" or ssid:
                kind = NetworkKind.WIFI
            else:
                kind = NetworkKind.ETHERNET if gateway else NetworkKind.UNKNOWN
            return ActiveNetwork(kind, ssid, gateway, "", link_mbps)

        interface, gateway = parse_route_get(_run(["ip", "route", "get", "1.1.1.1"]))
        kind = _kind_from_interface(interface)
        ssid = ""
        if kind is NetworkKind.WIFI:
            out = _run(["termux-wifi-connectioninfo"])
            if out.strip():
                try:
                    payload = json.loads(out)
                except (json.JSONDecodeError, TypeError, ValueError):
                    payload = {}
                if isinstance(payload, dict):
                    ssid = _clean_ssid(payload.get("ssid"))
                    if not gateway:
                        candidate = str(payload.get("gateway") or "").strip()
                        gateway = candidate if _IPV4.match(candidate) else ""
            if not ssid:
                ssid = _clean_ssid(_run(["iwgetid", "-r"]))
        if kind is NetworkKind.MOBILE:
            gateway = ""  # o "gateway" da operadora muda a cada sessão de dados
        elif not gateway:
            gateway = detect_default_gateway() or ""
        link_mbps = _sysfs_link_speed(interface) if kind is NetworkKind.ETHERNET else 0.0
        return ActiveNetwork(kind, ssid, gateway, interface, link_mbps)
    except Exception:
        return ActiveNetwork()


_WINDOWS_ROUTE_ADAPTER = (
    "Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | "
    "Sort-Object { $_.RouteMetric + $_.InterfaceMetric } | Select-Object -First 1 | "
    'Get-NetAdapter | ForEach-Object { "$($_.Speed)|$($_.PhysicalMediaType)" }'
)


def parse_route_adapter(output: str) -> tuple[str, float]:
    """``(tipo, Mbps)`` do adaptador da rota padrão (``velocidade|mídia``)."""
    for line in output.splitlines():
        raw, sep, media = line.partition("|")
        if not sep:
            continue
        kind = "wifi" if "802.11" in media else ("ethernet" if "802.3" in media else "")
        try:
            mbps = max(0.0, float(raw.strip()) / 1_000_000)
        except ValueError:
            mbps = 0.0
        if kind:
            return kind, mbps
    return "", 0.0


def _windows_route_adapter() -> tuple[str, float]:
    """Meio físico real da rota padrão no Windows (Wi-Fi x cabo) e o link.

    Necessário porque ``netsh wlan`` deixa de informar o SSID sem a permissão
    de localização, e com Wi-Fi e cabo ligados juntos só a rota diz qual vale.
    """
    return parse_route_adapter(
        _run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
              _WINDOWS_ROUTE_ADAPTER])
    )


def _sysfs_link_speed(interface: str) -> float:
    """Velocidade negociada de uma interface cabeada no Linux (0 = desconhecida)."""
    if not re.fullmatch(r"[\w.-]+", interface or ""):
        return 0.0
    try:
        with open(f"/sys/class/net/{interface}/speed", encoding="ascii") as handle:
            return max(0.0, float(handle.read().strip()))
    except (OSError, ValueError):
        return 0.0


# ---------------------------------------------------------------------------
# Adaptadores de rede: link em uso e link suportado
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class AdapterInfo:
    name: str
    description: str = ""
    medium: str = ""  # "wifi" | "ethernet"
    connected: bool = False
    link_mbps: float = 0.0  # velocidade negociada agora (0 = sem link)
    max_mbps: float = 0.0  # máximo suportado pelo adaptador (0 = desconhecido)
    standards: tuple[str, ...] = ()  # padrões Wi-Fi suportados, ex.: ("802.11ac",)
    active: bool = False  # é por onde o tráfego sai (rota padrão)


_WINDOWS_ADAPTERS = (
    "$r = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | "
    "Sort-Object { $_.RouteMetric + $_.InterfaceMetric } | Select-Object -First 1; "
    'if ($r) { "R|$($r.InterfaceAlias)" }; '
    "Get-NetAdapter -Physical | ForEach-Object { $a = $_; "
    "$s = Get-NetAdapterAdvancedProperty -Name $a.Name -RegistryKeyword '*SpeedDuplex' "
    "-ErrorAction SilentlyContinue; "
    '"A|$($a.Name)|$($a.InterfaceDescription)|$($a.Status)|$($a.Speed)|'
    "$($a.PhysicalMediaType)|$(($s.ValidDisplayValues) -join ';')\" }"
)
_SPEED_VALUE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(G|M)bps", re.IGNORECASE)
_WIFI_STANDARD = re.compile(r"802\.11[a-z]{1,2}", re.IGNORECASE)
# Do mais novo para o mais antigo.
WIFI_GENERATIONS = (
    ("802.11be", "Wi-Fi 7"),
    ("802.11ax", "Wi-Fi 6"),
    ("802.11ac", "Wi-Fi 5"),
    ("802.11n", "Wi-Fi 4"),
    ("802.11g", "802.11g"),
    ("802.11a", "802.11a"),
    ("802.11b", "802.11b"),
)


def _max_listed_speed(text: str) -> float:
    """Maior velocidade citada num texto como ``100 Mbps;1.0 Gbps``."""
    best = 0.0
    for value, unit in _SPEED_VALUE.findall(text):
        mbps = float(value.replace(",", ".")) * (1000 if unit.upper() == "G" else 1)
        best = max(best, mbps)
    return best


def parse_wifi_standards(text: str) -> tuple[str, ...]:
    """Padrões 802.11 citados, sem repetição, do mais novo para o mais antigo."""
    found = {match.lower() for match in _WIFI_STANDARD.findall(text)}
    return tuple(name for name, _label in WIFI_GENERATIONS if name in found)


def parse_windows_adapters(output: str, wifi_standards: tuple[str, ...] = ()) -> list[AdapterInfo]:
    """Interpreta a listagem ``R|rota`` / ``A|nome|descrição|estado|bps|mídia|modos``."""
    route = ""
    adapters: list[AdapterInfo] = []
    for line in output.splitlines():
        parts = line.strip().split("|")
        if parts[0] == "R" and len(parts) >= 2:
            route = parts[1].strip()
        elif parts[0] == "A" and len(parts) >= 7:
            _tag, name, description, status, speed, media, modes = parts[:7]
            medium = "wifi" if "802.11" in media else ("ethernet" if "802.3" in media else "")
            if not medium:
                continue
            connected = status.strip().casefold() == "up"
            try:
                link = max(0.0, float(speed) / 1_000_000) if connected else 0.0
            except ValueError:
                link = 0.0
            standards: tuple[str, ...] = ()
            if medium == "wifi":
                # O nome do adaptador costuma citar o padrão (ex.: "802.11ac").
                standards = wifi_standards or parse_wifi_standards(description)
            adapters.append(
                AdapterInfo(
                    name=name.strip(),
                    description=description.strip(),
                    medium=medium,
                    connected=connected,
                    link_mbps=link,
                    max_mbps=_max_listed_speed(modes) if medium == "ethernet" else 0.0,
                    standards=standards,
                )
            )
    return [
        AdapterInfo(
            a.name, a.description, a.medium, a.connected, a.link_mbps, a.max_mbps,
            a.standards, bool(route) and a.name == route,
        )
        for a in adapters
    ]


def _linux_adapters() -> list[AdapterInfo]:
    import os

    interface, _gateway = parse_route_get(_run(["ip", "route", "get", "1.1.1.1"]))
    base = "/sys/class/net"
    adapters: list[AdapterInfo] = []
    try:
        names = sorted(os.listdir(base))
    except OSError:
        names = []
    for name in names:
        root = f"{base}/{name}"
        if not os.path.exists(f"{root}/device"):
            continue  # loopback, pontes e interfaces virtuais
        wifi = os.path.exists(f"{root}/wireless") or bool(_WIFI_IFACE.match(name))
        try:
            with open(f"{root}/operstate", encoding="ascii") as handle:
                connected = handle.read().strip() == "up"
        except OSError:
            connected = False
        link = _sysfs_link_speed(name) if connected and not wifi else 0.0
        max_mbps = 0.0
        if not wifi:
            modes = re.findall(r"(\d+)base", _run(["ethtool", name]).split("Advertised")[0])
            max_mbps = float(max(map(int, modes))) if modes else 0.0
        adapters.append(
            AdapterInfo(
                name=name,
                medium="wifi" if wifi else "ethernet",
                connected=connected,
                link_mbps=link,
                max_mbps=max_mbps,
                active=name == interface,
            )
        )
    return adapters


def list_network_adapters() -> list[AdapterInfo]:
    """Adaptadores físicos com o link em uso e o suportado (nunca levanta exceção).

    Windows: ``Get-NetAdapter`` (link atual), modos de *Speed & Duplex* (máximo do
    cabo) e ``netsh wlan show drivers`` (padrões Wi-Fi; não exige localização).
    Linux: ``/sys/class/net`` e ``ethtool`` quando houver.
    """
    try:
        if platform.system().lower() == "windows":
            listing = _run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_ADAPTERS]
            )
            standards = parse_wifi_standards(_run(["netsh", "wlan", "show", "drivers"]))
            return parse_windows_adapters(listing, standards)
        return _linux_adapters()
    except Exception:
        return []
