"""
V's Network Stalker v3.2 - Monitor de Rede em Tempo Real com Escaner de Portas e Velocidade

Funcionalidades:
    - Monitoramento de ping em tempo real (gateway local + externo)
    - Teste de velocidade contínuo (download/upload) em background
    - Verificação de conformidade com velocidade contratada (ANATEL 80%)
    - Gráfico ASCII ao vivo com picos e mínimos
    - Tabela de uso de rede por processo
    - Escaner de portas TCP/UDP integrado
    - Controles interativos por teclado
    - Exportação para PNG/CSV
"""

import platform
import time
import datetime
import psutil
import re
import os
import threading

from collections import deque
from dataclasses import dataclass, field
from typing import Optional, Deque

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich import box

from monitor.port_scanner import run_full_scan, PortScannerState
from monitor.speed_tester import (
    get_speed_tester,
    stop_continuous_testing,
    speed_config,
)
from i18n import t

# Windows keyboard input
if platform.system().lower() == "windows":
    import msvcrt
else:
    import sys
    import select


# ==============================================================================
# CONFIGURAÇÕES DO STALKER (Modificáveis em tempo de execução)
# ==============================================================================
@dataclass
class StalkerConfig:
    gateway_ip: str = ""
    external_ip: str = ""
    lag_threshold_ms: int = 100  # Limite para considerar LAG (ms)
    interval: float = 1.0  # Intervalo de atualização (segundos)
    history_size: int = 8  # Quantas linhas de log manter
    graph_width: int = 40  # Largura do gráfico ASCII
    graph_history: int = 100  # Quantos pontos manter no histórico
    show_ports: bool = True  # Mostrar painel de portas
    port_scan_interval: int = 5  # Intervalo entre scans de porta (em ciclos)
    show_speed: bool = True  # Mostrar painel de velocidade

    # Export options
    export_max_points: int = (
        5000  # Máximo de pontos a manter ao exportar (downsampling)
    )
    allow_full_history_export: bool = (
        False  # Se True, permite exportar todo o histórico sem downsampling
    )
    export_error_log: str = (
        "exports/export_errors.log"  # Arquivo para registrar falhas de exportação
    )
    prefs_file: str = "exports/stalker_prefs.json"  # Arquivo para persistir preferências de exportação


@dataclass
class PingStats:
    """Estatísticas de histórico de ping com timestamps."""

    history: Deque[Optional[float]] = field(default_factory=lambda: deque(maxlen=100))
    timestamps: Deque[datetime.datetime] = field(
        default_factory=lambda: deque(maxlen=100)
    )
    min_ms: Optional[float] = None
    max_ms: Optional[float] = None
    avg_ms: Optional[float] = None
    start_time: Optional[datetime.datetime] = None

    def add(self, ms: Optional[float]):
        now = datetime.datetime.now()
        if self.start_time is None:
            self.start_time = now
        self.history.append(ms)
        self.timestamps.append(now)
        valid = [x for x in self.history if x is not None]
        if valid:
            self.min_ms = min(valid)
            self.max_ms = max(valid)
            self.avg_ms = sum(valid) / len(valid)


console = Console()
config = StalkerConfig()
local_stats = PingStats()
external_stats = PingStats()
port_scanner_state = PortScannerState()
show_help = False
running = True
scan_counter = 0


# ==============================================================================
# INFORMAÇÕES CONTRATUAIS E HISTÓRICO COMPLETO PARA RELATÓRIO FORMAL
# ==============================================================================
@dataclass
class ContractInfo:
    """Informações do contrato de internet para relatório formal."""

    # Preenchido pelo perfil de plano ativo (monitor/plan_profiles.py). Sem
    # perfil, o relatório sai como "não informado" e sem veredito de velocidade.
    operadora: str = "Não informada"
    plano: str = "Não informado"
    velocidade_down_mbps: float = 0.0  # 0 = sem velocidade de referência
    velocidade_up_mbps: float = 0.0
    # Limiares de referência do laudo. Vêm dos antigos indicadores SCM4/SCM5
    # (Res. ANATEL 574/2011), revogados pelo RQUAL (Res. 717/2019): servem de
    # parâmetro técnico, não de obrigação regulatória vigente.
    percentual_medio_anatel: float = 80.0
    percentual_instantaneo_anatel: float = 40.0
    telefone_operadora: str = ""
    whatsapp_operadora: str = ""
    email_operadora: str = ""
    tipo: str = "fixed"  # "fixed" (banda larga) | "mobile" (móvel/pré-pago)
    rede: str = ""  # descrição da rede em que as medições foram feitas
    perfil_id: str = ""
    perfil_nome: str = ""
    perfil: object | None = None  # PlanProfile ativo, quando houver


contract_info = ContractInfo()


def set_contract(profile, network=None) -> None:
    """Aplica o perfil de plano ativo ao relatório (único ponto de escrita)."""
    blank = ContractInfo()
    contract_info.perfil = profile
    contract_info.rede = network.describe() if network is not None else ""
    if profile is None:
        for name in (
            "operadora",
            "plano",
            "velocidade_down_mbps",
            "velocidade_up_mbps",
            "telefone_operadora",
            "whatsapp_operadora",
            "email_operadora",
            "tipo",
            "perfil_id",
            "perfil_nome",
        ):
            setattr(contract_info, name, getattr(blank, name))
        return
    contract_info.operadora = profile.operadora or blank.operadora
    contract_info.plano = profile.plano or profile.name or blank.plano
    contract_info.velocidade_down_mbps = float(profile.down_mbps)
    contract_info.velocidade_up_mbps = float(profile.up_mbps)
    contract_info.telefone_operadora = profile.telefone
    contract_info.whatsapp_operadora = getattr(profile, "whatsapp", "")
    contract_info.email_operadora = profile.email
    contract_info.tipo = str(getattr(profile.kind, "value", profile.kind))
    contract_info.perfil_id = profile.id
    contract_info.perfil_nome = profile.name


def _pct_of(value: float, reference: float) -> float:
    """Percentual do valor de referência; 0 quando o plano não tem referência."""
    return (value / reference) * 100 if reference else 0.0


# Dados extras do laudo fornecidos por quem dispara a exportação (TUI):
# ``target_rows``, ``usage_bytes``, ``has_data``, ``link_mbps``,
# ``session_samples``, ``network_kind``, ``consumer_name``, ``consumer_document``.
_report_context: dict = {}
_context_lock = threading.Lock()


def set_report_context(**values) -> None:
    with _context_lock:
        _report_context.clear()
        _report_context.update(values)

# Histórico completo para relatório (sem limite de tamanho)
# Armazena TODAS as medições desde o início do teste
full_ping_history: list = []  # [(timestamp, local_ms, external_ms), ...]
full_speed_history: list = []  # [(timestamp, down, up, ping, provider, servidor), ...]
test_session_start: Optional[datetime.datetime] = None

# Protege full_ping_history e test_session_start contra acesso concorrente: a
# thread de monitoramento (loop do stalker ou worker da TUI) escreve enquanto a
# thread de exportação lê. Crítico sob free-threading (Python 3.14t), onde
# list.append e a iteração não são garantidamente atômicos.
_history_lock = threading.Lock()


def record_ping_sample(
    when: datetime.datetime,
    local_ms: Optional[float],
    ext_ms: Optional[float],
) -> None:
    """Registra uma amostra de ping no histórico completo de forma thread-safe."""
    global test_session_start
    with _history_lock:
        if test_session_start is None:
            test_session_start = when
        full_ping_history.append((when, local_ms, ext_ms))


def snapshot_ping_history() -> list:
    """Retorna uma cópia consistente do histórico de ping para leitura segura."""
    with _history_lock:
        return list(full_ping_history)


