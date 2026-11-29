"""Aba 'Câmeras' (descoberta/validação de câmeras IP·RTSP) para a TUI do Varedura.

Mixin com a UI e os workers, integrados no VareduraTextualApp. Toda a lógica
vive no pacote `rtsp/`; aqui ficam a composição das 4 sub-abas, os workers em
thread e a gamificação (radar/progresso/contador), com strings via i18n (t()).

Originalmente um app Textual standalone (scan_rsp); fundido como uma aba.
"""

from __future__ import annotations

import asyncio
import datetime
import inspect
import logging
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
from urllib.parse import quote, urlsplit, urlunsplit

from rich.markup import escape
from textual.app import ComposeResult, SuspendNotSupported
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.coordinate import Coordinate
from textual.timer import Timer
from textual.widgets import (
    Button,
    Collapsible,
    DataTable,
    Input,
    Label,
    ProgressBar,
    RadioButton,
    RadioSet,
    Static,
    TabbedContent,
    TabPane,
)
from textual.worker import WorkerState, get_current_worker

from i18n import t

_log = logging.getLogger("varedura.cameras")
_BACKEND_LOADED = False
_UNLOADED = object()

# Stable monkeypatch/introspection surface without importing the RTSP backend.
# Explicit declarations also let static analysers see every lazily-bound name.
Par = _UNLOADED
adicionar_par = _UNLOADED
carregar_conhecidos = _UNLOADED
carregar_lista = _UNLOADED
carregar_vault = _UNLOADED
combinar_credenciais = _UNLOADED
esquecer_ip = _UNLOADED
remover_par = _UNLOADED
resolver_ip = _UNLOADED
salvar_vault = _UNLOADED
geolocalizar = _UNLOADED
ARQUIVO_LOG = _UNLOADED
Pino = _UNLOADED
cor_para = _UNLOADED
render_mapa = _UNLOADED
caminhos_conhecidos = _UNLOADED
detectar_redes = _UNLOADED
TIPO_CAMERA = _UNLOADED
TIPO_REDE = _UNLOADED
Regiao = _UNLOADED
adicionar_regiao = _UNLOADED
carregar_regioes = _UNLOADED
remover_regiao = _UNLOADED
salvar_regioes = _UNLOADED
escanear_portas_camera = _UNLOADED
escanear_rede = _UNLOADED
hosts_da_faixa = _UNLOADED
normalizar_faixa = _UNLOADED
testar_porta = _UNLOADED
testar_rtsp = _UNLOADED
abrir_stream = _UNLOADED
descobrir_stream = _UNLOADED
detectar_player = _UNLOADED
erro_se_morreu = _UNLOADED
validar_stream = _UNLOADED
ERRO_AUTH = _UNLOADED
ERRO_BLOQUEIO = _UNLOADED
ERRO_FERRAMENTA = _UNLOADED
ERRO_REDE = _UNLOADED
comando_mpv_terminal = _UNLOADED
capturar_e_abrir_snapshot = _UNLOADED
redact_sensitive = _UNLOADED
copy_to_clipboard = _UNLOADED
open_file_or_url = _UNLOADED


def _redact(value) -> str:
    if redact_sensitive is not _UNLOADED and callable(redact_sensitive):
        return redact_sensitive(value)
    return str(value)


def _worker_cancelled(stop_event: threading.Event | None = None) -> bool:
    if stop_event is not None and stop_event.is_set():
        return True
    try:
        worker = get_current_worker()
    except Exception:
        return False
    return bool(worker and worker.is_cancelled)


def _load_camera_backend() -> None:
    """Import RTSP discovery modules only when the Cameras tab is hydrated."""
    global _BACKEND_LOADED, _log
    if _BACKEND_LOADED:
        return
    from rtsp import credenciais, geo, log, mapa, paths, rede, regioes, scanner, video
    from varedura import termux_env

    exports = {
        "Par": credenciais.Par,
        "adicionar_par": credenciais.adicionar_par,
        "carregar_conhecidos": credenciais.carregar_conhecidos,
        "carregar_lista": credenciais.carregar_lista,
        "carregar_vault": credenciais.carregar_vault,
        "combinar_credenciais": credenciais.combinar_credenciais,
        "esquecer_ip": credenciais.esquecer_ip,
        "remover_par": credenciais.remover_par,
        "resolver_ip": credenciais.resolver_ip,
        "salvar_vault": credenciais.salvar_vault,
        "geolocalizar": geo.geolocalizar,
        "ARQUIVO_LOG": log.ARQUIVO_LOG,
        "redact_sensitive": log.redact_sensitive,
        "Pino": mapa.Pino,
        "cor_para": mapa.cor_para,
        "render_mapa": mapa.render,
        "caminhos_conhecidos": paths.caminhos,
        "detectar_redes": rede.detectar_redes,
        "TIPO_CAMERA": regioes.TIPO_CAMERA,
        "TIPO_REDE": regioes.TIPO_REDE,
        "Regiao": regioes.Regiao,
        "adicionar_regiao": regioes.adicionar_regiao,
        "carregar_regioes": regioes.carregar_regioes,
        "remover_regiao": regioes.remover_regiao,
        "salvar_regioes": regioes.salvar_regioes,
        "escanear_portas_camera": scanner.escanear_portas_camera,
        "escanear_rede": scanner.escanear_rede,
        "hosts_da_faixa": scanner.hosts_da_faixa,
        "normalizar_faixa": scanner.normalizar_faixa,
        "testar_porta": scanner.testar_porta,
        "testar_rtsp": scanner.testar_rtsp,
        "abrir_stream": video.abrir_stream,
        "descobrir_stream": video.descobrir_stream,
        "detectar_player": video.detectar_player,
        "erro_se_morreu": video.erro_se_morreu,
        "validar_stream": video.validar_stream,
        "ERRO_AUTH": video.ERRO_AUTH,
        "ERRO_BLOQUEIO": video.ERRO_BLOQUEIO,
        "ERRO_FERRAMENTA": video.ERRO_FERRAMENTA,
        "ERRO_REDE": video.ERRO_REDE,
        "comando_mpv_terminal": video.comando_mpv_terminal,
        "capturar_e_abrir_snapshot": video.capturar_e_abrir_snapshot,
        "copy_to_clipboard": termux_env.copy_to_clipboard,
        "open_file_or_url": termux_env.open_file_or_url,
    }
    for name, value in exports.items():
        if globals().get(name, _UNLOADED) is _UNLOADED:
            globals()[name] = value
    _log = log.obter_logger("cameras_tab")
    _BACKEND_LOADED = True


# Workers da aba ficam em grupos dedicados por operação para que `exclusive=True`
# não cancele workers de outras sub-abas nem do restante do app Varedura.
_GRUPO_SCAN = "cameras-scan"
_GRUPO_RTSP = "cameras-rtsp"
_GRUPO_PORTAS = "cameras-portas"
_GRUPO_CARDS = "cameras-cards"
_GRUPO_IO = "cameras-io"
_GRUPOS_CAMERAS = {
    _GRUPO_SCAN,
    _GRUPO_RTSP,
    _GRUPO_PORTAS,
    _GRUPO_CARDS,
    _GRUPO_IO,
}
_GRUPO = _GRUPO_SCAN

_RADAR_FRAMES = ["◜ ", " ◝", " ◞", "◟ "]

