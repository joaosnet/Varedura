"""Regiões salvas (cartões fixos): faixas remotas e câmeras únicas.

Persistido em regioes.json (texto puro, gitignored). Cada região vira um
cartão clicável na aba de rede, ao lado das redes locais detectadas.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from rtsp import DATA_DIR as _DIR
from rtsp.log import obter_logger

_log = obter_logger("regioes")

ARQUIVO_REGIOES = _DIR / "regioes.json"

TIPO_REDE = "rede"
TIPO_CAMERA = "camera"


@dataclass
class Regiao:
    """Uma região salva: faixa de rede ('rede') ou câmera única ('camera')."""

    rotulo: str
    tipo: str              # "rede" | "camera"
    endereco: str          # rede: "200.150.10" ou CIDR "10.0.0.0/22" | camera: host/IP/DDNS
    porta: int = 554       # usado no tipo "camera"
    caminho: str = ""      # opcional p/ camera (ex.: "/stream1")

    def chave(self) -> tuple:
        return (self.tipo, self.endereco, self.porta, self.caminho)

    def descricao(self) -> str:
        if self.tipo == TIPO_CAMERA:
            alvo = f"{self.endereco}:{self.porta}"
        elif "/" in self.endereco:
            alvo = self.endereco
        else:
            alvo = f"{self.endereco}.x"
        return f"📍 {self.rotulo} · {alvo}"


def _salvar_json(caminho: Path, dados: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_tmp = tempfile.mkstemp(
        dir=caminho.parent,
        prefix=f".{caminho.name}.",
        suffix=".tmp",
    )
    tmp = Path(raw_tmp)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(dados, stream, ensure_ascii=False, indent=2)
        for attempt in range(1, 6):
            try:
                os.replace(tmp, caminho)
                return
            except (PermissionError, OSError):
                if attempt == 5:
                    raise
                time.sleep(0.05 * attempt)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


def carregar_regioes() -> list[Regiao]:
    """Lê regioes.json. Ausente/corrompido -> lista vazia (loga warning)."""
    if not ARQUIVO_REGIOES.exists():
        return []
    try:
        dados = json.loads(ARQUIVO_REGIOES.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError, UnicodeError) as exc:
        _log.warning("Falha ao ler regiões (%s): %s", ARQUIVO_REGIOES, exc)
        return []

    if not isinstance(dados, dict):
        _log.warning("Formato inválido em regiões (%s): esperado dict", ARQUIVO_REGIOES)
        return []
    bruto = dados.get("regioes", [])
    if not isinstance(bruto, list):
        _log.warning("Campo 'regioes' inválido em %s", ARQUIVO_REGIOES)
        return []

    regioes: list[Regiao] = []
    for item in bruto:
        if not isinstance(item, dict):
            continue
        rotulo = item.get("rotulo")
        endereco = item.get("endereco")
        tipo = item.get("tipo", TIPO_REDE)
        caminho = item.get("caminho", "")
        if not isinstance(rotulo, str) or not isinstance(endereco, str):
            continue
        if not isinstance(tipo, str) or not isinstance(caminho, str):
            continue
        try:
            porta_raw = item.get("porta", 554)
            if isinstance(porta_raw, bool):
                continue
            porta = int(porta_raw)
        except (TypeError, ValueError):
            continue
        regioes.append(
            Regiao(
                rotulo=rotulo,
                tipo=tipo,
                endereco=endereco,
                porta=porta,
                caminho=caminho,
            )
        )
    _log.info("Regiões carregadas: %d", len(regioes))
    return regioes


def salvar_regioes(regioes: list[Regiao]) -> None:
    _salvar_json(
        ARQUIVO_REGIOES, {"version": 1, "regioes": [asdict(r) for r in regioes]}
    )
    _log.info("Regiões salvas: %d", len(regioes))


def adicionar_regiao(
    regioes: list[Regiao],
    rotulo: str,
    tipo: str,
    endereco: str,
    porta: int = 554,
    caminho: str = "",
) -> bool:
    """Acrescenta se ainda não existe (mesma chave). False se duplicado."""
    nova = Regiao(rotulo=rotulo, tipo=tipo, endereco=endereco, porta=porta, caminho=caminho)
    if any(r.chave() == nova.chave() for r in regioes):
        return False
    regioes.append(nova)
    return True


def remover_regiao(regioes: list[Regiao], indice: int) -> None:
    if 0 <= indice < len(regioes):
        regioes.pop(indice)