def save_prefs() -> None:
    """Persiste preferências relevantes para exportação em JSON."""
    try:
        prefs = {
            "allow_full_history_export": config.allow_full_history_export,
            "export_max_points": config.export_max_points,
        }
        os.makedirs(os.path.dirname(config.prefs_file), exist_ok=True)
        with open(config.prefs_file, "w", encoding="utf-8") as f:
            import json

            json.dump(prefs, f)
    except Exception:
        # Não falhar criticamente; apenas log em console
        try:
            console.print(f"[red]{t('stalker.warning_save_prefs')}[/]")
        except Exception:
            pass


def load_prefs() -> None:
    """Carrega preferências salvas, se o arquivo existir."""
    try:
        if os.path.exists(config.prefs_file):
            import json

            with open(config.prefs_file, "r", encoding="utf-8") as f:
                prefs = json.load(f)
                if "allow_full_history_export" in prefs:
                    config.allow_full_history_export = bool(
                        prefs["allow_full_history_export"]
                    )
                if "export_max_points" in prefs:
                    config.export_max_points = int(prefs["export_max_points"])
    except Exception:
        try:
            console.print(f"[red]{t('stalker.warning_load_prefs')}[/]")
        except Exception:
            pass


def set_allow_full_history_export(value: bool) -> None:
    """Define a flag e persiste em disco."""
    config.allow_full_history_export = bool(value)
    save_prefs()


def is_android():
    """Detecta se está rodando no Android (Termux)."""
    return "ANDROID_ROOT" in os.environ or "TERMUX_VERSION" in os.environ


def get_ping_command(host):
    """Retorna o comando de ping adequado para o SO."""
    system = platform.system().lower()
    if system == "windows":
        return ["ping", "-n", "1", "-w", "1000", host]
    else:
        return ["ping", "-c", "1", "-W", "1", host]


def parse_ping(output):
    """Extrai o tempo em ms da resposta do ping."""
    try:
        output_str = output.decode("utf-8", errors="ignore")
        match = re.search(r"(?:tempo|time)[=<]([\d\.]+)", output_str, re.IGNORECASE)
        if match:
            return float(match.group(1))
        return None
    except Exception:
        return None


def run_ping(host):
    """Executa o ping e retorna o tempo ou None se falhar."""
    if not str(host or "").strip():
        return None
    try:
        from monitor.ping_targets import PingStatus, probe_ping

        result = probe_ping(str(host), timeout_seconds=1.25)
        return result.latency_ms if result.status is PingStatus.SUCCESS else None
    except Exception:
        return None


def get_top_network_hogs():
    """Identifica os processos (Top 5) com mais conexões de rede ativas.

    NOTA: Usa conexões de rede reais em vez de I/O geral pra evitar
    falsos positivos como o Windows Defender (que faz muito I/O de disco).
    """
    procs = {}
    try:
        # Coletar conexões de rede ativas
        connections = psutil.net_connections(kind="inet")

        for conn in connections:
            # Só conta conexões estabelecidas ou em transferência
            if conn.status in ("ESTABLISHED", "SYN_SENT", "SYN_RECV"):
                pid = conn.pid
                if pid and pid > 0:
                    if pid not in procs:
                        try:
                            proc = psutil.Process(pid)
                            procs[pid] = {
                                "name": proc.name(),
                                "connections": 0,
                                "bytes": 0,
                            }
                            # Tentar pegar I/O do processo (complementar)
                            try:
                                io = proc.io_counters()
                                if io:
                                    procs[pid]["bytes"] = io.read_bytes + io.write_bytes
                            except (psutil.AccessDenied, psutil.NoSuchProcess):
                                pass
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            continue
                    procs[pid]["connections"] += 1
    except (psutil.AccessDenied, PermissionError):
        # Fallback: usar método antigo se não tiver permissão
        return _get_top_network_hogs_fallback()
    except Exception:
        return _get_top_network_hogs_fallback()

    # Ordenar por conexões ativas, não por bytes totais
    result = [
        (
            pid,
            info["name"],
            info["connections"] * 1024 * 1024,
        )  # Multiplicar pra manter compatibilidade de display
        for pid, info in procs.items()
    ]
    result.sort(key=lambda x: x[2], reverse=True)
    return result[:5]


def _get_top_network_hogs_fallback():
    """Fallback usando I/O counters (menos preciso, usado quando sem permissão)."""
    procs = []
    try:
        for p in psutil.process_iter(["pid", "name", "io_counters"]):
            try:
                io = p.info["io_counters"]
                if io:
                    if hasattr(io, "read_bytes") and hasattr(io, "write_bytes"):
                        total_bytes = io.read_bytes + io.write_bytes
                    else:
                        total_bytes = 0
                    if hasattr(io, "other_bytes"):
                        total_bytes += io.other_bytes
                    if total_bytes > 0:
                        procs.append((p.info["pid"], p.info["name"], total_bytes))
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
    except Exception:
        pass

    procs.sort(key=lambda x: x[2], reverse=True)
    return procs[:5]


def analyze_lag_source(
    local_ms: Optional[float], ext_ms: Optional[float], threshold: int, procs: list
) -> tuple[str, str]:
    """Analisa a origem provável do lag com mais inteligência.

    Retorna: (suspeito, explicação)

    Lógica:
    - Se local_ms alto E ext_ms alto → Problema no roteador/rede interna
    - Se local_ms OK mas ext_ms alto → Problema no provedor/internet externa
    - Se local_ms alto mas ext_ms OK → Improvável (ext passa pelo local)
    - Se ambos timeout → Problema crítico no roteador ou cabo
    - Se tem processo com muitas conexões → Pode ser ele saturando
    """
    # Caso 1: Timeout total
    if local_ms is None and ext_ms is None:
        return (
            t("stalker.router_cable"),
            t("stalker.router_cable_desc"),
        )

    # Caso 2: Só gateway com timeout (crítico)
    if local_ms is None:
        return (
            t("stalker.router"),
            t("stalker.router_no_response"),
        )

    # Caso 3: Só externo com timeout
    if ext_ms is None:
        return (
            t("stalker.provider_dns"),
            t("stalker.provider_dns_desc"),
        )

    # Caso 4: Ambos acima do threshold
    local_lag = local_ms > threshold
    ext_lag = ext_ms > threshold

    if local_lag and ext_lag:
        # Se a diferença entre local e externo é pequena, provável roteador
        diff = abs(ext_ms - local_ms)
        if diff < 20:  # Menos de 20ms de diferença
            return (
                t("stalker.router"),
                t(
                    "stalker.router_overloaded",
                    local=f"{local_ms:.0f}",
                    ext=f"{ext_ms:.0f}",
                ),
            )
        else:
            # Grande diferença: pode ser tanto roteador quanto provedor
            return (
                t("stalker.router_provider"),
                t("stalker.compound_lag", local=f"{local_ms:.0f}"),
            )

    # Caso 5: Só externo com lag (local ok)
    if ext_lag and not local_lag:
        return (
            t("stalker.provider_route"),
            t("stalker.external_slow", local=f"{local_ms:.0f}"),
        )

    # Caso 6: Só local com lag (raro, já que ext passa por local)
    if local_lag and not ext_lag:
        return (
            t("stalker.router_fluctuation"),
            t("stalker.check_stability"),
        )

    # Caso 7: Tudo OK, mas ainda assim quer info
    if procs:
        top_proc = procs[0][1] if procs[0][1] else t("scanner.unknown")
        return t("stalker.ok_process", process=top_proc), t("stalker.ok_stable")

    return t("stalker.ok"), t("stalker.network_stable")


# --- Entrada de Teclado ---
# Debounce: evita múltiplas leituras acidentais
_last_key_time = 0.0
_KEY_COOLDOWN = 0.3  # 300ms cooldown entre teclas