# CSS específico da aba. Os seletores de TIPO genéricos (DataTable, Input,
# Button) são escopados sob `#cameras` para não afetar o resto da TUI.
CAMERAS_CSS = """
#cameras { padding: 0; }
#cameras TabPane { padding: 0 1; }
Screen.bp-narrow #cameras TabPane { padding: 0; }

#cameras .aba-scroll,
#cameras .aba-pane {
    height: 1fr;
    overflow-y: auto;
    overflow-x: hidden;
    padding: 0;
}

#cameras .painel {
    background: $panel;
    border: round $primary;
    padding: 1 2;
    margin: 1 0 0 0;
    height: auto;
}
Screen.bp-narrow #cameras .painel {
    padding: 0 1;
    margin: 0 0 1 0;
}
#cameras .painel-titulo {
    width: 100%;
    height: auto;
    text-style: bold;
    color: $accent;
    margin-bottom: 1;
}
Screen.bp-narrow #cameras .painel-titulo { margin-bottom: 0; }

#cameras .rotulo {
    width: 100%;
    height: auto;
    color: $text-muted;
    text-style: bold;
    padding-left: 1;
}
Screen.bp-narrow #cameras .rotulo { padding-left: 0; }

#cameras .dica {
    width: 100%;
    height: auto;
    color: $text-muted;
    margin: 1 0 0 1;
}
Screen.bp-narrow #cameras .dica { margin: 0 0 0 1; }

#cameras .campo {
    height: auto;
    width: 1fr;
    min-width: 0;
    margin-right: 2;
}
#cameras .campo-curto {
    width: 14;
    min-width: 10;
}
#cameras .campo:last-of-type { margin-right: 0; }
#cameras Input { width: 100%; margin-top: 0; }

#cameras .linha {
    height: auto;
    width: 100%;
    margin-bottom: 1;
}
Screen.bp-narrow #cameras .linha {
    layout: vertical;
    height: auto;
    margin-bottom: 0;
}
Screen.bp-narrow #cameras .campo,
Screen.bp-narrow #cameras .campo-curto {
    width: 100%;
    min-width: 0;
    margin-right: 0;
    margin-bottom: 1;
}

#cameras Button {
    min-width: 0;
    height: auto;
    min-height: 3;
}
Screen.mobile-narrow #cameras Button {
    min-height: 1;
    height: auto;
    border: none;
    padding: 0 1;
}

#cameras .acoes { height: auto; margin-top: 1; width: 100%; }
#cameras .acoes Button { margin-right: 1; }
#cameras .acoes-1 { height: auto; margin-top: 1; width: 100%; }
#cameras .acoes-1 Button { width: 100%; margin-right: 0; }
#cameras .acoes-compact { margin-top: 0; margin-bottom: 1; }
#cameras .acoes-2 {
    layout: grid;
    grid-size: 2;
    grid-columns: 1fr;
    grid-gutter: 0 1;
    height: auto;
    margin-top: 1;
    width: 100%;
}
#cameras .acoes-2 Button { width: 100%; margin-right: 0; }
#cameras .acoes-3 {
    layout: grid;
    grid-size: 3;
    grid-columns: 1fr;
    grid-gutter: 0 1;
    height: auto;
    margin-top: 1;
    width: 100%;
}
#cameras .acoes-3 Button { width: 100%; margin-right: 0; }
Screen.bp-narrow #cameras .acoes-3 { grid-size: 1; grid-gutter: 1 0; }
Screen.mobile-narrow #cameras .acoes { layout: vertical; height: auto; }
Screen.mobile-narrow #cameras .acoes Button { width: 100%; margin-right: 0; margin-bottom: 1; }

#cameras Collapsible { margin: 1 0 0 0; padding-bottom: 0; height: auto; }
Screen.bp-narrow #cameras Collapsible { margin: 0 0 1 0; }
#cameras RadioSet { height: auto; width: 100%; margin-bottom: 1; }

#cameras DataTable {
    height: 1fr;
    width: 100%;
    margin: 1 0 1 0;
    border: round $primary-darken-2;
}
Screen.bp-narrow #cameras DataTable { margin: 0 0 1 0; }
#cameras DataTable > .datatable--header { text-style: bold; background: $primary-darken-2; }
#cameras DataTable > .datatable--cursor { background: $accent 40%; }
#rede-tabela { height: 12; min-height: 7; }
Screen.bp-narrow #rede-tabela { height: 10; min-height: 6; }
#portas-tabela { height: 1fr; min-height: 8; }

#rtsp-saida {
    background: $panel;
    border: round $primary-darken-2;
    margin: 1 0;
    padding: 1 2;
    width: 100%;
    height: auto;
    min-height: 4;
}
Screen.bp-narrow #rtsp-saida { padding: 0 1; }

#cameras .mapa {
    width: 100%;
    height: auto;
    border: round $primary-darken-2;
    padding: 0 1;
    margin: 0 0 1 0;
    color: $primary-darken-2;
}

#cameras .cards-rede {
    layout: vertical;
    height: auto;
    width: 100%;
}
#cameras .cards-rede.cols-2,
Screen.bp-wide #cameras .cards-rede {
    layout: grid;
    grid-size: 2;
    grid-columns: 1fr;
    grid-gutter: 1;
    height: auto;
}
#cameras .card-rede {
    width: 100%;
    min-width: 0;
    height: auto;
    min-height: 3;
    margin: 0 0 1 0;
    content-align: left middle;
    border: tall $primary;
}
#cameras .card-row {
    height: auto;
    min-height: 3;
    margin: 0 0 1 0;
    align-vertical: middle;
}
#cameras .card-row .card-regiao {
    width: 1fr;
    min-width: 0;
    height: auto;
    min-height: 3;
    margin: 0;
    content-align: left middle;
    border: tall $secondary;
}
#cameras .card-del {
    width: 5;
    min-width: 5;
    height: 3;
    min-height: 3;
    margin: 0 0 0 1;
    border: tall $error;
}
#cameras .cards-rede.cols-2 .card-rede,
#cameras .cards-rede.cols-2 .card-row,
Screen.bp-wide #cameras .cards-rede .card-rede,
Screen.bp-wide #cameras .cards-rede .card-row {
    margin: 0;
}
Screen.mobile-narrow #cameras .card-rede,
Screen.mobile-narrow #cameras .card-row .card-regiao {
    height: auto;
    min-height: 1;
    border: none;
    padding: 0 1;
}
Screen.mobile-narrow #cameras .card-row {
    height: auto;
    min-height: 1;
    margin: 0 0 1 0;
}
Screen.mobile-narrow #cameras .card-del {
    width: 3;
    min-width: 3;
    height: 1;
    min-height: 1;
    border: none;
    padding: 0;
    margin: 0 0 0 1;
}

#cameras .oculto { display: none; }

/* Aba credenciais: mobile-first em coluna única; 2 colunas em bp-wide (>= 112). */
#cred-layout {
    layout: vertical;
    height: 1fr;
    overflow-y: auto;
    overflow-x: hidden;
}
#cred-forms { width: 100%; height: auto; }
#cred-tables { width: 100%; height: auto; }
#cameras .cred-table-panel { height: auto; }
#cred-tabela, #cred-ips-tabela { height: 9; min-height: 6; margin: 1 0 0 0; }
Screen.bp-wide #cred-layout {
    layout: horizontal;
    overflow-y: hidden;
}
Screen.bp-wide #cred-forms {
    width: 44%;
    min-width: 46;
    max-width: 60;
    height: 1fr;
    overflow-y: auto;
    overflow-x: hidden;
    padding-right: 1;
}
Screen.bp-wide #cred-tables {
    width: 1fr;
    height: 1fr;
    overflow-y: auto;
    overflow-x: hidden;
}
Screen.bp-wide #cameras .cred-table-panel { height: 1fr; min-height: 12; }
Screen.bp-wide #cred-tabela,
Screen.bp-wide #cred-ips-tabela { height: 1fr; min-height: 6; }

#cameras .scan-feedback {
    height: auto;
    background: $panel;
    border: round $accent;
    padding: 1 2;
    margin: 1 0 0 0;
}
Screen.bp-narrow #cameras .scan-feedback {
    padding: 0 1;
    margin: 0 0 1 0;
}
#radar { color: $accent; text-style: bold; width: 100%; height: auto; }
#rede-progress { width: 100%; margin: 1 0; }
#rede-contador { color: $success; text-style: bold; width: 100%; height: auto; }
"""


def _campo(rotulo: str, *, classes: str = "campo", **input_kwargs) -> Vertical:
    """Um campo de formulário: rótulo em cima, input embaixo."""
    with Vertical(classes=classes) as wrap:
        yield Label(rotulo, classes="rotulo")
        yield Input(**input_kwargs)
    return wrap


# Código do diálogo nativo de "Abrir arquivo" (roda num subprocesso isolado para
# não conflitar com o loop/terminal do Textual). argv: título, rótulo .txt, todos.
_DIALOGO_CODE = (
    "import sys, tkinter, tkinter.filedialog as fd\n"
    "r = tkinter.Tk(); r.withdraw()\n"
    "try:\n"
    "    r.attributes('-topmost', True)\n"
    "except Exception:\n"
    "    pass\n"
    "p = fd.askopenfilename(title=sys.argv[1], "
    "filetypes=[(sys.argv[2], '*.txt'), (sys.argv[3], '*.*')])\n"
    "r.destroy()\n"
    "sys.stdout.write(p or '')\n"
)


def _escolher_arquivo_txt(
    titulo: str, rotulo_txt: str, rotulo_todos: str
) -> tuple[str, bool]:
    """Abre o explorador de arquivos nativo e retorna (caminho, abriu_ok).

    caminho vazio = usuário cancelou. abriu_ok=False -> não foi possível abrir o
    diálogo (ex.: sem tkinter); o chamador cai no campo manual.
    """
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _DIALOGO_CODE, titulo, rotulo_txt, rotulo_todos],
            capture_output=True,
            text=True,
            timeout=300,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as exc:
        _log.warning("Falha ao abrir o explorador de arquivos: %s", exc)
        return "", False
    if proc.returncode != 0:
        _log.warning("Explorador retornou erro: %s", proc.stderr.strip())
        return "", False
    return proc.stdout.strip(), True


class ClickOpenDataTable(DataTable):
    """DataTable que abre a linha (RowSelected) com um ÚNICO clique.

    O DataTable padrão só seleciona no 2º clique numa linha (o 1º apenas move o
    cursor). Aqui um clique numa linha de dados já dispara a seleção, para que a
    câmera salva abra com um clique. Em qualquer imprevisto, cai no comportamento
    padrão.
    """

    async def _on_click(self, event) -> None:
        try:
            meta = event.style.meta
            row = meta.get("row", -1)
            if (
                self.show_cursor
                and self.cursor_type == "row"
                and "column" in meta
                and row is not None
                and row >= 0
            ):
                if getattr(event, "chain", 1) > 1:
                    event.stop()
                    event.prevent_default()
                    return
                self.cursor_coordinate = Coordinate(row, meta["column"])
                self._post_selected_message()
                self._scroll_cursor_into_view()
                event.stop()
                # Sem isto o _on_click do DataTable base também roda: como o
                # cursor já está na linha, ele dispara um 2º RowSelected e o
                # vídeo abria duas vezes (dois players na mesma câmera).
                event.prevent_default()
                return
        except Exception:
            pass
        await super()._on_click(event)


