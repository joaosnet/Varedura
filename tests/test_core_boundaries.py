"""Fronteira do núcleo: regra de contrato não depende de nenhuma interface.

Os módulos abaixo precisam continuar utilizáveis por qualquer front-end (TUI,
laudo, app nativo, API), então não podem importar Textual, Rich nem ``cli``.
"""

from __future__ import annotations

import json
import subprocess
import sys

CORE_MODULES = (
    "monitor.plan_profiles",
    "monitor.contract_compliance",
    "monitor.contract_view",
    "monitor.outage_log",
    "monitor.tickets",
    "monitor.data_usage",
)
FORBIDDEN = ("textual", "rich", "cli", "matplotlib", "requests")


def test_contract_core_imports_no_interface_or_heavy_backend():
    script = (
        "import json, sys\n"
        f"for name in {CORE_MODULES!r}: __import__(name)\n"
        f"print(json.dumps([m for m in {FORBIDDEN!r} if m in sys.modules]))"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )
    assert json.loads(result.stdout) == []