def _flush_stdin():
    """Limpa completamente o buffer de entrada do teclado."""
    if platform.system().lower() == "windows":
        while msvcrt.kbhit():
            msvcrt.getch()
    else:
        import termios

        try:
            termios.tcflush(sys.stdin, termios.TCIFLUSH)
        except (termios.error, OSError):
            pass


def check_keyboard():
    """
    Verificação não-bloqueante de teclado com:
    - Filtragem de escape sequences
    - Debounce para evitar glitches
    - Flush do buffer
    """
    global _last_key_time

    # Debounce: ignorar teclas muito próximas
    current_time = time.time()
    if current_time - _last_key_time < _KEY_COOLDOWN:
        _flush_stdin()  # Limpar buffer mas não processar
        return None

    if platform.system().lower() == "windows":
        if msvcrt.kbhit():
            # Ler apenas o primeiro byte
            first_byte = msvcrt.getch()

            # Se é uma tecla especial (setas, F-keys), o primeiro byte é 0 ou 224
            # Precisamos consumir o segundo byte e ignorar
            if first_byte in (b"\x00", b"\xe0"):
                if msvcrt.kbhit():
                    msvcrt.getch()  # Consumir segundo byte da tecla especial
                return None

            # Limpar qualquer coisa extra no buffer
            _flush_stdin()

            try:
                key = first_byte.decode("utf-8", errors="ignore").lower()
                # Apenas aceitar caracteres ASCII simples (a-z, 0-9)
                if len(key) == 1 and key.isalnum():
                    _last_key_time = current_time  # Atualizar timestamp
                    return key
            except Exception:
                pass
            return None
    else:
        # Sistemas Unix-like
        if select.select([sys.stdin], [], [], 0)[0]:
            key = sys.stdin.read(1).lower()
            # Mesmo filtro para Unix
            if key.isalnum():
                _last_key_time = current_time
                return key
            return None
    return None


def handle_key(key: str) -> Optional[str]:
    """Processa entrada de teclado. Retorna mensagem para log ou None."""
    global show_help, running, config, port_scanner_state

    if key == "q":
        running = False
        return None
    elif key == "h":
        show_help = not show_help
        return f"[dim]{t('stalker.help_toggled')}[/]"
    elif key == "g":
        return prompt_change_gateway()
    elif key == "e":
        return prompt_change_external()
    elif key == "t":
        return prompt_change_threshold()
    elif key == "i":
        return prompt_change_interval()
    elif key == "x":
        return prompt_export_report()
    elif key == "p":
        config.show_ports = not config.show_ports
        status = (
            t("stalker.ports_enabled")
            if config.show_ports
            else t("stalker.ports_disabled")
        )
        return f"[yellow]{t('stalker.ports_panel', status=status)}[/]"
    elif key == "s":
        port_scanner_state = run_full_scan()
        return f"[green]{t('stalker.port_scan_updated', tcp=port_scanner_state.total_tcp, udp=port_scanner_state.total_udp)}[/]"
    elif key == "v":
        tester = get_speed_tester()
        if tester.prepare_single_test():
            config.show_speed = True
            threading.Thread(
                target=tester.run_once,
                kwargs={"prepared": True},
                daemon=True,
            ).start()
            return f"[cyan]{t('network.speed_started')}[/]"
        tester.cancel_current_test()
        return f"[yellow]{t('network.speed_cancelling')}[/]"
    elif key == "c":
        return prompt_change_contracted_speed()
    elif key == "f":
        # Alterna a preferência de exportação completa e persiste
        new_val = not config.allow_full_history_export
        set_allow_full_history_export(new_val)
        status = t("stalker.ports_enabled") if new_val else t("stalker.ports_disabled")
        return f"[yellow]{t('stalker.export_full_toggle', status=status, path=config.prefs_file)}[/]"
    return None


def prompt_change_gateway() -> str:
    """Altera IP do gateway (cicla entre valores comuns)."""
    common_gateways = ["192.168.1.1", "192.168.0.1", "192.168.18.1", "10.0.0.1"]
    try:
        current_idx = common_gateways.index(config.gateway_ip)
        config.gateway_ip = common_gateways[(current_idx + 1) % len(common_gateways)]
    except ValueError:
        config.gateway_ip = common_gateways[0]
    return f"[yellow]{t('stalker.gateway_changed', ip=config.gateway_ip)}[/]"


def prompt_change_external() -> str:
    """Cycle only through the user's persisted targets, never hidden defaults."""
    from cli.ui_shared import load_network_config, save_network_config
    from monitor.ping_targets import TargetSelection

    saved = load_network_config()
    selection = TargetSelection.from_config(saved)
    if not selection.targets:
        return f"[yellow]{t('network.choose_one_target')}[/]"
    ids = list(selection.selected_target_ids)
    try:
        current = ids.index(selection.primary_target_id)
    except ValueError:
        current = -1
    primary = ids[(current + 1) % len(ids)]
    saved["primary_target_id"] = primary
    save_network_config(saved)
    target = next(item for item in selection.targets if item.id == primary)
    config.external_ip = target.host
    return f"[yellow]{t('stalker.dns_changed', ip=config.external_ip)}[/]"


def prompt_change_threshold() -> str:
    """Cicla entre valores de threshold."""
    thresholds = [50, 100, 150, 200, 300]
    try:
        current_idx = thresholds.index(config.lag_threshold_ms)
        config.lag_threshold_ms = thresholds[(current_idx + 1) % len(thresholds)]
    except ValueError:
        config.lag_threshold_ms = thresholds[0]
    return f"[yellow]{t('stalker.threshold_changed', value=config.lag_threshold_ms)}[/]"


def prompt_change_interval() -> str:
    """Cicla entre valores de intervalo."""
    intervals = [0.5, 1.0, 2.0, 5.0]
    try:
        current_idx = intervals.index(config.interval)
        config.interval = intervals[(current_idx + 1) % len(intervals)]
    except ValueError:
        config.interval = intervals[0]
    return f"[yellow]{t('stalker.interval_changed', value=config.interval)}[/]"


def prompt_change_contracted_speed() -> str:
    """Cicla entre valores comuns de velocidade contratada no Brasil."""
    # Valores comuns de planos de internet no Brasil (Mbps)
    speeds = [
        (100, 50),  # 100 Mbps down / 50 Mbps up
        (200, 100),  # 200 Mbps down / 100 Mbps up
        (300, 150),  # 300 Mbps down / 150 Mbps up
        (500, 250),  # 500 Mbps down / 250 Mbps up
        (600, 300),  # 600 Mbps down / 300 Mbps up
        (1000, 500),  # 1 Gbps down / 500 Mbps up
    ]
    current = (
        speed_config.velocidade_contratada_down,
        speed_config.velocidade_contratada_up,
    )
    try:
        current_idx = speeds.index(current)
        new_speed = speeds[(current_idx + 1) % len(speeds)]
    except ValueError:
        new_speed = speeds[0]

    speed_config.velocidade_contratada_down = new_speed[0]
    speed_config.velocidade_contratada_up = new_speed[1]
    return f"[yellow]{t('stalker.contracted_speed_changed', down=new_speed[0], up=new_speed[1])}[/]"