class CamerasMixin:
    """UI + workers da aba Câmeras, fundida no VareduraTextualApp."""

    # ------------------------------------------------------------------ #
    # Estado / ciclo de vida (chamados pelo app hospedeiro)              #
    # ------------------------------------------------------------------ #
    def _init_cameras_state(self) -> None:
        self._urls_rede: dict[str, str] = {}
        self._falhas_rede: dict[str, str] = {}
        self._players: list = []
        self._vault: list[Par] = []
        self._conhecidos: dict = {}
        self._redes: list = []
        self._regioes: list[Regiao] = []
        self._radar_timer: Timer | None = None
        self._radar_frame: int = 0
        self._cameras_encontradas: int = 0
        self._val_total: int = 0
        self._val_feita: int = 0
        self._itens_mapa: list[dict] = []
        self._ip_externo: str | None = None
        self._regiao_focada: int | None = None
        self._cameras_rendered: bool = False
        self._cam_state_lock = threading.RLock()
        self._scan_stop_event: threading.Event | None = None
        self._active_scan_worker = None
        self._render_cards_lock: asyncio.Lock | None = None
        self._cameras_unmounting: bool = False

    def _compose_cameras(self) -> ComposeResult:
        with TabbedContent(initial="tab-rede", id="cameras-subtabs"):
            # ---------- Aba principal: rede ----------
            with TabPane(t("rtsp.tab_rede"), id="tab-rede"):
                with VerticalScroll(classes="aba-scroll"):
                    with Container(classes="painel"):
                        yield Static(t("rtsp.rede_titulo"), classes="painel-titulo")
                        yield Container(id="cards-rede", classes="cards-rede")
                        with Collapsible(
                            title=t("rtsp.mapa_titulo"), collapsed=True, id="col-mapa"
                        ):
                            yield Static(id="mapa-mundi", classes="mapa")
                        with Collapsible(
                            title=t("rtsp.outras_redes"),
                            collapsed=True,
                            id="col-outras",
                            classes="oculto",
                        ):
                            yield Container(id="outras-redes", classes="cards-rede")
                        with Container(classes="acoes-2"):
                            yield Button(t("rtsp.btn_atualizar"), id="btn-rede-refresh")
                            yield Button(t("rtsp.btn_log"), id="btn-cam-log")
                        with Vertical(id="rede-manual", classes="oculto"):
                            yield from _campo(
                                t("rtsp.rede_manual"),
                                placeholder=t("rtsp.ph_rede_manual"),
                                id="rede-base",
                            )
                            with Container(classes="acoes-1"):
                                yield Button(
                                    t("rtsp.btn_varrer"), variant="primary", id="btn-rede"
                                )

                    with Vertical(id="scan-feedback", classes="scan-feedback oculto"):
                        yield Static("", id="radar")
                        yield ProgressBar(id="rede-progress", total=254, show_eta=False)
                        yield Static(t("rtsp.contador_cam", n=0), id="rede-contador")

                    yield Label(t("rtsp.dica_abrir"), classes="dica")
                    yield ClickOpenDataTable(
                        id="rede-tabela", cursor_type="row", zebra_stripes=True
                    )
                    with Container(classes="acoes-3", id="rede-acoes-cam"):
                        yield Button(t("rtsp.btn_snapshot"), id="btn-rede-snap")
                        yield Button(t("rtsp.btn_mpv_terminal"), id="btn-rede-mpv")
                        yield Button(t("rtsp.btn_copy_url"), id="btn-rede-copy")

                    with Collapsible(title=t("rtsp.add_regiao"), collapsed=True):
                        with Horizontal(classes="linha"):
                            yield from _campo(
                                t("rtsp.campo_rotulo"),
                                placeholder=t("rtsp.ph_rotulo"),
                                id="regiao-rotulo",
                            )
                            yield from _campo(
                                t("rtsp.campo_endereco"),
                                placeholder=t("rtsp.ph_endereco"),
                                id="regiao-endereco",
                            )
                            yield from _campo(
                                t("rtsp.campo_porta"),
                                classes="campo campo-curto",
                                placeholder=t("rtsp.ph_porta"),
                                id="regiao-porta",
                            )
                        with Horizontal(classes="linha"):
                            with RadioSet(id="regiao-tipo"):
                                yield RadioButton(
                                    t("rtsp.tipo_rede"), value=True, id="tipo-rede"
                                )
                                yield RadioButton(
                                    t("rtsp.tipo_camera"), id="tipo-camera"
                                )
                        with Container(classes="acoes-1"):
                            yield Button(
                                t("rtsp.add_regiao"),
                                variant="primary",
                                id="btn-regiao-add",
                            )
                    with Collapsible(title=t("rtsp.opcoes_avancadas"), collapsed=True):
                        with Horizontal(classes="linha"):
                            yield from _campo(
                                t("rtsp.campo_caminho"),
                                placeholder=t("rtsp.ph_auto"),
                                id="rede-path",
                            )
                            yield from _campo(
                                t("rtsp.campo_marca"),
                                placeholder=t("rtsp.ph_marca"),
                                id="rede-marca",
                            )
                        with Horizontal(classes="linha"):
                            yield from _campo(
                                t("rtsp.campo_usuario"),
                                placeholder=t("rtsp.ph_usuario"),
                                id="rede-user",
                            )
                            yield from _campo(
                                t("rtsp.campo_senha"),
                                placeholder=t("rtsp.ph_senha"),
                                password=True,
                                id="rede-pass",
                            )

            # ---------- Aba: RTSP único ----------
            with TabPane(t("rtsp.tab_rtsp"), id="tab-rtsp"):
                with VerticalScroll(classes="aba-scroll"):
                    with Container(classes="painel"):
                        yield Static(t("rtsp.rtsp_titulo"), classes="painel-titulo")
                        yield from _campo(
                            t("rtsp.campo_url"),
                            placeholder=t("rtsp.ph_url"),
                            id="rtsp-url",
                        )
                        with Horizontal(classes="linha"):
                            yield from _campo(
                                t("rtsp.campo_usuario"),
                                placeholder=t("rtsp.ph_usuario"),
                                id="rtsp-user",
                            )
                            yield from _campo(
                                t("rtsp.campo_senha"),
                                placeholder=t("rtsp.ph_senha"),
                                password=True,
                                id="rtsp-pass",
                            )
                        with Container(classes="acoes-2"):
                            yield Button(
                                t("rtsp.btn_testar"), variant="primary", id="btn-rtsp"
                            )
                            yield Button(
                                t("rtsp.btn_abrir_video"),
                                variant="success",
                                id="btn-rtsp-abrir",
                            )
                        with Container(classes="acoes-3"):
                            yield Button(t("rtsp.btn_snapshot"), id="btn-rtsp-snap")
                            yield Button(t("rtsp.btn_mpv_terminal"), id="btn-rtsp-mpv")
                            yield Button(t("rtsp.btn_copy_url"), id="btn-rtsp-copy")
                    yield Static("", id="rtsp-saida")

            # ---------- Aba: portas ----------
            with TabPane(t("rtsp.tab_portas"), id="tab-portas"):
                with Vertical(classes="aba-pane"):
                    with Container(classes="painel"):
                        yield Static(t("rtsp.portas_titulo"), classes="painel-titulo")
                        yield from _campo(
                            t("rtsp.campo_host"),
                            placeholder=t("rtsp.ph_host"),
                            id="portas-host",
                        )
                        with Container(classes="acoes-1"):
                            yield Button(
                                t("rtsp.btn_portas"), variant="primary", id="btn-portas"
                            )
                    yield DataTable(id="portas-tabela", zebra_stripes=True)

            # ---------- Aba: credenciais (responsiva: 1 col <112, 2 cols >=112) ----------
            with TabPane(t("rtsp.tab_cred"), id="tab-cred"):
                with Container(id="cred-layout"):
                    with Container(id="cred-forms"):
                        with Container(classes="painel"):
                            yield Static(t("rtsp.cred_titulo"), classes="painel-titulo")
                            with Horizontal(classes="linha"):
                                yield from _campo(
                                    t("rtsp.campo_usuario"),
                                    placeholder=t("rtsp.ph_usuario"),
                                    id="cred-user",
                                )
                                yield from _campo(
                                    t("rtsp.campo_senha"),
                                    placeholder=t("rtsp.ph_senha"),
                                    password=True,
                                    id="cred-pass",
                                )
                            with Container(classes="acoes-1"):
                                yield Button(
                                    t("rtsp.btn_add"),
                                    variant="primary",
                                    id="btn-cred-add",
                                )
                        with Container(classes="painel"):
                            yield Static(t("rtsp.imp_titulo"), classes="painel-titulo")
                            yield from _campo(
                                t("rtsp.imp_users"),
                                placeholder=t("rtsp.ph_imp"),
                                id="imp-users",
                            )
                            with Container(classes="acoes-1 acoes-compact"):
                                yield Button(
                                    t("rtsp.btn_browse_users"), id="btn-browse-users"
                                )
                            yield from _campo(
                                t("rtsp.imp_pass"),
                                placeholder=t("rtsp.ph_imp"),
                                id="imp-pass",
                            )
                            with Container(classes="acoes-1 acoes-compact"):
                                yield Button(
                                    t("rtsp.btn_browse_pass"), id="btn-browse-pass"
                                )
                            with Container(classes="acoes-1"):
                                yield Button(
                                    t("rtsp.btn_import"),
                                    variant="primary",
                                    id="btn-cred-import",
                                )
                    with Vertical(id="cred-tables"):
                        with Container(classes="painel cred-table-panel"):
                            yield Static(
                                t("rtsp.cred_vault_titulo"), classes="painel-titulo"
                            )
                            with Container(classes="acoes-1 acoes-compact"):
                                yield Button(
                                    t("rtsp.btn_remover_sel"),
                                    variant="error",
                                    id="btn-cred-del",
                                )
                            yield DataTable(
                                id="cred-tabela", cursor_type="row", zebra_stripes=True
                            )
                        with Container(classes="painel cred-table-panel"):
                            yield Static(t("rtsp.ips_titulo"), classes="painel-titulo")
                            with Container(classes="acoes-1 acoes-compact"):
                                yield Button(
                                    t("rtsp.btn_esquecer_ip"),
                                    variant="warning",
                                    id="btn-ip-forget",
                                )
                            yield DataTable(
                                id="cred-ips-tabela", cursor_type="row", zebra_stripes=True
                            )

    def _cameras_on_mount(self) -> None:
        _load_camera_backend()
        self.query_one("#portas-tabela", DataTable).add_columns(
            t("rtsp.col_porta"), t("rtsp.col_status")
        )
        self.query_one("#rede-tabela", DataTable).add_columns(
            t("rtsp.col_ip"),
            t("rtsp.col_video"),
            t("rtsp.col_credencial"),
            t("rtsp.col_caminho"),
            t("rtsp.col_resolucao"),
            t("rtsp.col_codec"),
        )
        self.query_one("#cred-tabela", DataTable).add_columns(
            t("rtsp.col_usuario"), t("rtsp.col_senha")
        )
        self.query_one("#cred-ips-tabela", DataTable).add_columns(
            t("rtsp.col_ip"),
            t("rtsp.col_usuario"),
            t("rtsp.col_caminho"),
            t("rtsp.col_resolucao"),
            t("rtsp.col_codec"),
        )
        self._vault = carregar_vault()
        self._conhecidos = carregar_conhecidos()
        self._refresh_cred_tabela()
        self._refresh_ips_tabela()
        self._cameras_on_resize(self.size.width)

    def _maybe_render_cameras(self) -> None:
        """Detecta redes/regiões e geolocaliza ao abrir a aba pela 1ª vez."""
        if self._cameras_rendered:
            return
        self._cameras_rendered = True
        self.run_worker(self._render_cards(), exclusive=True, group=_GRUPO_CARDS)

    def _cameras_on_unmount(self) -> None:
        self._cameras_unmounting = True
        if self._scan_stop_event is not None:
            self._scan_stop_event.set()
        for grp in _GRUPOS_CAMERAS:
            try:
                self.workers.cancel_group(self, grp)
            except Exception:
                pass
        if self._radar_timer is not None:
            self._radar_timer.stop()
        for proc in self._players:
            try:
                if proc.poll() is None:
                    proc.terminate()
            except Exception:
                pass

    # ------------------------------------------------------------------ #
    # Despacho de eventos (delegado pelo app hospedeiro)                 #
    # ------------------------------------------------------------------ #
    def _cameras_handle_button(self, bid: str) -> None:
        if bid == "btn-rede":
            base = self.query_one("#rede-base", Input).value.strip()
            if base:
                self._scan_faixa(base)
            else:
                self.notify(t("rtsp.nf_informe_prefixo"), severity="warning")
        elif bid == "btn-rede-refresh":
            self.run_worker(self._render_cards(), exclusive=True, group=_GRUPO_CARDS)
        elif bid == "btn-cam-log":
            self.action_cam_log()
        elif bid == "btn-regiao-add":
            self.run_worker(self._add_regiao(), group=_GRUPO_IO)
        elif bid.startswith("del-regiao-"):
            self.run_worker(self._del_regiao(int(bid.rsplit("-", 1)[1])), group=_GRUPO_IO)
        elif bid == "btn-portas":
            self._run_portas()
        elif bid == "btn-rtsp":
            self._run_rtsp()
        elif bid == "btn-rtsp-abrir":
            self._abrir_rtsp_unico()
        elif bid == "btn-rtsp-snap":
            if url := self._url_rtsp_unica():
                self._capturar_snapshot(url, "rtsp")
        elif bid == "btn-rtsp-mpv":
            if url := self._url_rtsp_unica():
                self._abrir_mpv_terminal(url)
        elif bid == "btn-rtsp-copy":
            if url := self._url_rtsp_unica():
                self._copiar_url_rtsp(url)
        elif bid == "btn-rede-snap":
            if selected := self._url_selecionada_rede():
                self._capturar_snapshot(selected[1], selected[0])
        elif bid == "btn-rede-mpv":
            if selected := self._url_selecionada_rede():
                self._abrir_mpv_terminal(selected[1])
        elif bid == "btn-rede-copy":
            if selected := self._url_selecionada_rede():
                self._copiar_url_rtsp(selected[1])
        elif bid == "btn-cred-add":
            self._add_credencial()
        elif bid == "btn-cred-del":
            self._del_credencial()
        elif bid == "btn-cred-import":
            self._importar_credenciais()
        elif bid == "btn-browse-users":
            self._browse_arquivo("imp-users")
        elif bid == "btn-browse-pass":
            self._browse_arquivo("imp-pass")
        elif bid == "btn-ip-forget":
            self._esquecer_ip()
        elif bid == "card-externa":
            if self._ip_externo:
                self._scan_externa(self._ip_externo)
            else:
                self.notify(t("rtsp.nf_ip_publico_pendente"), severity="warning")
        elif bid.startswith("card-rede-"):
            self._scan_faixa(self._cam_base_de_card_id(bid))
        elif bid.startswith("card-regiao-"):
            self._abrir_regiao(int(bid.rsplit("-", 1)[1]))

    def _cameras_on_row_selected(self, event) -> None:
        if event.data_table.id == "rede-tabela":
            self._abrir_por_chave(event.row_key.value)

    def _cameras_on_focus(self, event) -> None:
        wid = getattr(event, "widget", None)
        if wid is not None and wid.id and wid.id.startswith("card-regiao-"):
            try:
                self._regiao_focada = int(wid.id.rsplit("-", 1)[1])
            except ValueError:
                self._regiao_focada = None
        else:
            self._regiao_focada = None

    def _cameras_on_resize(self, width: int) -> None:
        """Sincroniza grade de cartões da aba Câmeras com a régua de largura."""
        try:
            from cli.layout import columns_for

            cols = columns_for("camera-cards", width)
            for grid_id in ("#cards-rede", "#outras-redes"):
                self.query_one(grid_id, Container).set_class(cols == 2, "cols-2")
        except Exception:
            pass

    def _cameras_on_worker_state(self, event) -> None:
        group = getattr(event.worker, "group", None)
        if group not in _GRUPOS_CAMERAS:
            return
        if event.state is WorkerState.ERROR:
            _log.exception(
                "Worker '%s' falhou: %s", event.worker.name, event.worker.error
            )
            self.notify(
                t("rtsp.nf_erro_interno", erro=escape(_redact(event.worker.error))),
                severity="error",
            )
            if group == _GRUPO_SCAN and event.worker is self._active_scan_worker:
                self._parar_radar()
                try:
                    self.query_one("#scan-feedback", Vertical).add_class("oculto")
                    self.sub_title = self._default_sub_title()
                except Exception:
                    pass
        elif event.state is WorkerState.CANCELLED:
            if group == _GRUPO_SCAN and event.worker is self._active_scan_worker:
                self._parar_radar()
                try:
                    self.query_one("#scan-feedback", Vertical).add_class("oculto")
                    self.sub_title = self._default_sub_title()
                except Exception:
                    pass

    # ---- Actions (bindings delete/l, escopadas à aba Câmeras) ----
    async def action_cam_del_regiao(self) -> None:
        if self.query_one("#main-tabs", TabbedContent).active != "cameras":
            return
        if self._regiao_focada is None:
            self.notify(t("rtsp.nf_regiao_sel"), severity="warning")
            return
        await self._del_regiao(self._regiao_focada)
        self._regiao_focada = None

    def action_cam_log(self) -> None:
        import os

        try:
            if self.query_one("#main-tabs", TabbedContent).active != "cameras":
                return
        except Exception:
            pass

        if ARQUIVO_LOG is _UNLOADED:
            _load_camera_backend()
        self.notify(t("rtsp.nf_log", caminho=str(ARQUIVO_LOG)))
        if os.name == "nt" and hasattr(os, "startfile"):
            try:
                os.startfile(ARQUIVO_LOG)  # type: ignore[attr-defined]  # Windows
                return
            except OSError as exc:
                _log.warning("Não consegui abrir o log no sistema: %s", exc)
                return

        if micro := shutil.which("micro"):
            cmd = [micro, str(ARQUIVO_LOG)]
            try:
                with self.suspend():
                    subprocess.run(cmd)
                return
            except SuspendNotSupported:
                pass
            except Exception as exc:
                _log.warning("Falha ao abrir log no micro: %s", exc)

        if not open_file_or_url(str(ARQUIVO_LOG)):
            _log.warning("Não consegui abrir o log no sistema: %s", ARQUIVO_LOG)

    # ------------------------------------------------------------------ #
    # Helpers                                                            #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _format_host(host: str) -> str:
        if ":" in host and not (host.startswith("[") and host.endswith("]")):
            return f"[{host}]"
        return host

    def _monta_url(self, host: str, path: str, user, pwd, porta: int = 554) -> str:
        cred = ""
        if user or pwd:
            cred = quote(user or "", safe="")
            if pwd:
                cred += ":" + quote(pwd, safe="")
            cred += "@"
        caminho = path if path.startswith("/") or not path else f"/{path}"
        return f"rtsp://{cred}{self._format_host(host)}:{porta}{caminho}"

    def _com_credenciais(self, url: str, user, pwd) -> str:
        if not user and not pwd:
            return url
        p = urlsplit(url)
        userinfo = quote(user or "", safe="")
        if pwd:
            userinfo += ":" + quote(pwd, safe="")
        host = self._format_host(p.hostname or "")
        netloc = f"{userinfo}@{host}" + (f":{p.port}" if p.port else "")
        return urlunsplit((p.scheme, netloc, p.path, p.query, p.fragment))

    def _so_path(self, url: str) -> str:
        p = urlsplit(url)
        return (p.path + (f"?{p.query}" if p.query else "")) or "/"

    @staticmethod
    def _rotulo_par(par) -> str:
        return par.usuario or t("rtsp.sem_auth")

    def _lancar_player(self, url: str, ip: str | None = None) -> None:
        _log.info("Usuário pediu para abrir: %s", ip or _redact(url))
        player = detectar_player()
        proc = abrir_stream(url, titulo=ip)
        if proc is None:
            self.notify(t("rtsp.nf_nenhum_player"), severity="error")
            return
        self._players.append(proc)
        nome = player[0] if player else "player"
        self.notify(t("rtsp.nf_abrindo", alvo=ip or t("rtsp.stream"), player=nome))
        self.run_worker(lambda: self._vigia_player(proc, ip), thread=True, group=_GRUPO_IO)

    def _vigia_player(self, proc, ip) -> None:
        erro = erro_se_morreu(proc)
        if erro and not _worker_cancelled():
            self.call_from_thread(
                self.notify,
                t("rtsp.nf_player_falhou", alvo=ip or t("rtsp.stream"), erro=escape(_redact(erro))),
                severity="error",
            )

    def _url_selecionada_rede(self) -> tuple[str, str] | None:
        tabela = self.query_one("#rede-tabela", DataTable)
        if not tabela.row_count or tabela.cursor_row < 0:
            self.notify(t("rtsp.nf_selecione_camera"), severity="warning")
            return None
        try:
            chave = tabela.coordinate_to_cell_key(
                Coordinate(tabela.cursor_row, 0)
            ).row_key.value
        except Exception:
            self.notify(t("rtsp.nf_selecione_camera"), severity="warning")
            return None
        with self._cam_state_lock:
            url = self._urls_rede.get(str(chave or ""))
        if not url:
            self.notify(t("rtsp.nf_selecione_camera"), severity="warning")
            return None
        return str(chave), url

    def _url_rtsp_unica(self) -> str | None:
        url = self.query_one("#rtsp-url", Input).value.strip()
        if not url:
            self.notify(t("rtsp.nf_informe_url"), severity="warning")
            return None
        user = self.query_one("#rtsp-user", Input).value.strip() or None
        pwd = self.query_one("#rtsp-pass", Input).value or None
        return self._com_credenciais(url, user, pwd)

    def _abrir_mpv_terminal(self, url: str) -> None:
        cmd = comando_mpv_terminal(url)
        if not cmd:
            self.notify(t("rtsp.nf_mpv_missing"), severity="error")
            return
        try:
            with self.suspend():
                subprocess.run(cmd)
        except SuspendNotSupported:
            self.notify(t("rtsp.nf_nenhum_player"), severity="warning")
        except OSError as exc:
            self.notify(escape(_redact(exc)), severity="error")

    def _capturar_snapshot(self, url: str, label: str = "cam") -> None:
        safe_label = re.sub(r"[^a-zA-Z0-9_-]", "_", label).strip("_") or "cam"
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        destino = str(Path("exports") / "snapshots" / f"snap_{safe_label}_{ts}.jpg")

        def _worker() -> None:
            ok, detail = capturar_e_abrir_snapshot(url, destino)
            if _worker_cancelled():
                return
            if ok:
                self.call_from_thread(
                    self.notify, t("rtsp.nf_snapshot_ok", path=escape(detail))
                )
            else:
                self.call_from_thread(
                    self.notify,
                    t("rtsp.nf_snapshot_fail", erro=escape(_redact(detail))),
                    severity="error",
                )

        self.run_worker(_worker, thread=True, group=_GRUPO_IO)

    def _copiar_url_rtsp(self, url: str) -> None:
        copied = False
        try:
            copied = bool(copy_to_clipboard(url))
        except Exception:
            copied = False
        if not copied and hasattr(self, "copy_to_clipboard"):
            try:
                self.copy_to_clipboard(url)
            except Exception:
                pass
        self.notify(t("rtsp.nf_url_copied"))

    # ---- Aba Rede: cartões de região ----
    def _cam_id_rede(self, base: str) -> str:
        return "card-rede-" + base.replace(".", "-")

    def _cam_base_de_card_id(self, bid: str) -> str:
        return bid[len("card-rede-") :].replace("-", ".")

    async def _render_cards(self) -> None:
        if self._render_cards_lock is None:
            self._render_cards_lock = asyncio.Lock()
        async with self._render_cards_lock:
            self._redes = detectar_redes()
            self._regioes = carregar_regioes()

            principais = [r for r in self._redes if r.primaria]
            outras = [r for r in self._redes if not r.primaria]

            itens: list[dict] = []
            if self._redes:
                itens.append(
                    {
                        "tipo": "externa",
                        "grupo": "main",
                        "icone": "🌍",
                        "card_id": "card-externa",
                        "rotulo": t("rtsp.card_externa"),
                        "host": "",
                        "geo": None,
                    }
                )
            for i, reg in enumerate(self._regioes):
                icone = "🎥" if reg.tipo == TIPO_CAMERA else "🌐"
                if reg.tipo == TIPO_CAMERA:
                    geo_host = reg.endereco
                elif "/" in reg.endereco:
                    try:
                        hosts = hosts_da_faixa(reg.endereco)
                        geo_host = hosts[0] if hosts else reg.endereco
                    except ValueError:
                        geo_host = reg.endereco
                elif reg.endereco.count(".") == 2:
                    geo_host = f"{reg.endereco}.1"
                else:
                    geo_host = reg.endereco
                itens.append(
                    {
                        "tipo": "regiao",
                        "grupo": "main",
                        "icone": icone,
                        "card_id": f"card-regiao-{i}",
                        "rotulo": reg.descricao().removeprefix("📍 "),
                        "host": geo_host,
                        "geo": None,
                    }
                )
            for r in principais:
                itens.append(self._item_rede(r))
            for r in outras:
                item = self._item_rede(r)
                item["grupo"] = "outras"
                itens.append(item)

            contador = 0
            for it in itens:
                if it["tipo"] in ("externa", "regiao"):
                    contador += 1
                    it["numero"] = contador
                else:
                    it["numero"] = None
            self._itens_mapa = itens

            def _widget(it: dict):
                numero = it["numero"]
                if numero is not None:
                    cor = cor_para(numero - 1)
                    prefixo = f"[b {cor}]{numero}[/]  "
                else:
                    prefixo = "[dim]•[/]  "
                rotulo = f"{prefixo}{escape(str(it['icone']))} {escape(str(it['rotulo']))}"
                if it["tipo"] != "regiao":
                    return Button(rotulo, id=it["card_id"], classes="card-rede")
                idx = int(it["card_id"].rsplit("-", 1)[1])
                return Horizontal(
                    Button(rotulo, id=it["card_id"], classes="card-regiao"),
                    Button("✕", id=f"del-regiao-{idx}", classes="card-del"),
                    classes="card-row",
                )

            cont = self.query_one("#cards-rede", Container)
            cont_outras = self.query_one("#outras-redes", Container)
            await cont.remove_children()
            await cont_outras.remove_children()

            principais_w, outras_w = [], []
            for it in itens:
                (outras_w if it["grupo"] == "outras" else principais_w).append(_widget(it))
            if principais_w:
                await cont.mount_all(principais_w)
            if outras_w:
                await cont_outras.mount_all(outras_w)

            col_outras = self.query_one("#col-outras", Collapsible)
            if outras_w:
                col_outras.remove_class("oculto")
                col_outras.title = t("rtsp.outras_redes_count", n=len(outras_w))
            else:
                col_outras.add_class("oculto")

            manual = self.query_one("#rede-manual", Vertical)
            if not itens:
                manual.remove_class("oculto")
                self.query_one("#mapa-mundi", Static).update(render_mapa([]))
            else:
                manual.add_class("oculto")
                self.query_one("#mapa-mundi", Static).update(t("rtsp.localizando"))
                snapshot_itens = list(itens)
                self.run_worker(
                    lambda: self._worker_geo(snapshot_itens),
                    thread=True,
                    group=_GRUPO_CARDS,
                )

    def _item_rede(self, r) -> dict:
        rotulo = t(
            "rtsp.rede_local",
            base=r.base,
            octeto=r.ultimo_octeto,
            star=" ★" if r.primaria else "",
        )
        return {
            "tipo": "rede",
            "grupo": "main",
            "icone": "📍",
            "card_id": self._cam_id_rede(r.base),
            "rotulo": rotulo,
            "host": "",
            "geo": None,
        }

    def _worker_geo(self, itens: list[dict] | None = None) -> None:
        pinos = []
        alvos = itens if itens is not None else list(self._itens_mapa)
        for it in alvos:
            if _worker_cancelled():
                return
            numero = it.get("numero")
            if numero is None:
                continue
            g = geolocalizar(it["host"])
            it["geo"] = g
            if it["tipo"] == "externa" and g is not None:
                self._ip_externo = g.query
            if g is not None:
                pinos.append(Pino(g.lat, g.lon, numero, cor_para(numero - 1)))
        if _worker_cancelled():
            return
        self.call_from_thread(self._aplicar_geo, pinos, alvos)

    def _aplicar_geo(self, pinos: list, itens: list[dict] | None = None) -> None:
        self.query_one("#mapa-mundi", Static).update(render_mapa(pinos))
        for it in (itens if itens is not None else self._itens_mapa):
            numero = it.get("numero")
            g = it["geo"]
            if numero is None or g is None:
                continue
            cor = cor_para(numero - 1)
            rotulo = (
                f"[b {cor}]{numero}[/]  {escape(str(it['icone']))} "
                f"{escape(str(it['rotulo']))} · [i]{escape(str(g.local_txt))}[/]"
            )
            try:
                self.query_one(f"#{it['card_id']}", Button).label = rotulo
            except Exception:
                pass

    async def _add_regiao(self) -> None:
        rotulo = self.query_one("#regiao-rotulo", Input).value.strip()
        endereco = self.query_one("#regiao-endereco", Input).value.strip()
        porta_txt = self.query_one("#regiao-porta", Input).value.strip()
        if not rotulo or not endereco:
            self.notify(t("rtsp.nf_informe_rotulo_endereco"), severity="warning")
            return
        try:
            porta = int(porta_txt) if porta_txt else 554
            if not (1 <= porta <= 65535):
                raise ValueError("port out of range")
        except ValueError:
            self.notify(t("rtsp.nf_porta_invalida"), severity="warning")
            return
        tipo = (
            TIPO_CAMERA
            if self.query_one("#tipo-camera", RadioButton).value
            else TIPO_REDE
        )
        if tipo == TIPO_REDE:
            try:
                endereco = normalizar_faixa(endereco)
            except ValueError as exc:
                self.notify(t("rtsp.nf_faixa_invalida", erro=escape(str(exc))), severity="warning")
                return
        if not adicionar_regiao(self._regioes, rotulo, tipo, endereco, porta):
            self.notify(t("rtsp.nf_regiao_existe"), severity="warning")
            return
        salvar_regioes(self._regioes)
        for cid in ("#regiao-rotulo", "#regiao-endereco", "#regiao-porta"):
            self.query_one(cid, Input).value = ""
        await self._render_cards()
        self.notify(t("rtsp.nf_regiao_add", rotulo=escape(rotulo)))

    async def _del_regiao(self, indice: int) -> None:
        if not (0 <= indice < len(self._regioes)):
            return
        rotulo = self._regioes[indice].rotulo
        remover_regiao(self._regioes, indice)
        salvar_regioes(self._regioes)
        self._regiao_focada = None
        await self._render_cards()
        self.notify(t("rtsp.nf_regiao_removida", rotulo=escape(rotulo)))

    def _abrir_regiao(self, indice: int) -> None:
        if not (0 <= indice < len(self._regioes)):
            return
        reg = self._regioes[indice]
        if reg.tipo == TIPO_CAMERA:
            self._conectar_camera(reg.endereco, reg.porta, reg.caminho)
        else:
            self._scan_faixa(reg.endereco)

    # ---- Aba Rede: varre faixa + valida ----
    def _ler_avancado(self) -> tuple:
        path = self.query_one("#rede-path", Input).value.strip()
        marca = self.query_one("#rede-marca", Input).value.strip() or None
        user = self.query_one("#rede-user", Input).value.strip() or None
        pwd = self.query_one("#rede-pass", Input).value or None
        return path, marca, user, pwd

    def _preparar_scan(self, total: int) -> threading.Event:
        if self._scan_stop_event is not None:
            self._scan_stop_event.set()
        stop_event = threading.Event()
        self._scan_stop_event = stop_event
        self.query_one("#rede-tabela", DataTable).clear()
        with self._cam_state_lock:
            self._urls_rede.clear()
            self._falhas_rede.clear()
        self._cameras_encontradas = 0
        self._val_total = 0
        self._val_feita = 0
        self._atualizar_contador()
        pb = self.query_one("#rede-progress", ProgressBar)
        pb.update(total=total, progress=0)
        self.query_one("#scan-feedback", Vertical).remove_class("oculto")
        self._iniciar_radar()
        return stop_event

    def _scan_faixa(self, base: str) -> None:
        try:
            total = len(hosts_da_faixa(base))
        except ValueError as exc:
            self.notify(t("rtsp.nf_faixa_invalida", erro=escape(str(exc))), severity="warning")
            return
        path, marca, user, pwd = self._ler_avancado()
        stop_event = self._preparar_scan(total)
        vault_snap = list(self._vault)
        alvo = base if "/" in base else f"{base}.x"
        self.notify(t("rtsp.nf_varrendo", alvo=alvo, total=total))
        self._active_scan_worker = self.run_worker(
            lambda: self._worker_rede(base, path, marca, user, pwd, vault_snap, stop_event),
            thread=True,
            exclusive=True,
            group=_GRUPO_SCAN,
        )

    def _conectar_camera(self, host: str, porta: int, caminho: str) -> None:
        path, marca, user, pwd = self._ler_avancado()
        caminho_final = caminho or path
        stop_event = self._preparar_scan(1)
        vault_snap = list(self._vault)
        self.notify(t("rtsp.nf_conectando", host=host, porta=porta))
        self._active_scan_worker = self.run_worker(
            lambda: self._worker_camera(host, porta, caminho_final, marca, user, pwd, vault_snap, stop_event),
            thread=True,
            exclusive=True,
            group=_GRUPO_SCAN,
        )

    def _scan_externa(self, ip: str) -> None:
        path, marca, user, pwd = self._ler_avancado()
        stop_event = self._preparar_scan(1)
        vault_snap = list(self._vault)
        self.notify(t("rtsp.nf_procurando_publico", ip=ip))
        self._active_scan_worker = self.run_worker(
            lambda: self._worker_externa(ip, path, marca, user, pwd, vault_snap, stop_event),
            thread=True,
            exclusive=True,
            group=_GRUPO_SCAN,
        )

    def _url_fallback_camera(
        self, ip: str, porta: int, caminho_padrao: str, user, pwd
    ) -> tuple[str, object | None]:
        with self._cam_state_lock:
            lembrado = self._conhecidos.get(ip) if not user and not pwd else None
        if lembrado is not None:
            if (urlsplit(lembrado.url).port or 554) == porta:
                return (lembrado.url, lembrado)
        return (self._monta_url(ip, caminho_padrao, user, pwd, porta=porta), None)

    def _motivo_falha_scan(
        self, diag: dict, *, manual: bool, generico: str = ""
    ) -> str:
        if diag.get("limite_atingido"):
            return t("rtsp.falha_auth_limite", n=diag.get("falhas_auth", 0))
        erro_tipo = diag.get("erro_tipo")
        if erro_tipo == ERRO_BLOQUEIO:
            return t("rtsp.falha_bloqueio")
        if erro_tipo == ERRO_AUTH:
            return t("rtsp.falha_auth")
        if erro_tipo == ERRO_FERRAMENTA:
            return diag.get("mensagem") or t("rtsp.falha_ferramenta")
        if erro_tipo == ERRO_REDE:
            return t("rtsp.falha_rede")
        if generico:
            return generico
        return (
            t("rtsp.falha_cred_informada")
            if manual
            else t("rtsp.falha_nenhuma_cred")
        )

    def _badge_falha_scan(self, diag: dict) -> str:
        if diag.get("limite_atingido") or diag.get("erro_tipo") == ERRO_BLOQUEIO:
            return t("rtsp.video_bloqueado")
        if diag.get("erro_tipo") == ERRO_AUTH:
            return t("rtsp.video_auth")
        return t("rtsp.video_aberto")

    def _registrar_falha_scan(
        self,
        chave: str,
        ip: str,
        porta: int,
        caminho_padrao: str,
        user,
        pwd,
        diag: dict,
        generico: str = "",
        stop_event: threading.Event | None = None,
    ) -> None:
        if _worker_cancelled(stop_event):
            return
        url_fb, lembrado_fb = self._url_fallback_camera(
            ip, porta, caminho_padrao, user, pwd
        )
        with self._cam_state_lock:
            self._urls_rede[chave] = url_fb
            self._falhas_rede[chave] = self._motivo_falha_scan(
                diag, manual=bool(user or pwd), generico=generico
            )
        cred_col = (
            (lembrado_fb.usuario or t("rtsp.sem_auth"))
            if lembrado_fb is not None
            else "—"
        )
        path_col = lembrado_fb.caminho if lembrado_fb is not None else "—"
        if _worker_cancelled(stop_event):
            return
        self.call_from_thread(
            self.query_one("#rede-tabela", DataTable).add_row,
            chave,
            self._badge_falha_scan(diag),
            cred_col,
            path_col,
            "—",
            "—",
            key=chave,
        )
        if _worker_cancelled(stop_event):
            return
        if diag.get("limite_atingido"):
            self.call_from_thread(
                self.notify,
                t("rtsp.nf_auth_limite", ip=chave, n=diag.get("falhas_auth", 0)),
                severity="warning",
            )
        elif diag.get("erro_tipo") == ERRO_BLOQUEIO:
            self.call_from_thread(
                self.notify,
                f"{chave}: {t('rtsp.falha_bloqueio')}",
                severity="warning",
            )

    def _resolver_com_snapshot(
        self, ip: str, candidatos: list[str], vault_snap: list, monta_url, ao_tentar, diag: dict
    ):
        with self._cam_state_lock:
            conhecidos_snap = dict(self._conhecidos)
            prev_entry = conhecidos_snap.get(ip)
        resultado = resolver_ip(
            ip,
            candidatos,
            vault_snap,
            conhecidos_snap,
            monta_url=monta_url,
            ao_tentar=ao_tentar,
            diagnostico=diag,
        )
        updated = conhecidos_snap.get(ip)
        if updated is not None and updated is not prev_entry:
            with self._cam_state_lock:
                self._conhecidos[ip] = updated
        return resultado

    def _worker_externa(
        self, ip, path, marca, user, pwd, vault_snap=None, stop_event: threading.Event | None = None
    ) -> None:
        vault_snap = list(self._vault) if vault_snap is None else vault_snap
        portas = escanear_portas_camera(ip)
        if _worker_cancelled(stop_event):
            return
        abertas = [p for p, ok in portas.items() if ok]
        self.call_from_thread(self._atualizar_progresso, 1, 1)
        if not abertas:
            if not _worker_cancelled(stop_event):
                self.call_from_thread(
                    self.notify, t("rtsp.nf_sem_porta_publico", ip=ip), severity="warning"
                )
                self.call_from_thread(self._finalizar_scan)
            return
        if _worker_cancelled(stop_event):
            return
        self.call_from_thread(
            self.notify, t("rtsp.nf_portas_abertas_validando", ip=ip, portas=abertas)
        )
        candidatos = [path] if path else caminhos_conhecidos(marca)
        self.call_from_thread(self._iniciar_fase_validacao, len(abertas))
        for idx, porta in enumerate(abertas, 1):
            if _worker_cancelled(stop_event):
                return

            def monta(h, c, u, p, _pt=porta):
                return self._monta_url(h, c, u, p, porta=_pt)

            diag: dict = {}
            if user or pwd:
                info = descobrir_stream(
                    lambda c, _pt=porta: self._monta_url(ip, c, user, pwd, porta=_pt),
                    candidatos,
                    ao_tentar=lambda c, _pt=porta: (
                        None
                        if _worker_cancelled(stop_event)
                        else self.call_from_thread(
                            self._status_tentativa_cred, f"{ip}:{_pt}", c, user or t("rtsp.sem_auth")
                        )
                    ),
                    diagnostico=diag,
                )
                par_usado = Par(user or "", pwd or "") if info and info.funciona else None
            else:
                resultado = self._resolver_com_snapshot(
                    ip,
                    candidatos,
                    vault_snap,
                    monta,
                    lambda _h, c, rot, _pt=porta: (
                        None
                        if _worker_cancelled(stop_event)
                        else self.call_from_thread(
                            self._status_tentativa_cred, f"{ip}:{_pt}", c, rot
                        )
                    ),
                    diag,
                )
                info, par_usado = (
                    (resultado[0], resultado[1]) if resultado else (None, None)
                )
            if _worker_cancelled(stop_event):
                return
            chave = f"{ip}:{porta}"
            if info and info.funciona:
                with self._cam_state_lock:
                    self._urls_rede[chave] = info.url
                cred_label = self._rotulo_par(par_usado) if par_usado else "—"
                self.call_from_thread(
                    self.query_one("#rede-tabela", DataTable).add_row,
                    chave,
                    t("rtsp.video_ok"),
                    cred_label,
                    self._so_path(info.url),
                    info.resolucao,
                    info.codec or "—",
                    key=chave,
                )
            else:
                # Porta aberta mas sem stream validado -> salva mesmo assim.
                self._registrar_falha_scan(
                    chave,
                    ip,
                    porta,
                    candidatos[0],
                    user,
                    pwd,
                    diag,
                    generico=t("rtsp.falha_sem_video"),
                    stop_event=stop_event,
                )
            if _worker_cancelled(stop_event):
                return
            self.call_from_thread(self._incrementar_cameras)
            self.call_from_thread(self._passo_validacao, idx)
        if _worker_cancelled(stop_event):
            return
        self.call_from_thread(self._refresh_ips_tabela)
        self.call_from_thread(self._finalizar_scan)

    def _worker_rede(
        self, base: str, path: str, marca, user, pwd, vault_snap=None, stop_event: threading.Event | None = None
    ) -> None:
        vault_snap = list(self._vault) if vault_snap is None else vault_snap

        def _prog(testados, total, ip_aberto):
            if not _worker_cancelled(stop_event):
                self.call_from_thread(self._atualizar_progresso, testados, total)

        scan_kwargs: dict = {"ao_progresso": _prog}
        try:
            if "stop_event" in inspect.signature(escanear_rede).parameters:
                scan_kwargs["stop_event"] = stop_event
        except (TypeError, ValueError):
            pass

        ips = escanear_rede(base, **scan_kwargs)
        if _worker_cancelled(stop_event):
            return
        if not ips:
            self.call_from_thread(self.notify, t("rtsp.nf_nenhuma_porta_rtsp"))
            self.call_from_thread(self._finalizar_scan)
            return
        candidatos = [path] if path else caminhos_conhecidos(marca)
        modo = (
            t("rtsp.modo_manual") if (user or pwd) else t("rtsp.modo_cofre", n=len(vault_snap))
        )
        self.call_from_thread(
            self.notify,
            t(
                "rtsp.nf_hosts_testando",
                hosts=len(ips),
                caminhos=len(candidatos),
                modo=modo,
            ),
        )
        self.call_from_thread(self._iniciar_fase_validacao, len(ips))
        for idx, ip in enumerate(ips, 1):
            if _worker_cancelled(stop_event):
                return
            diag: dict = {}
            if user or pwd:
                info = descobrir_stream(
                    lambda c, _ip=ip: self._monta_url(_ip, c, user, pwd),
                    candidatos,
                    ao_tentar=lambda c, _ip=ip: (
                        None
                        if _worker_cancelled(stop_event)
                        else self.call_from_thread(
                            self._status_tentativa_cred, _ip, c, user or t("rtsp.sem_auth")
                        )
                    ),
                    diagnostico=diag,
                )
                par_usado = Par(user or "", pwd or "") if info and info.funciona else None
            else:
                resultado = self._resolver_com_snapshot(
                    ip,
                    candidatos,
                    vault_snap,
                    self._monta_url,
                    lambda _ip, c, rot: (
                        None
                        if _worker_cancelled(stop_event)
                        else self.call_from_thread(
                            self._status_tentativa_cred, _ip, c, rot
                        )
                    ),
                    diag,
                )
                info, par_usado = (
                    (resultado[0], resultado[1]) if resultado else (None, None)
                )
            if _worker_cancelled(stop_event):
                return

            if info and info.funciona:
                with self._cam_state_lock:
                    self._urls_rede[ip] = info.url
                cred_label = self._rotulo_par(par_usado) if par_usado else "—"
                self.call_from_thread(
                    self.query_one("#rede-tabela", DataTable).add_row,
                    ip,
                    t("rtsp.video_ok"),
                    cred_label,
                    self._so_path(info.url),
                    info.resolucao,
                    info.codec or "—",
                    key=ip,
                )
                self.call_from_thread(self._incrementar_cameras)
            else:
                # Porta 554 aberta mas sem credencial válida -> salva mesmo assim.
                generico = (
                    t("rtsp.falha_nenhuma_cred")
                    if not (user or pwd)
                    else t("rtsp.falha_cred_informada")
                )
                self._registrar_falha_scan(
                    ip,
                    ip,
                    554,
                    candidatos[0],
                    user,
                    pwd,
                    diag,
                    generico=generico,
                    stop_event=stop_event,
                )
                if not _worker_cancelled(stop_event):
                    self.call_from_thread(self._incrementar_cameras)
            if _worker_cancelled(stop_event):
                return
            self.call_from_thread(self._passo_validacao, idx)
        if _worker_cancelled(stop_event):
            return
        self.call_from_thread(self._refresh_ips_tabela)
        self.call_from_thread(self._finalizar_scan)

    def _worker_camera(
        self, host, porta, caminho, marca, user, pwd, vault_snap=None, stop_event: threading.Event | None = None
    ) -> None:
        vault_snap = list(self._vault) if vault_snap is None else vault_snap
        if _worker_cancelled(stop_event):
            return
        self.call_from_thread(self._atualizar_progresso, 0, 1)
        if not testar_porta(host, porta, timeout=4.0):
            if not _worker_cancelled(stop_event):
                self.call_from_thread(
                    self.notify,
                    t("rtsp.nf_host_sem_resposta", host=host, porta=porta),
                    severity="error",
                )
                self.call_from_thread(self._finalizar_scan)
            return
        if _worker_cancelled(stop_event):
            return
        candidatos = [caminho] if caminho else caminhos_conhecidos(marca)

        def monta(h, c, u, p):
            return self._monta_url(h, c, u, p, porta=porta)

        diag: dict = {}
        if user or pwd:
            info = descobrir_stream(
                lambda c: monta(host, c, user, pwd),
                candidatos,
                ao_tentar=lambda c: (
                    None
                    if _worker_cancelled(stop_event)
                    else self.call_from_thread(
                        self._status_tentativa_cred, host, c, user or t("rtsp.sem_auth")
                    )
                ),
                diagnostico=diag,
            )
            par_usado = Par(user or "", pwd or "") if info and info.funciona else None
        else:
            resultado = self._resolver_com_snapshot(
                host,
                candidatos,
                vault_snap,
                monta,
                lambda _h, c, rot: (
                    None
                    if _worker_cancelled(stop_event)
                    else self.call_from_thread(
                        self._status_tentativa_cred, _h, c, rot
                    )
                ),
                diag,
            )
            info, par_usado = (
                (resultado[0], resultado[1]) if resultado else (None, None)
            )
        if _worker_cancelled(stop_event):
            return

        self.call_from_thread(self._atualizar_progresso, 1, 1)
        if info and info.funciona:
            with self._cam_state_lock:
                self._urls_rede[host] = info.url
            cred_label = self._rotulo_par(par_usado) if par_usado else "—"
            self.call_from_thread(
                self.query_one("#rede-tabela", DataTable).add_row,
                host,
                t("rtsp.video_ok"),
                cred_label,
                self._so_path(info.url),
                info.resolucao,
                info.codec or "—",
                key=host,
            )
            self.call_from_thread(self._incrementar_cameras)
        else:
            # Porta aberta (testar_porta passou) mas sem stream -> salva mesmo assim.
            self._registrar_falha_scan(
                host,
                host,
                porta,
                candidatos[0],
                user,
                pwd,
                diag,
                generico=t("rtsp.falha_sem_video"),
                stop_event=stop_event,
            )
            if not _worker_cancelled(stop_event):
                self.call_from_thread(self._incrementar_cameras)
        if _worker_cancelled(stop_event):
            return
        self.call_from_thread(self._refresh_ips_tabela)
        self.call_from_thread(self._finalizar_scan)

    def _status_tentativa_cred(self, ip: str, caminho: str, rotulo: str) -> None:
        self.sub_title = t("rtsp.testando_cred", ip=ip, caminho=caminho, rotulo=rotulo)

    # ---- Gamificação: radar + progresso + contador ----
    def _atualizar_progresso(self, testados: int, total: int) -> None:
        self.query_one("#rede-progress", ProgressBar).update(
            total=total, progress=testados
        )

    def _incrementar_cameras(self) -> None:
        self._cameras_encontradas += 1
        self._atualizar_contador()

    def _atualizar_contador(self) -> None:
        cam = t("rtsp.contador_cam", n=self._cameras_encontradas)
        if self._val_total:
            texto = t(
                "rtsp.contador_val",
                feita=self._val_feita,
                total=self._val_total,
                cam=cam,
            )
        else:
            texto = cam
        self.query_one("#rede-contador", Static).update(texto)

    def _iniciar_fase_validacao(self, total: int) -> None:
        self._val_total = total
        self._val_feita = 0
        self.query_one("#rede-progress", ProgressBar).update(total=total, progress=0)
        self._atualizar_contador()

    def _passo_validacao(self, feitos: int) -> None:
        self._val_feita = feitos
        self.query_one("#rede-progress", ProgressBar).update(progress=feitos)
        self._atualizar_contador()

    def _iniciar_radar(self) -> None:
        self._radar_frame = 0
        if self._radar_timer is None:
            self._radar_timer = self.set_interval(0.12, self._tick_radar)
        else:
            self._radar_timer.resume()

    def _tick_radar(self) -> None:
        frame = _RADAR_FRAMES[self._radar_frame % len(_RADAR_FRAMES)]
        self._radar_frame += 1
        acao = t("rtsp.acao_validando") if self._val_total else t("rtsp.acao_varrendo")
        self.query_one("#radar", Static).update(f"[b]{frame}[/] {acao}…")

    def _parar_radar(self) -> None:
        if self._radar_timer is not None:
            self._radar_timer.pause()
        try:
            self.query_one("#radar", Static).update("")
        except Exception:
            pass

    def _finalizar_scan(self) -> None:
        self._parar_radar()
        pb = self.query_one("#rede-progress", ProgressBar)
        pb.update(progress=pb.total or 0)
        self.query_one("#scan-feedback", Vertical).add_class("oculto")
        self.sub_title = self._default_sub_title()
        self.notify(t("rtsp.nf_varredura_concluida", n=self._cameras_encontradas))

    # ---- Aba Credenciais ----
    def _refresh_cred_tabela(self) -> None:
        tabela = self.query_one("#cred-tabela", DataTable)
        tabela.clear()
        for i, par in enumerate(self._vault):
            senha = ("•" * len(par.senha)) if par.senha else t("rtsp.senha_vazia")
            tabela.add_row(par.usuario or t("rtsp.sem_auth"), senha, key=str(i))

    def _refresh_ips_tabela(self) -> None:
        tabela = self.query_one("#cred-ips-tabela", DataTable)
        tabela.clear()
        with self._cam_state_lock:
            itens = list(self._conhecidos.items())
        for ip, cred in itens:
            tabela.add_row(
                ip,
                cred.usuario or t("rtsp.sem_auth"),
                cred.caminho,
                cred.resolucao,
                cred.codec or "—",
                key=ip,
            )

    def _add_credencial(self) -> None:
        user = self.query_one("#cred-user", Input).value.strip()
        pwd = self.query_one("#cred-pass", Input).value
        if not user and not pwd:
            self.notify(t("rtsp.nf_informe_user_senha"), severity="warning")
            return
        if not adicionar_par(self._vault, user, pwd):
            self.notify(t("rtsp.nf_par_existe"), severity="warning")
            return
        salvar_vault(self._vault)
        self.query_one("#cred-user", Input).value = ""
        self.query_one("#cred-pass", Input).value = ""
        self._refresh_cred_tabela()
        self.notify(t("rtsp.nf_cred_add", rotulo=user or t("rtsp.sem_auth")))

    def _importar_credenciais(self) -> None:
        """Importa .txt de usuários e/ou senhas e combina (produto cartesiano)."""
        upath = self.query_one("#imp-users", Input).value.strip()
        ppath = self.query_one("#imp-pass", Input).value.strip()
        usuarios = carregar_lista(upath) if upath else []
        senhas = carregar_lista(ppath) if ppath else []
        if not usuarios and not senhas:
            self.notify(t("rtsp.nf_import_vazio"), severity="warning")
            return
        pares = combinar_credenciais(usuarios, senhas)
        novos = sum(
            1 for par in pares if adicionar_par(self._vault, par.usuario, par.senha)
        )
        salvar_vault(self._vault)
        self._refresh_cred_tabela()
        self.notify(t("rtsp.nf_import_ok", novos=novos, total=len(pares)))

    def _browse_arquivo(self, input_id: str) -> None:
        """Abre o explorador de arquivos (em thread) e preenche o campo escolhido."""
        self.run_worker(
            lambda: self._worker_browse(input_id), thread=True, group=_GRUPO_IO
        )

    def _worker_browse(self, input_id: str) -> None:
        caminho, abriu = _escolher_arquivo_txt(
            t("rtsp.dlg_titulo"), t("rtsp.dlg_txt"), t("rtsp.dlg_todos")
        )
        if _worker_cancelled():
            return
        if not abriu:
            self.call_from_thread(
                self.notify, t("rtsp.nf_explorador_falhou"), severity="warning"
            )
            return
        if caminho:
            self.call_from_thread(self._set_browse_input, input_id, caminho)

    def _set_browse_input(self, input_id: str, valor: str) -> None:
        self.query_one(f"#{input_id}", Input).value = valor

    def _del_credencial(self) -> None:
        tabela = self.query_one("#cred-tabela", DataTable)
        if not tabela.row_count or tabela.cursor_row < 0:
            self.notify(t("rtsp.nf_nenhum_par"), severity="warning")
            return
        try:
            chave = tabela.coordinate_to_cell_key(
                Coordinate(tabela.cursor_row, 0)
            ).row_key.value
        except Exception:
            self.notify(t("rtsp.nf_nenhum_par"), severity="warning")
            return
        remover_par(self._vault, int(chave))
        salvar_vault(self._vault)
        self._refresh_cred_tabela()
        self.notify(t("rtsp.nf_cred_removida"))

    def _esquecer_ip(self) -> None:
        tabela = self.query_one("#cred-ips-tabela", DataTable)
        if not tabela.row_count or tabela.cursor_row < 0:
            self.notify(t("rtsp.nf_nenhum_ip"), severity="warning")
            return
        try:
            ip = tabela.coordinate_to_cell_key(
                Coordinate(tabela.cursor_row, 0)
            ).row_key.value
        except Exception:
            self.notify(t("rtsp.nf_nenhum_ip"), severity="warning")
            return
        with self._cam_state_lock:
            esquecer_ip(self._conhecidos, ip)
        self._refresh_ips_tabela()
        self.notify(t("rtsp.nf_ip_esquecido", ip=ip))

    def _abrir_por_chave(self, ip: str | None) -> None:
        with self._cam_state_lock:
            url = self._urls_rede.get(ip or "")
            motivo = self._falhas_rede.get(ip or "")
        if not url:
            return
        if motivo:
            self.notify(
                t("rtsp.nf_camera_nao_validou", ip=ip, motivo=escape(motivo)),
                severity="warning",
            )
        self._lancar_player(url, ip)

    # ---- Aba RTSP único ----
    def _run_rtsp(self) -> None:
        url = self.query_one("#rtsp-url", Input).value.strip()
        if not url:
            self.notify(t("rtsp.nf_informe_url"), severity="warning")
            return
        user = self.query_one("#rtsp-user", Input).value.strip() or None
        pwd = self.query_one("#rtsp-pass", Input).value or None
        self.query_one("#rtsp-saida", Static).update(t("rtsp.testando_curto"))
        self.run_worker(
            lambda: self._worker_rtsp(url, user, pwd),
            thread=True,
            exclusive=True,
            group=_GRUPO_RTSP,
        )

    def _worker_rtsp(self, url: str, user, pwd) -> None:
        r = testar_rtsp(url, user, pwd)
        if _worker_cancelled():
            return
        url_auth = self._com_credenciais(url, user, pwd)
        info = validar_stream(url_auth) if r.acessivel else None
        if _worker_cancelled():
            return
        linhas = []
        if r.acessivel:
            linhas.append(t("rtsp.rtsp_responde"))
        else:
            linhas.append(t("rtsp.rtsp_nao_responde"))
        linhas.append(
            t("rtsp.rtsp_status", code=r.status_code, msg=escape(_redact(r.mensagem or "")))
        )
        if info:
            if info.funciona:
                linhas.append(
                    t(
                        "rtsp.rtsp_entrega_video",
                        res=escape(str(info.resolucao)),
                        codec=escape(str(info.codec)),
                    )
                )
            else:
                linhas.append(
                    t("rtsp.rtsp_sem_video", msg=escape(_redact(info.mensagem or "")))
                )
        self.call_from_thread(
            self.query_one("#rtsp-saida", Static).update, "\n".join(linhas)
        )

    def _abrir_rtsp_unico(self) -> None:
        url = self.query_one("#rtsp-url", Input).value.strip()
        if not url:
            self.notify(t("rtsp.nf_informe_url"), severity="warning")
            return
        user = self.query_one("#rtsp-user", Input).value.strip() or None
        pwd = self.query_one("#rtsp-pass", Input).value or None
        self._lancar_player(self._com_credenciais(url, user, pwd))

    # ---- Aba Portas ----
    def _run_portas(self) -> None:
        host = self.query_one("#portas-host", Input).value.strip()
        if not host:
            self.notify(t("rtsp.nf_informe_host"), severity="warning")
            return
        self.query_one("#portas-tabela", DataTable).clear()
        self.run_worker(
            lambda: self._worker_portas(host),
            thread=True,
            exclusive=True,
            group=_GRUPO_PORTAS,
        )

    def _worker_portas(self, host: str) -> None:
        for porta, aberta in escanear_portas_camera(host).items():
            if _worker_cancelled():
                return
            status = t("rtsp.porta_aberta") if aberta else t("rtsp.porta_fechada")
            self.call_from_thread(
                self.query_one("#portas-tabela", DataTable).add_row, str(porta), status
            )