def prompt_export_report(simulated_choice: str | None = None) -> str:
    """Prompts the user whether to export a full history report.

    Args:
        simulated_choice: Optional string for tests: 's' (yes), 'n' (no), 'sa' (yes + sempre salvar).

    Returns:
        A status message string to be logged/displayed.
    """
    # Contagem de pontos estimada
    _ping_snapshot = snapshot_ping_history()
    total_points = (
        len(_ping_snapshot) if _ping_snapshot else len(local_stats.timestamps)
    )
    # Mensagem de aviso
    warning = t("stalker.export_warning")

    # Usar escolha simulada (para testes)
    if simulated_choice is not None:
        choice = simulated_choice.lower()
    else:
        # Se já está marcado como permissivo, não perguntar
        if config.allow_full_history_export:
            msg = export_combined_report(full_history=True)
            return f"[cyan]{t('stalker.exporting_full_config')}[/] | {msg}"

        # Pergunta interativa simples (compatível Windows/Unix)
        try:
            if platform.system().lower() == "windows":
                print(
                    t(
                        "stalker.export_points_prompt",
                        points=total_points,
                        warning=warning,
                    ),
                    end=" ",
                )
                ch = msvcrt.getwch()
                print(ch)
                choice = ch.lower()
            else:
                print(
                    t(
                        "stalker.export_points_prompt",
                        points=total_points,
                        warning=warning,
                    ),
                    end=" ",
                )
                choice = sys.stdin.read(1).lower()
                print(choice)
        except Exception:
            choice = "n"

    if choice not in ("s", "y", "sa"):
        return f"[yellow]{t('stalker.export_cancelled')}[/]"

    # Se o usuário escolheu 'sa', persistir preferencia
    if choice == "sa":
        set_allow_full_history_export(True)

    # Confirmed: start export with full_history=True
    msg = export_combined_report(full_history=True)
    return f"[cyan]{t('stalker.exporting_full')}[/] | {msg}"


# --- Estado de Exportação em Background ---
_export_status = {"running": False, "message": None, "completed": False, "path": None}
_export_lock = threading.Lock()
_export_done_event = threading.Event()
_export_done_event.set()


def _has_persisted_evidence() -> bool:
    """Verifica se há evidência persistida para o perfil ativo antes de recusar exportação."""
    profile = contract_info.perfil
    if profile is not None and getattr(profile, "has_quota", False):
        return True
    try:
        from monitor.contract_compliance import evidence_window
        from monitor.data_usage import samples_for_report
        from monitor.outage_log import load_outages, load_quality_samples
        from monitor.tickets import load_tickets

        now = datetime.datetime.now()
        start, _end = evidence_window(profile, now)
        with _context_lock:
            session_samples = list(_report_context.get("session_samples") or ())
        if samples_for_report(profile, session_samples, now=now):
            return True
        if load_quality_samples(
            profile_id=profile.id if profile is not None else None,
            since=start,
        ):
            return True
        if load_outages(
            profile_id=profile.id if profile is not None else None,
            since=start,
            now=now,
        ):
            return True
        if profile is not None and load_tickets(profile_id=profile.id, since=start):
            return True
    except Exception:
        pass
    return False


def _generate_combined_pdf_worker(
    full_history: bool = False,
    output_dir: str | os.PathLike | None = None,
):
    """Worker que gera os CSVs e o laudo PDF completo em background."""
    global _export_status

    pdf_temp_path = ""
    try:
        from pathlib import Path

        out_dir = (Path(output_dir) if output_dir else Path("exports")).absolute()
        out_dir.mkdir(parents=True, exist_ok=True)
        now = datetime.datetime.now()
        timestamp = now.strftime("%Y%m%d_%H%M%S")

        pdf_path = out_dir / f"relatorio_formal_{timestamp}.pdf"
        pdf_temp = out_dir / f"relatorio_formal_{timestamp}.pdf.tmp"
        pdf_temp_path = str(pdf_temp)
        csv_ping_filename = str(out_dir / f"ping_history_{timestamp}.csv")
        csv_speed_filename = str(out_dir / f"speed_history_{timestamp}.csv")

        with _context_lock:
            ctx = dict(_report_context)

        # Snapshot consistente do histórico (thread-safe) ao invés do limitado
        _ping_snapshot = snapshot_ping_history()
        ping_data = (
            _ping_snapshot
            if _ping_snapshot
            else [
                (ts, local, ext)
                for ts, local, ext in zip(
                    local_stats.timestamps, local_stats.history, external_stats.history
                )
            ]
        )
        ping_total_count = len(ping_data)

        # Determinar se usaremos o histórico completo
        use_full = full_history or getattr(config, "allow_full_history_export", False)

        # Evitar arquivos enormes: reduzir amostragem se o histórico for muito grande
        MAX_PTS = int(getattr(config, "export_max_points", 5000))
        if not use_full and len(ping_data) > MAX_PTS:
            step = max(1, len(ping_data) // MAX_PTS)
            ping_data = ping_data[::step]

        # Exportar CSVs primeiro (histórico completo/amostrado)
        try:
            with open(csv_ping_filename, "w", encoding="utf-8") as f:
                f.write("timestamp,local_ms,external_ms,status_local,status_externo\n")
                for ts, local, ext in ping_data:
                    ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
                    local_val = f"{local:.1f}" if local is not None else "TIMEOUT"
                    ext_val = f"{ext:.1f}" if ext is not None else "TIMEOUT"
                    status_local = (
                        "TIMEOUT"
                        if local is None
                        else ("ALTO" if local > config.lag_threshold_ms else "OK")
                    )
                    status_ext = (
                        "TIMEOUT"
                        if ext is None
                        else ("ALTO" if ext > config.lag_threshold_ms else "OK")
                    )
                    f.write(
                        f"{ts_str},{local_val},{ext_val},{status_local},{status_ext}\n"
                    )
        except Exception:
            pass

        from monitor.contract_compliance import reference_for
        from monitor.contract_view import build_contract_panel, build_report
        from monitor.data_usage import get_usage_tracker, samples_for_report
        from monitor.netinfo import list_network_adapters
        from monitor.plan_profiles import SpeedSample, quota_status

        _live = get_speed_tester().stats
        _live_providers = list(getattr(_live, "history_providers", []))
        _session_net_kind = str(ctx.get("network_kind") or "")
        _session = [
            SpeedSample(
                timestamp=ts,
                down_mbps=down,
                up_mbps=up,
                provider=_live_providers[i] if i < len(_live_providers) else "",
                profile_id=contract_info.perfil_id,
                network_kind=_session_net_kind,
            )
            for i, (ts, down, up) in enumerate(
                zip(
                    list(_live.timestamps),
                    list(_live.history_down),
                    list(_live.history_up),
                )
            )
        ]
        # Preservar também session_samples já injetados via set_report_context
        extra_session = list(ctx.get("session_samples") or ())
        combined_session = [*extra_session, *_session]
        speed_samples = samples_for_report(
            contract_info.perfil, combined_session, now=now
        )
        if contract_info.perfil is None:
            speed_samples = [s for s in speed_samples if not s.profile_id]

        _preset, _reference = reference_for(contract_info.perfil)
        pct_medio = _reference.avg_min_pct
        pct_inst = _reference.instant_min_pct

        with _context_lock:
            _report_context["session_samples"] = combined_session

        speed_csv_samples = speed_samples
        if len(speed_csv_samples) > MAX_PTS:
            step = max(1, len(speed_csv_samples) // MAX_PTS)
            speed_csv_samples = speed_csv_samples[::step]

        if speed_csv_samples:
            try:
                with open(csv_speed_filename, "w", encoding="utf-8") as f:
                    f.write(
                        "timestamp,download_mbps,upload_mbps,contrato_down,contrato_up,"
                        "pct_down,pct_up,status_ref_media,status_ref_instantanea,meio\n"
                    )
                    for sample in speed_csv_samples:
                        ts_str = sample.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                        down = sample.down_mbps
                        up = sample.up_mbps
                        pct_down = _pct_of(down, contract_info.velocidade_down_mbps)
                        pct_up = _pct_of(up, contract_info.velocidade_up_mbps)
                        _checks = [
                            pct
                            for pct, ref in (
                                (pct_down, contract_info.velocidade_down_mbps),
                                (pct_up, contract_info.velocidade_up_mbps if up > 0 else 0),
                            )
                            if ref
                        ]
                        if not _checks or not _preset.verdict:
                            status_medio = status_instant = "SEM_REFERENCIA"
                        else:
                            status_medio = (
                                "OK" if min(_checks) >= pct_medio else "ABAIXO"
                            )
                            status_instant = (
                                "OK" if min(_checks) >= pct_inst else "ABAIXO"
                            )
                        f.write(
                            f"{ts_str},{down:.2f},{up:.2f},"
                            f"{contract_info.velocidade_down_mbps},{contract_info.velocidade_up_mbps},"
                            f"{pct_down:.1f},{pct_up:.1f},{status_medio},{status_instant},"
                            f"{sample.network_kind or 'desconhecido'}\n"
                        )
            except Exception:
                pass

        profile = contract_info.perfil
        usage_bytes = ctx.get("usage_bytes")
        if profile is not None and getattr(profile, "has_quota", False) and usage_bytes is None:
            try:
                usage_bytes = get_usage_tracker().cycle_bytes(profile, now.date())
            except Exception:
                usage_bytes = 0
        link_mbps = float(ctx.get("link_mbps") or 0.0)

        adapters = list_network_adapters()
        evidence = None
        panel = None
        if profile is not None:
            evidence = build_report(
                profile,
                session_samples=combined_session,
                usage_bytes=usage_bytes,
                link_mbps=link_mbps,
                now=now,
            )
            panel = build_contract_panel(
                profile,
                evidence.report,
                current_medium=_session_net_kind,
                adapters=adapters,
            )

        q_status = None
        if profile is not None and getattr(profile, "has_quota", False):
            q_status = quota_status(profile, int(usage_bytes or 0), now.date())

        from monitor.report_pdf import ReportPayload, build_consumer_report_pdf

        payload = ReportPayload(
            generated_at=now,
            profile=profile,
            evidence=evidence,
            panel=panel,
            speed_samples=speed_samples,
            ping_data=ping_data,
            gateway_ip=config.gateway_ip,
            external_ip=config.external_ip,
            lag_threshold_ms=config.lag_threshold_ms,
            network_label=contract_info.rede,
            network_kind=_session_net_kind,
            is_mobile=contract_info.tipo == "mobile",
            consumer_name=str(ctx.get("consumer_name") or ""),
            consumer_document=str(ctx.get("consumer_document") or ""),
            target_rows=list(ctx.get("target_rows") or ()),
            quota_status=q_status,
            quota_measured_bytes=int(usage_bytes or 0),
            adapters=adapters,
            session_start=test_session_start,
            ping_total_count=ping_total_count,
        )

        _out, pdf_warnings = build_consumer_report_pdf(payload, pdf_temp)
        if not pdf_temp.is_file() or pdf_temp.stat().st_size == 0:
            raise RuntimeError("Arquivo PDF gerado inválido/zerado")
        os.replace(pdf_temp, pdf_path)

        extra_note = ""
        if "matplotlib" in pdf_warnings:
            extra_note = f" ({t('pdf.no_matplotlib_note')})"

        with _export_lock:
            _export_status["message"] = (
                f"[green]✅ Relatório exportado: {pdf_path}{extra_note}[/]"
            )
            _export_status["path"] = str(pdf_path)
            _export_status["completed"] = True
            _export_status["running"] = False

    except ImportError as e:
        missing_name = str(e)
        if "reportlab" in missing_name.lower():
            msg = f"[yellow]⚠ {t('pdf.missing_reportlab_status')} ({e}); CSVs exportados.[/]"
        else:
            msg = f"[yellow]⚠ Dependência ausente para PDF ({e}); CSVs exportados.[/]"
        with _export_lock:
            _export_status["message"] = msg
            _export_status["path"] = None
            _export_status["completed"] = True
            _export_status["running"] = False
    except Exception as e:
        # Registrar traceback em arquivo de log persistente
        try:
            err_dir = os.path.dirname(config.export_error_log)
            if err_dir:
                os.makedirs(err_dir, exist_ok=True)
            import traceback

            with open(config.export_error_log, "a", encoding="utf-8") as logf:
                logf.write(f"\n--- {datetime.datetime.now().isoformat()} ---\n")
                logf.write(traceback.format_exc())
        except Exception:
            pass

        with _export_lock:
            _export_status["message"] = (
                f"[red]❌ Erro ao gerar relatório: {str(e)[:200]}[/]"
            )
            _export_status["path"] = None
            _export_status["completed"] = True
            _export_status["running"] = False
    finally:
        if pdf_temp_path and os.path.exists(pdf_temp_path):
            try:
                os.remove(pdf_temp_path)
            except OSError:
                pass
        _export_done_event.set()


def export_combined_report(
    full_history: bool = False,
    output_dir: str | os.PathLike | None = None,
) -> str:
    """Inicia exportação do relatório combinado em thread separada.

    Args:
        full_history: Se True, tenta exportar todo o histórico sem downsampling.
        output_dir: Pasta de destino opcional (padrão ``exports``).
    """
    global _export_status

    with _export_lock:
        if _export_status["running"]:
            return f"[yellow]{t('stalker.export_already_running')}[/]"

        with _context_lock:
            has_ctx_data = bool(
                _report_context.get("has_data")
                or _report_context.get("target_rows")
                or _report_context.get("session_samples")
            )

        # Verificar se há dados para exportar (inclui evidências persistidas do plano)
        if (
            not local_stats.history
            and not snapshot_ping_history()
            and get_speed_tester().stats.test_count == 0
            and not has_ctx_data
            and not _has_persisted_evidence()
        ):
            return f"[yellow]{t('stalker.export_no_data')}[/]"

        _export_status["running"] = True
        _export_status["completed"] = False
        _export_status["message"] = None
        _export_status["path"] = None
        _export_done_event.clear()

    # Iniciar thread de exportação
    export_thread = threading.Thread(
        target=_generate_combined_pdf_worker,
        args=(full_history, os.path.abspath(output_dir or "exports")),
        daemon=True,
    )
    export_thread.start()

    if full_history:
        return f"[cyan]{t('stalker.export_pdf_full_bg')}[/]"
    return f"[cyan]{t('stalker.export_pdf_bg')}[/]"


def wait_for_export(timeout: float = 15.0) -> bool:
    """Aguarda a conclusão da exportação em andamento (``True`` se finalizou)."""
    return _export_done_event.wait(timeout=max(0.0, float(timeout)))


def get_last_export_path() -> Optional[str]:
    """Caminho do último PDF gerado nesta sessão (None se falhou ou não houve)."""
    with _export_lock:
        return _export_status.get("path")


def is_export_running() -> bool:
    with _export_lock:
        return bool(_export_status["running"])


def get_export_status() -> Optional[str]:
    """Retorna status da exportação se completada."""
    global _export_status

    with _export_lock:
        if _export_status["completed"]:
            msg = _export_status["message"]
            _export_status["completed"] = False
            _export_status["message"] = None
            return msg
    return None


# --- Gráfico ASCII ---
def make_ascii_graph(
    stats: PingStats, width: int = 40, height: int = 8, label: str = ""
) -> str:
    """Cria gráfico ASCII de linha a partir do histórico de ping."""
    history = list(stats.history)
    if not history:
        return " " * width

    # Filtrar valores None, substituir por 0 para exibição
    values = [v if v is not None else 0 for v in history[-width:]]
    if not values:
        return " " * width

    # Normalizar para altura
    max_val = max(max(values), config.lag_threshold_ms * 1.5) if values else 100

    chars = "▁▂▃▄▅▆▇█"

    result = []
    for v in values:
        if v == 0:
            result.append(" ")
        else:
            # Normalizar para faixa 0-7
            normalized = min(7, int((v / max_val) * 7))
            result.append(chars[normalized])

    # Preencher até largura
    graph_line = "".join(result).ljust(width)

    # Adicionar linha de stats
    if stats.min_ms is not None:
        stats_line = t(
            "stalker.graph_stats", min=stats.min_ms, max=stats.max_ms, avg=stats.avg_ms
        )
    else:
        stats_line = t("stalker.graph_waiting")

    return f"{label}\n{graph_line}\n[dim]{stats_line}[/]"


# --- Componentes da Interface ---
def make_header():
    """Cria o cabeçalho do dashboard."""
    os_name = platform.system()
    if is_android():
        os_name = "Android (Termux)"

    current_time = datetime.datetime.now().strftime("%H:%M:%S")
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")

    # Informações de portas
    ports_info = (
        f"TCP:{port_scanner_state.total_tcp} UDP:{port_scanner_state.total_udp}"
    )

    grid = Table.grid(expand=True)
    grid.add_column(justify="center", ratio=1)
    grid.add_row(
        f"[b bold cyan]{t('stalker.header_title')}[/]  [dim]|  {current_date} {current_time}[/]"
    )
    grid.add_row(
        f"[dim]{t('stalker.header_info', os=os_name, gateway=config.gateway_ip, dns=config.external_ip, ports=ports_info, threshold=config.lag_threshold_ms)}[/]"
    )
    grid.add_row(f"[dim italic]{t('stalker.header_keys')}[/]")
    return Panel(grid, style="white on blue")


def make_ping_table(local_ms, ext_ms, threshold, additional_rows=()):
    """Cria a tabela de status dos Pings."""
    table = Table(expand=True, box=box.ROUNDED)
    table.add_column(t("stalker.ping_destination"), justify="center")
    table.add_column(t("stalker.ping_ms"), justify="center")
    table.add_column(t("stalker.ping_status"), justify="center")

    # Formatação Local
    if local_ms is None:
        local_display = t("stalker.timeout")
        local_style = "bold white on red"
        local_status = t("stalker.critical")
    else:
        local_display = f"{local_ms:.1f} ms"
        if local_ms > threshold:
            local_style = "bold red"
            local_status = t("stalker.lag_local")
        else:
            local_style = "green"
            local_status = "OK"

    # Formatação Externa
    if ext_ms is None:
        ext_display = t("stalker.timeout")
        ext_style = "bold white on red"
        ext_status = t("stalker.critical")
    else:
        ext_display = f"{ext_ms:.1f} ms"
        if ext_ms > threshold:
            ext_style = "bold red"
            ext_status = t("stalker.lag_external")
        else:
            ext_style = "green"
            ext_status = "OK"

    table.add_row(
        f"Gateway ({config.gateway_ip})",
        Text(local_display, style=local_style),
        Text(local_status, style=local_style),
    )
    table.add_row(
        f"DNS ({config.external_ip})",
        Text(ext_display, style=ext_style),
        Text(ext_status, style=ext_style),
    )
    for label, host, latency, status in additional_rows:
        if latency is None:
            display = t("stalker.timeout")
            style = "yellow" if status == "icmp_filtered" else "bold white on red"
        else:
            display = f"{latency:.1f} ms"
            style = "bold red" if latency > threshold else "green"
        table.add_row(
            f"{label} ({host})",
            Text(display, style=style),
            Text(status, style=style),
        )

    return Panel(table, title=t("stalker.connection_status"), border_style="cyan")


def make_graph_panel():
    """Cria painel com ambos os gráficos de ping mostrando info de tempo."""
    local_graph = make_ascii_graph(
        local_stats, width=config.graph_width, label="[cyan]Gateway[/]"
    )
    ext_graph = make_ascii_graph(
        external_stats,
        width=config.graph_width,
        label=f"[orange1]{t('stalker.graph_external')}[/]",
    )

    # Info de intervalo de tempo
    if local_stats.start_time:
        start_str = local_stats.start_time.strftime("%H:%M:%S")
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        time_info = f"[dim]{start_str} → {now_str}[/]"
    else:
        time_info = f"[dim]{t('stalker.graph_waiting')}[/]"

    # Indicador de linha de threshold
    threshold_info = (
        f"[red]{t('stalker.graph_threshold', threshold=config.lag_threshold_ms)}[/]"
    )

    content = Text.from_markup(
        f"{time_info}\n\n{local_graph}\n\n{ext_graph}\n\n{threshold_info}"
    )
    return Panel(content, title=t("stalker.graph_title"), border_style="magenta")


def make_process_table(procs):
    """Cria a tabela de processos suspeitos."""
    table = Table(expand=True, box=box.SIMPLE_HEAD)
    table.add_column("PID", style="dim", width=8)
    table.add_column(t("stalker.process_col"), style="bold yellow")
    table.add_column(t("stalker.total_usage_mb"), justify="right", style="magenta")

    if not procs:
        if is_android():
            table.add_row("-", f"[dim]{t('stalker.no_access_root')}[/]", "-")
        else:
            table.add_row("-", f"[dim]{t('stalker.no_traffic')}[/]", "-")
    else:
        for pid, name, bytes_total in procs:
            mb = bytes_total / (1024 * 1024)
            proc_name = name if name else t("stalker.unknown_process")
            table.add_row(str(pid), proc_name, f"{mb:.2f} MB")

    return Panel(table, title=t("stalker.process_table_title"), border_style="yellow")


def make_ports_panel():
    """Cria painel de portas TCP em listening."""
    table = Table(expand=True, box=box.SIMPLE_HEAD)
    table.add_column(
        t("stalker.ports_col"), style="bold yellow", width=8, justify="center"
    )
    table.add_column(t("stalker.process_short_col"), style="bold green")
    table.add_column(t("stalker.address_col"), style="dim", width=10)

    # Mostrar no máximo 8 portas
    ports_to_show = port_scanner_state.listening_tcp[:8]

    if not ports_to_show:
        table.add_row("-", f"[dim]{t('stalker.no_ports_found')}[/]", "-")
    else:
        for port_info in ports_to_show:
            endereco = port_info.endereco if port_info.endereco != "Todas" else "*"
            table.add_row(str(port_info.porta), port_info.processo[:20], endereco[:10])

    # Info adicional
    total = len(port_scanner_state.listening_tcp)
    extra_info = f" (+{total - 8})" if total > 8 else ""

    last_scan = port_scanner_state.last_scan_time or "N/A"

    return Panel(
        table,
        title=t(
            "stalker.ports_title", total=total, extra=extra_info, last_scan=last_scan
        ),
        border_style="green",
    )


def make_connections_panel():
    """Cria painel de processos com mais conexões."""
    table = Table(expand=True, box=box.SIMPLE_HEAD)
    table.add_column(t("stalker.process_col"), style="bold cyan")
    table.add_column(
        t("stalker.connections_col"), style="bold yellow", justify="center", width=8
    )
    table.add_column(t("stalker.ram_col"), style="dim", justify="right", width=8)

    connections = port_scanner_state.top_connections[:5]

    if not connections:
        table.add_row(f"[dim]{t('stalker.waiting_scan')}[/]", "-", "-")
    else:
        for proc in connections:
            ram_str = f"{proc.memoria_mb:.0f}MB" if proc.memoria_mb > 0 else "N/A"
            table.add_row(proc.nome[:18], str(proc.conexoes), ram_str)

    return Panel(
        table,
        title=t(
            "stalker.connections_title", count=port_scanner_state.total_established
        ),
        border_style="cyan",
    )


def make_speed_panel():
    """Cria painel de velocidade mostrando todos provedores em tempo real."""
    try:
        tester = get_speed_tester()
        snapshot = tester.get_stats_snapshot()

        table = Table(expand=True, box=box.ROUNDED)
        table.add_column(t("stalker.speed_provider"), style="bold cyan", width=12)
        table.add_column(t("stalker.speed_download"), justify="center", width=10)
        table.add_column(t("stalker.speed_upload"), justify="center", width=10)
        table.add_column(t("stalker.speed_ping"), justify="center", width=8)

        results_by_provider = snapshot.get("results_by_provider", {})
        is_testing = snapshot.get("is_testing", False)

        # Mostrar resultados de cada provedor
        if results_by_provider:
            for provider_name, result in results_by_provider.items():
                try:
                    down_mbps = float(result.download_mbps)
                    up_mbps = float(result.upload_mbps)
                    ping_ms = float(result.ping_ms)
                except (ValueError, TypeError, AttributeError):
                    continue

                # Verificar compliance
                min_down = speed_config.velocidade_contratada_down * (
                    speed_config.percentual_minimo / 100
                )
                min_up = speed_config.velocidade_contratada_up * (
                    speed_config.percentual_minimo / 100
                )

                down_ok = down_mbps >= min_down
                up_ok = up_mbps >= min_up

                down_style = "green" if down_ok else "bold red"
                up_style = "green" if up_ok else "bold red"

                # Nome curto do provedor
                short_name = str(provider_name)[:11]

                table.add_row(
                    short_name,
                    f"[{down_style}]{down_mbps:.0f} Mbps[/]",
                    f"[{up_style}]{up_mbps:.0f} Mbps[/]",
                    f"{ping_ms:.0f}ms",
                )

        # Se estiver testando, mostrar progresso em tempo real
        if is_testing:
            current_provider = snapshot.get("current_provider", "")
            progress_mbps = snapshot.get("progress_mbps", 0.0)
            progress_phase = snapshot.get("progress_phase", "")

            if current_provider:
                # Mostrar velocidade em tempo real se disponível
                if progress_mbps > 0 and progress_phase == "download":
                    table.add_row(
                        f"[yellow]{current_provider[:11]}[/]",
                        f"[yellow]{progress_mbps:.0f} Mbps[/]",
                        f"[dim]{t('stalker.speed_downloading')}[/]",
                        "[dim]...[/]",
                    )
                elif progress_phase == "upload":
                    table.add_row(
                        f"[yellow]{current_provider[:11]}[/]",
                        "[dim]ok[/]",
                        f"[yellow]{t('stalker.speed_uploading')}[/]",
                        "[dim]...[/]",
                    )
                else:
                    table.add_row(
                        f"[yellow]{current_provider[:11]}[/]",
                        f"[dim]{t('stalker.speed_connecting')}[/]",
                        "[dim]...[/]",
                        "[dim]...[/]",
                    )
            else:
                table.add_row(
                    "[yellow]...[/]",
                    f"[dim]{t('stalker.speed_starting')}[/]",
                    "[dim]...[/]",
                    "[dim]...[/]",
                )
        elif not results_by_provider:
            if snapshot.get("last_error"):
                error_msg = str(snapshot.get("last_error", t("stalker.speed_error")))[
                    :20
                ]
                table.add_row("-", f"[red]{error_msg}[/]", "-", "-")
            else:
                table.add_row(
                    "[dim]...[/]",
                    f"[dim]{t('stalker.speed_waiting')}[/]",
                    "[dim]...[/]",
                    "[dim]...[/]",
                )

        test_count = snapshot.get("test_count", 0)
        num_providers = len(results_by_provider)

        return Panel(
            table,
            title=t("stalker.speed_title", providers=num_providers, tests=test_count),
            subtitle=f"[dim]{t('stalker.speed_subtitle', down=speed_config.velocidade_contratada_down, up=speed_config.velocidade_contratada_up, min=speed_config.percentual_minimo)}[/]",
            border_style="magenta",
        )
    except Exception as e:
        return Panel(
            f"[red]{t('stalker.speed_error')}: {str(e)[:30]}[/]",
            title=t("stalker.speed_title_error"),
            border_style="red",
        )


def make_log_panel(log_events):
    """Cria o painel de histórico de alertas."""
    lines = []
    for line in log_events:
        lines.append(Text.from_markup(line))

    # Juntar com newlines criando um grupo renderizável
    content = Text()
    for i, line in enumerate(lines):
        content.append_text(line)
        if i < len(lines) - 1:
            content.append("\n")

    return Panel(content, title=t("stalker.log_title"), border_style="red")


def make_help_panel():
    """Cria painel de ajuda com atalhos de teclado."""
    help_text = t("stalker.help_text")
    return Panel(
        Text.from_markup(help_text), title=t("stalker.help_title"), border_style="green"
    )


def main(external_console: Console | None = None):
    global running, show_help, port_scanner_state, scan_counter, console

    if external_console is not None:
        console = external_console

    # The Rich fallback consumes the same consented schema-v3 selection.  It
    # never revives the former EC2 default or starts external traffic when the
    # onboarding was cancelled.
    from cli.ui_shared import load_network_config
    from monitor.ping_targets import TargetSelection

    network_config = load_network_config()
    selection = TargetSelection.from_config(network_config)
    if not selection.onboarding_completed or selection.primary_target is None:
        console.print(f"[yellow]{t('network.choose_one_target')}[/]")
        return
    config.gateway_ip = str(network_config.get("gateway_ip", "") or "").strip()
    config.external_ip = selection.primary_target.host
    config.lag_threshold_ms = int(network_config.get("lag_threshold_ms", 100) or 100)
    try:
        # Mesmo plano ativo da TUI: nada de contrato fixo no código.
        from monitor.netinfo import detect_active_network
        from monitor.plan_profiles import (
            apply_profile,
            profiles_from_prefs,
            select_profile,
        )

        _network = detect_active_network()
        _profile, _reason = select_profile(
            profiles_from_prefs(network_config.get("plan_profiles")),
            _network,
            str(network_config.get("active_profile_id", "") or ""),
        )
        apply_profile(_profile, _network)
    except Exception:
        pass

    route_available = False
    try:
        from monitor.network_diagnostics import collect_network_snapshot

        local_snapshot = collect_network_snapshot(timeout=2.5)
        route_available = local_snapshot.route_present and not local_snapshot.apipa
        if not config.gateway_ip and local_snapshot.default_gateway:
            config.gateway_ip = local_snapshot.default_gateway
    except Exception:
        route_available = bool(config.gateway_ip)

    from monitor.ping_scheduler import PingScheduler
    from monitor.ping_targets import PingTarget, TargetCategory

    gateway_target = None
    if config.gateway_ip:
        try:
            gateway_target = PingTarget(
                "gateway",
                t("stalker.graph_gateway"),
                config.gateway_ip,
                TargetCategory.GATEWAY,
                ephemeral=True,
            )
        except ValueError:
            gateway_target = None
    ping_scheduler = PingScheduler()
    ping_scheduler.configure(selection, gateway_target=gateway_target)
    ping_scheduler.set_route_available(route_available)
    latest_targets = {}

    # Reset state so stalker can be re-entered from the main menu
    running = True
    show_help = False
    scan_counter = 0

    # Layout Principal
    layout = Layout()

    log_events = deque(maxlen=config.history_size)
    log_events.append(f"[dim]{t('stalker.monitoring_started')}[/]")

    if is_android():
        log_events.append(f"[yellow]{t('stalker.android_detected')}[/]")

    # Scan inicial de portas em background (não trava a inicialização)
    def _initial_port_scan():
        global port_scanner_state
        try:
            port_scanner_state = run_full_scan()
        except Exception:
            pass  # Silently fail, will show empty state

    threading.Thread(target=_initial_port_scan, daemon=True).start()
    log_events.append(f"[dim]{t('stalker.port_scan_bg')}[/]")

    log_events.append(f"[dim]{t('network.speed_start')} (V)[/]")

    with Live(layout, console=console, refresh_per_second=4, screen=True):
        while running:
            try:
                # Verificar entrada de teclado
                key = check_keyboard()
                if key:
                    msg = handle_key(key)
                    if msg:
                        log_events.append(
                            f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}"
                        )
                    if key == "e":
                        network_config = load_network_config()
                        selection = TargetSelection.from_config(network_config)
                        if selection.targets:
                            ping_scheduler.configure(
                                selection,
                                gateway_target=gateway_target,
                            )
                    elif key == "g":
                        try:
                            gateway_target = PingTarget(
                                "gateway",
                                t("stalker.graph_gateway"),
                                config.gateway_ip,
                                TargetCategory.GATEWAY,
                                ephemeral=True,
                            )
                            ping_scheduler.configure(
                                selection,
                                gateway_target=gateway_target,
                            )
                            ping_scheduler.set_route_available(True)
                        except ValueError:
                            ping_scheduler.set_route_available(False)

                # Verificar status da exportação em background
                export_msg = get_export_status()
                if export_msg:
                    log_events.append(
                        f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {export_msg}"
                    )

                start_time = datetime.datetime.now().strftime("%H:%M:%S")

                # 1. Scheduler compartilhado: gateway + até cinco destinos.
                accepted = ping_scheduler.poll()
                for result in accepted:
                    latest_targets[result.target_id] = result
                    value = result.latency_ms if result.success else None
                    if result.target_id == "gateway":
                        local_stats.add(value)
                    elif result.target_id == selection.primary_target_id:
                        external_stats.add(value)
                local_result = latest_targets.get("gateway")
                primary_result = latest_targets.get(selection.primary_target_id)
                local_ms = getattr(local_result, "latency_ms", None)
                ext_ms = getattr(primary_result, "latency_ms", None)
                if accepted:
                    record_ping_sample(datetime.datetime.now(), local_ms, ext_ms)
                additional_rows = []
                for target in selection.targets:
                    if target.id == selection.primary_target_id:
                        continue
                    result = latest_targets.get(target.id)
                    status = getattr(
                        getattr(result, "status", None), "value", "waiting"
                    )
                    additional_rows.append(
                        (
                            target.label,
                            target.host,
                            getattr(result, "latency_ms", None),
                            status,
                        )
                    )

                # 2. Verifica Processos de Rede
                procs = get_top_network_hogs()

                # 3. Scan de portas periódico
                scan_counter += 1
                if scan_counter >= config.port_scan_interval:
                    scan_counter = 0
                    try:
                        port_scanner_state = run_full_scan()
                    except Exception:
                        pass  # Silently fail port scan

                # 4. Lógica de Log e Alerta (com análise inteligente de origem)
                alert_triggered = False

                if local_ms and local_ms > config.lag_threshold_ms:
                    log_events.append(
                        f"[{start_time}] [bold red]{t('stalker.alert_local_lag', ms=local_ms)}[/]"
                    )
                    alert_triggered = True
                elif ext_ms and ext_ms > config.lag_threshold_ms:
                    log_events.append(
                        f"[{start_time}] [bold orange1]{t('stalker.alert_ext_lag', ms=ext_ms)}[/]"
                    )
                    alert_triggered = True
                elif local_ms is None or ext_ms is None:
                    log_events.append(
                        f"[{start_time}] [bold white on red]{t('stalker.alert_packet_loss')}[/]"
                    )
                    alert_triggered = True

                if alert_triggered:
                    # Usar análise inteligente de origem do lag
                    suspeito, explicacao = analyze_lag_source(
                        local_ms, ext_ms, config.lag_threshold_ms, procs
                    )
                    log_events.append(
                        f"   ↳ [bold yellow]{t('stalker.diagnostic')}[/] {suspeito}"
                    )
                    log_events.append(f"   ↳ [dim]{explicacao}[/]")

                    # Mostrar processo com mais conexões se houver (como info secundária)
                    if procs and not suspeito.startswith("🔌"):
                        top_hog = procs[0]
                        conns = top_hog[2] // (1024 * 1024)  # Número de conexões
                        hog_name = (
                            top_hog[1] if top_hog[1] else t("stalker.unknown_process")
                        )
                        log_events.append(
                            f"   ↳ [dim]{t('stalker.top_connections_log', name=hog_name, conns=conns)}[/]"
                        )

                # 5. Construir Layout
                if show_help:
                    layout.split_column(
                        Layout(name="header", size=5),
                        Layout(name="help", ratio=1),
                    )
                    layout["header"].update(make_header())
                    layout["help"].update(make_help_panel())
                else:
                    layout.split_column(
                        Layout(name="header", size=5),
                        Layout(name="body", ratio=1),
                        Layout(name="footer", size=10),
                    )

                    if config.show_ports:
                        # Layout com portas: 3 colunas
                        layout["body"].split_row(
                            Layout(name="left", ratio=1),
                            Layout(name="center", ratio=1),
                            Layout(name="right", ratio=1),
                        )
                        layout["left"].split_column(
                            Layout(name="ping_stats", ratio=1),
                            Layout(name="graph", ratio=2),
                        )
                        layout["center"].split_column(
                            Layout(name="processes", ratio=1),
                            Layout(name="speed", ratio=1)
                            if config.show_speed
                            else Layout(name="processes_only", ratio=1),
                        )
                        if config.show_speed:
                            layout["processes"].update(make_process_table(procs))
                            layout["speed"].update(make_speed_panel())
                        else:
                            layout["center"].update(make_process_table(procs))
                        layout["right"].split_column(
                            Layout(name="ports", ratio=1),
                            Layout(name="connections", ratio=1),
                        )
                        layout["ports"].update(make_ports_panel())
                        layout["connections"].update(make_connections_panel())
                    else:
                        # Layout sem portas: 2 colunas
                        layout["body"].split_row(
                            Layout(name="left", ratio=1),
                            Layout(name="center", ratio=1),
                        )
                        layout["left"].split_column(
                            Layout(name="ping_stats", ratio=1),
                            Layout(name="graph", ratio=2),
                        )
                        if config.show_speed:
                            layout["center"].split_column(
                                Layout(name="processes", ratio=1),
                                Layout(name="speed", ratio=1),
                            )
                            layout["processes"].update(make_process_table(procs))
                            layout["speed"].update(make_speed_panel())
                        else:
                            layout["center"].update(make_process_table(procs))

                    layout["header"].update(make_header())
                    layout["ping_stats"].update(
                        make_ping_table(
                            local_ms,
                            ext_ms,
                            config.lag_threshold_ms,
                            additional_rows,
                        )
                    )
                    layout["graph"].update(make_graph_panel())
                    layout["footer"].update(make_log_panel(log_events))

                time.sleep(config.interval)

            except KeyboardInterrupt:
                break

    # Cleanup
    ping_scheduler.stop(wait=False)
    stop_continuous_testing()

    # Perguntar se usuário quer gerar relatório ao sair
    tester = get_speed_tester()
    if tester.stats.test_count > 0 or local_stats.history:
        try:
            choice = (
                console.input(f"\n[bold cyan]{t('stalker.ask_final_report')}[/]")
                .strip()
                .lower()
            )
        except Exception:
            choice = "n"

        if choice in ("s", "sim", "y", "yes"):
            console.print(f"\n[cyan]{t('stalker.generating_report')}[/]")
            export_combined_report()
            # Aguardar no máximo 3 segundos para o relatório ser gerado
            import time as time_module

            for _ in range(30):  # 30 x 0.1s = 3s máximo
                time_module.sleep(0.1)
                status = get_export_status()
                if status:
                    console.print(status)
                    break
        else:
            console.print(f"[dim]{t('stalker.report_skipped')}[/]")


# Carregar preferências salvas (se existirem)
load_prefs()

if __name__ == "__main__":
    main()
