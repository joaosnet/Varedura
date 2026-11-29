"""Perfis de plano na TUI: formulário em Configurações e plano ativo por rede.

Mixin leve — só importa ``monitor.plan_profiles`` (dados puros).  Detecção de
rede, contadores de franquia e histórico de velocidade são carregados sob
demanda, depois do primeiro frame.
"""

from __future__ import annotations

import datetime

from textual import work
from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, Input, Label, Select, Switch

from i18n import t
from monitor.plan_profiles import (
    ActiveNetwork,
    NetworkKind,
    PlanKind,
    PlanProfile,
    bind_to_network,
    describe_binding,
    find_profile,
    new_profile_id,
    profiles_from_prefs,
    profiles_to_prefs,
    quota_status,
    select_profile,
)
from varedura import termux_env

_NEW_PLAN = "__new__"
_AUTO = "__auto__"

# Campos extras do formulário: (id do widget, campo do perfil, chave i18n).
_TEXT_FIELDS = (
    ("plan-telefone", "telefone", "plans.telefone"),
    ("plan-whatsapp", "whatsapp", "plans.whatsapp"),
    ("plan-email", "email", "plans.email"),
)
_CONTRACT_TEXT_FIELDS = (
    ("plan-contract-number", "contract_number", "plans.contract_number"),
    ("plan-installation-address", "installation_address", "plans.installation_address"),
    ("plan-contract-date", "contract_date", "plans.contract_date"),
    ("plan-currency", "currency", "plans.currency"),
)
_CONTRACT_NUMBER_FIELDS = (
    ("plan-fidelity-months", "fidelity_months", "plans.fidelity_months"),
    ("plan-fidelity-benefit", "fidelity_benefit", "plans.fidelity_benefit"),
    ("plan-monthly-price", "monthly_price", "plans.monthly_price"),
    ("plan-promo-price", "promo_price", "plans.promo_price"),
    ("plan-due-day", "due_day", "plans.due_day"),
)
_REFERENCE_FIELDS = (
    ("plan-ref-avg", "ref_avg_pct", "plans.ref_avg"),
    ("plan-ref-instant", "ref_instant_pct", "plans.ref_instant"),
    ("plan-ref-latency", "ref_latency_ms", "plans.ref_latency"),
    ("plan-ref-jitter", "ref_jitter_ms", "plans.ref_jitter"),
    ("plan-ref-loss", "ref_loss_pct", "plans.ref_loss"),
    ("plan-ref-availability", "ref_availability_pct", "plans.ref_availability"),
)
_CONTRACT_PLACEHOLDERS = {
    "contract_number": "plans.contract_number_ph",
    "installation_address": "plans.installation_address_ph",
}
_ALL_TEXT = _TEXT_FIELDS + _CONTRACT_TEXT_FIELDS
_ALL_NUMBERS = _CONTRACT_NUMBER_FIELDS + _REFERENCE_FIELDS

PLANS_CSS = """
#plan-binding { color: $text-muted; height: auto; padding: 0 1; }
#network-plan-status { color: $text-muted; width: 100%; height: auto; padding: 0 1; margin-bottom: 1; }
"""


def _fmt_number(value: float) -> str:
    return f"{value:g}"


def _default_preset() -> str:
    """Régua de um plano novo: a brasileira só para quem usa o app em português."""
    from i18n import get_language

    return "br_anatel" if get_language() == "pt" else "custom"


def _fmt_optional(value: float) -> str:
    return f"{value:g}" if value else ""


def _fmt_speed(value: float) -> str:
    return f"{value:g}" if value > 0 else "—"


class PlansMixin:
    """Formulário de planos, seleção automática e acompanhamento de franquia."""

    def _init_plans_state(self) -> None:
        self._active_network: ActiveNetwork | None = None
        self._active_profile: PlanProfile | None = None
        self._active_profile_reason = ""
        self._plan_form_id = ""
        self._plan_form_binding: PlanProfile | None = None
        self._mobile_usage_bytes: int | None = None
        self._auto_speed_running = False
        self._speed_history_key: tuple | None = None
        self._speed_history_cache: list = []

    # -- dados ---------------------------------------------------------------
    def _plan_profiles(self) -> list[PlanProfile]:
        return profiles_from_prefs(self._network_config.get("plan_profiles"))

    def _manual_profile_id(self) -> str:
        return str(self._network_config.get("active_profile_id", "") or "")

    def _mobile_profile(self) -> PlanProfile | None:
        """Perfil que recebe o consumo de dados móveis do aparelho."""
        profile, _reason = select_profile(
            [p for p in self._plan_profiles() if p.kind is PlanKind.MOBILE],
            ActiveNetwork(NetworkKind.MOBILE),
        )
        return profile

    # -- plano ativo ---------------------------------------------------------
    def _refresh_active_plan(self) -> None:
        """Recalcula o plano aplicável e o propaga para teste e relatório."""
        profile, reason = select_profile(
            self._plan_profiles(), self._active_network, self._manual_profile_id()
        )
        self._active_profile, self._active_profile_reason = profile, reason
        try:
            from monitor.plan_profiles import apply_profile

            apply_profile(profile, self._active_network)
        except Exception:
            pass
        self._update_plan_status_label()
        try:
            self._refresh_contract_panel()
        except Exception:
            pass  # painel de contrato ainda não montado

    @work(thread=True, exclusive=True, group="plan-network")
    def _detect_active_network_bg(self) -> None:
        from monitor.netinfo import detect_active_network

        network = detect_active_network()
        self.call_from_thread(self._on_active_network, network)

    def _on_active_network(self, network: ActiveNetwork) -> None:
        changed = network != self._active_network
        self._active_network = network
        if changed or self._active_profile is None:
            self._refresh_active_plan()

    def _poll_plan_usage(self) -> None:
        """Chamado pelo poller (thread): acumula o consumo de dados móveis."""
        raw = termux_env.read_mobile_data_bytes() if termux_env.is_android() else None
        if raw is None:
            return
        profile = self._mobile_profile()
        if profile is None or not profile.has_quota:
            return
        from monitor.data_usage import get_usage_tracker

        self._mobile_usage_bytes = get_usage_tracker().update(profile, raw)

    def _record_speed_result(self, result) -> None:
        """Persiste a medição com o plano e a rede em que ela foi feita."""
        try:
            from monitor.data_usage import record_speed_sample
            from monitor.plan_profiles import SpeedSample

            network = self._active_network
            record_speed_sample(
                SpeedSample(
                    timestamp=getattr(result, "timestamp", None)
                    or datetime.datetime.now(),
                    down_mbps=float(result.download_mbps),
                    up_mbps=float(result.upload_mbps),
                    ping_ms=float(getattr(result, "ping_ms", 0.0) or 0.0),
                    provider=str(getattr(result, "provider_name", "") or ""),
                    server=str(getattr(result, "servidor", "") or ""),
                    profile_id=self._active_profile.id if self._active_profile else "",
                    network_kind=network.kind.value if network else "",
                )
            )
        except Exception:
            pass

    def _speed_history_samples(self) -> list:
        """Medições do plano ativo no ciclo, mais recentes primeiro (com cache)."""
        from monitor import data_usage

        profile = self._active_profile
        try:
            stat = data_usage.SPEED_HISTORY_FILE.stat()
            stamp = (stat.st_mtime_ns, stat.st_size)
        except OSError:
            stamp = (0, 0)
        key = (stamp, profile.id if profile else "", str(data_usage.SPEED_HISTORY_FILE))
        if key != self._speed_history_key:
            samples = data_usage.samples_for_report(profile)
            if profile is None:
                samples = [sample for sample in samples if not sample.profile_id]
            self._speed_history_cache = list(reversed(samples))
            self._speed_history_key = key
        return self._speed_history_cache

    def _speed_sample_counts(self, sample) -> bool:
        """A medição vale para o veredito do plano ativo (regra de cabo)?"""
        from monitor.contract_compliance import counts_for_verdict

        return counts_for_verdict(self._active_profile, sample.network_kind)

    @staticmethod
    def _speed_medium_label(sample) -> str:
        key = {
            "ethernet": "network.medium_ethernet",
            "wifi": "network.medium_wifi",
            "mobile": "network.medium_mobile",
        }.get(sample.network_kind)
        return t(key) if key else "—"

    def _speed_summary_text(self, samples: list) -> str:
        """Linha de resumo acima da tabela: quantas medições e a média vs. plano."""
        from monitor.contract_compliance import reference_for
        from monitor.plan_profiles import evaluate_speed

        profile = self._active_profile
        name = profile.name if profile else t("plans.status_none")
        if not samples:
            return t("network.speed_summary_empty", plan=name)
        counted = [sample for sample in samples if self._speed_sample_counts(sample)]
        if not counted:
            return t("network.speed_summary_unwired", plan=name, count=len(samples))
        preset, reference = reference_for(profile)
        verdict = evaluate_speed(
            profile,
            counted,
            average_min_pct=reference.avg_min_pct,
            instant_min_pct=reference.instant_min_pct,
        )
        if not preset.verdict:
            return t(
                "network.speed_summary_noref",
                plan=name,
                count=verdict.samples,
                down=f"{verdict.avg_down:.0f}",
                up=f"{verdict.avg_up:.0f}",
            )
        if verdict.status == "no_reference":
            return t(
                "network.speed_summary_noref",
                plan=name,
                count=verdict.samples,
                down=f"{verdict.avg_down:.0f}",
                up=f"{verdict.avg_up:.0f}",
            )
        return t(
            "network.speed_summary",
            plan=name,
            count=verdict.samples,
            down=f"{verdict.avg_down:.0f}",
            up=f"{verdict.avg_up:.0f}",
            pct_down=f"{verdict.pct_down:.0f}" if verdict.pct_down is not None else "—",
            pct_up=f"{verdict.pct_up:.0f}" if verdict.pct_up is not None else "—",
            verdict=t(
                "network.speed_verdict_ok"
                if verdict.status == "ok"
                else "network.speed_verdict_below"
            ),
        )

    def _plan_status_text(self, *, prefix: bool = True) -> str:
        profile = self._active_profile
        network = self._active_network
        net_txt = network.describe() if network is not None else ""
        if profile is None:
            base = t("plans.status_none")
            return f"{base} · {net_txt}" if net_txt else base
        parts = [t("plans.status_plan", name=profile.name) if prefix else profile.name]
        if profile.has_speed_reference:
            parts.append(
                t(
                    "plans.status_speed",
                    down=_fmt_speed(profile.down_mbps),
                    up=_fmt_speed(profile.up_mbps),
                )
            )
        if profile.has_quota:
            parts.append(self._quota_text(profile))
        if net_txt:
            parts.append(net_txt)
        if self._active_profile_reason == "manual":
            parts.append(t("plans.status_manual"))
        return " · ".join(parts)

    def _quota_text(self, profile: PlanProfile) -> str:
        measured = self._mobile_usage_bytes
        if measured is None:
            try:
                from monitor.data_usage import get_usage_tracker

                measured = get_usage_tracker().cycle_bytes(profile)
            except Exception:
                measured = 0
        status = quota_status(profile, measured)
        return t(
            "plans.status_quota",
            used=f"{status.used_gb:.2f}",
            total=_fmt_number(status.quota_gb),
            pct=f"{status.used_pct:.0f}",
            days=status.days_left,
        )

    def _update_plan_status_label(self) -> None:
        try:
            self.query_one("#network-plan-status", Label).update(self._plan_status_text())
        except Exception:
            pass

    # -- formulário ----------------------------------------------------------
    def _plan_select_options(self) -> list[tuple[str, str]]:
        options = [(profile.name, profile.id) for profile in self._plan_profiles()]
        options.append((t("plans.new_option"), _NEW_PLAN))
        return options

    def _plan_active_options(self) -> list[tuple[str, str]]:
        return [(t("plans.active_auto"), _AUTO)] + [
            (profile.name, profile.id) for profile in self._plan_profiles()
        ]

    def _compose_plan_settings(self) -> ComposeResult:
        from cli.ui_shared import load_consumer_info

        consumer = load_consumer_info()
        yield Label(t("consumer.section_title"), classes="section-title")
        yield Label(t("consumer.hint"), classes="hint-text")
        with Horizontal(classes="form-row"):
            yield Label(t("consumer.name"))
            yield Input(
                value=consumer["name"],
                placeholder=t("consumer.name_ph"),
                id="consumer-name",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("consumer.document"))
            yield Input(
                value=consumer["document"],
                placeholder=t("consumer.document_ph"),
                id="consumer-document",
            )

        profiles = self._plan_profiles()
        current = find_profile(profiles, self._plan_form_id) or (
            profiles[0] if profiles else None
        )
        self._plan_form_id = current.id if current else ""
        self._plan_form_binding = current
        kind_options = [
            (t("plans.kind_fixed"), PlanKind.FIXED.value),
            (t("plans.kind_mobile"), PlanKind.MOBILE.value),
        ]
        yield Label(t("plans.section_title"), classes="section-title")
        with Horizontal(classes="form-row"):
            yield Label(t("plans.active_label"))
            yield Select(
                self._plan_active_options(),
                value=self._manual_profile_id() or _AUTO,
                allow_blank=False,
                id="plan-active-select",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.select_label"))
            yield Select(
                self._plan_select_options(),
                value=current.id if current else _NEW_PLAN,
                allow_blank=False,
                id="plan-select",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.name"))
            yield Input(value=current.name if current else "", id="plan-name")
        with Horizontal(classes="form-row"):
            yield Label(t("plans.kind"))
            yield Select(
                kind_options,
                value=(current.kind if current else PlanKind.FIXED).value,
                allow_blank=False,
                id="plan-kind",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.operadora"))
            yield Input(value=current.operadora if current else "", id="plan-operadora")
        with Horizontal(classes="form-row"):
            yield Label(t("plans.plano"))
            yield Input(value=current.plano if current else "", id="plan-plano")
        with Horizontal(classes="form-row"):
            yield Label(t("settings.net_contracted_down"))
            yield Input(
                value=_fmt_number(current.down_mbps) if current else "",
                placeholder="0",
                id="net-down",
                type="number",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("settings.net_contracted_up"))
            yield Input(
                value=_fmt_number(current.up_mbps) if current else "",
                placeholder="0",
                id="net-up",
                type="number",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.quota"))
            yield Input(
                value=_fmt_number(current.quota_gb) if current else "",
                placeholder="0",
                id="plan-quota",
                type="number",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.cycle_start"))
            yield Input(
                value=current.cycle_start if current else "",
                placeholder="AAAA-MM-DD",
                id="plan-cycle-start",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.cycle_days"))
            yield Input(
                value=str(current.cycle_days) if current else "30",
                id="plan-cycle-days",
                type="integer",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.used_offset"))
            yield Input(
                value=_fmt_number(current.used_offset_gb) if current else "",
                placeholder="0",
                id="plan-used-offset",
                type="number",
            )
        for widget_id, attr, label in _TEXT_FIELDS:
            with Horizontal(classes="form-row"):
                yield Label(t(label))
                yield Input(value=str(getattr(current, attr, "") or ""), id=widget_id)
        yield Label(self._plan_binding_text(current), id="plan-binding")
        with Horizontal(classes="button-row"):
            yield Button(t("plans.btn_bind"), id="plan-bind")
            yield Button(t("plans.btn_unbind"), id="plan-unbind")
            yield Button(t("plans.btn_delete"), id="plan-delete", variant="error")

        from monitor.contract_compliance import PRESETS

        yield Label(t("plans.contract_section"), classes="section-title")
        yield Label(t("plans.contract_hint"), classes="hint-text")
        for widget_id, attr, label in _CONTRACT_TEXT_FIELDS:
            ph_key = _CONTRACT_PLACEHOLDERS.get(attr)
            placeholder = (
                t(ph_key)
                if ph_key
                else (
                    "AAAA-MM-DD" if attr == "contract_date" else t("plans.currency_default")
                )
            )
            with Horizontal(classes="form-row"):
                yield Label(t(label))
                yield Input(
                    value=str(getattr(current, attr, "") or ""),
                    placeholder=placeholder,
                    id=widget_id,
                )
        for widget_id, attr, label in _CONTRACT_NUMBER_FIELDS:
            with Horizontal(classes="form-row"):
                yield Label(t(label))
                yield Input(
                    value=_fmt_optional(getattr(current, attr, 0)),
                    placeholder="0",
                    id=widget_id,
                    type="number",
                )
        with Horizontal(classes="form-row"):
            yield Label(t("plans.wired_only"))
            yield Switch(
                value=bool(current.wired_only) if current else True, id="plan-wired-only"
            )
        yield Label(t("plans.reference_section"), classes="section-title")
        with Horizontal(classes="form-row"):
            yield Label(t("plans.reference_preset"))
            yield Select(
                [(t(f"contract.preset_{name}"), name) for name in PRESETS],
                value=current.reference_preset
                if current and current.reference_preset in PRESETS
                else _default_preset(),
                allow_blank=False,
                id="plan-reference-preset",
            )
        yield Label(t("plans.reference_hint"), classes="hint-text")
        for widget_id, attr, label in _REFERENCE_FIELDS:
            with Horizontal(classes="form-row"):
                yield Label(t(label))
                yield Input(
                    value=_fmt_optional(getattr(current, attr, 0)),
                    placeholder=t("plans.reference_default"),
                    id=widget_id,
                    type="number",
                )

        yield Label(t("autospeed.section_title"), classes="section-title")
        with Horizontal(classes="form-row"):
            yield Label(t("autospeed.peak_only"))
            yield Switch(
                value=bool(self._network_config.get("auto_speed_peak_only", False)),
                id="auto-speed-peak",
            )
        with Horizontal(classes="form-row"):
            yield Label(t("autospeed.interval"))
            yield Input(
                value=str(int(self._network_config.get("auto_speed_minutes", 0) or 0)),
                placeholder="0",
                id="auto-speed-minutes",
                type="integer",
            )
        status = {"background": False, "last_run": None}
        with Horizontal(classes="form-row"):
            yield Label(t("autospeed.background"))
            yield Switch(value=False, id="auto-speed-cron")
        yield Label(self._auto_speed_status_text(status), id="auto-speed-status")
        yield Label(t("autospeed.hint"), classes="hint-text")

    def _plan_binding_text(self, profile: PlanProfile | None) -> str:
        binding = describe_binding(profile) if profile else ""
        return t("plans.binding_label", binding=binding or t("plans.binding_none"))

    def _plan_fill_form(self, profile: PlanProfile | None) -> None:
        self._plan_form_id = profile.id if profile else ""
        self._plan_form_binding = profile
        values = {
            "#plan-name": profile.name if profile else "",
            "#plan-operadora": profile.operadora if profile else "",
            "#plan-plano": profile.plano if profile else "",
            "#net-down": _fmt_number(profile.down_mbps) if profile else "",
            "#net-up": _fmt_number(profile.up_mbps) if profile else "",
            "#plan-quota": _fmt_number(profile.quota_gb) if profile else "",
            "#plan-cycle-start": profile.cycle_start if profile else "",
            "#plan-cycle-days": str(profile.cycle_days) if profile else "30",
            "#plan-used-offset": _fmt_number(profile.used_offset_gb) if profile else "",
        }
        for widget_id, attr, _label in _ALL_TEXT:
            values[f"#{widget_id}"] = str(getattr(profile, attr, "") or "")
        for widget_id, attr, _label in _ALL_NUMBERS:
            values[f"#{widget_id}"] = _fmt_optional(getattr(profile, attr, 0))
        try:
            for selector, value in values.items():
                self.query_one(selector, Input).value = value
            self.query_one("#plan-wired-only", Switch).value = (
                bool(profile.wired_only) if profile else True
            )
            self.query_one("#plan-reference-preset", Select).value = (
                profile.reference_preset if profile else _default_preset()
            )
            self.query_one("#plan-kind", Select).value = (
                profile.kind if profile else PlanKind.FIXED
            ).value
            self.query_one("#plan-binding", Label).update(
                self._plan_binding_text(profile)
            )
        except Exception:
            pass

    def _plan_reload_selects(self) -> None:
        try:
            select = self.query_one("#plan-select", Select)
            with select.prevent(Select.Changed):
                select.set_options(self._plan_select_options())
                select.value = self._plan_form_id or _NEW_PLAN
            active = self.query_one("#plan-active-select", Select)
            with active.prevent(Select.Changed):
                active.set_options(self._plan_active_options())
                active.value = self._manual_profile_id() or _AUTO
        except Exception:
            pass

    def _plan_read_form(self) -> PlanProfile | None:
        """Lê o formulário; ``None`` = nada a salvar. Levanta ValueError se inválido."""

        def text(selector: str) -> str:
            return self.query_one(selector, Input).value.strip()

        def number(selector: str) -> float:
            raw = text(selector).replace(",", ".")
            value = float(raw) if raw else 0.0
            if value < 0:
                raise ValueError(selector)
            return value

        down, up = number("#net-down"), number("#net-up")
        quota, offset = number("#plan-quota"), number("#plan-used-offset")
        name = text("#plan-name")
        if not self._plan_form_id and not name and not (down or up or quota):
            return None
        cycle_start = text("#plan-cycle-start")
        if cycle_start:
            cycle_start = datetime.date.fromisoformat(cycle_start).isoformat()
        cycle_days = int(text("#plan-cycle-days") or 30)
        if not 1 <= cycle_days <= 366:
            raise ValueError("cycle_days")
        kind_value = self.query_one("#plan-kind", Select).value
        kind = PlanKind(kind_value) if isinstance(kind_value, str) else PlanKind.FIXED
        if not name:
            name = t(
                "plans.default_mobile_name"
                if kind is PlanKind.MOBILE
                else "plans.default_fixed_name"
            )
        if quota and not cycle_start:
            cycle_start = datetime.date.today().isoformat()
        base = self._plan_form_binding
        data = base.to_dict() if base is not None else {}
        data.update(
            id=self._plan_form_id or new_profile_id(name),
            name=name,
            kind=kind.value,
            operadora=text("#plan-operadora"),
            plano=text("#plan-plano"),
            down_mbps=down,
            up_mbps=up,
            quota_gb=quota,
            cycle_start=cycle_start,
            cycle_days=cycle_days,
            used_offset_gb=offset,
        )
        for widget_id, attr, _label in _ALL_TEXT:
            data[attr] = text(f"#{widget_id}")
        if data["contract_date"]:
            data["contract_date"] = datetime.date.fromisoformat(
                data["contract_date"]
            ).isoformat()
        for widget_id, attr, _label in _ALL_NUMBERS:
            data[attr] = number(f"#{widget_id}")
        due_day = data["due_day"]
        if due_day != int(due_day) or not (due_day == 0 or 1 <= due_day <= 31):
            raise ValueError("due_day")
        fidelity_months = data["fidelity_months"]
        if fidelity_months != int(fidelity_months) or not (0 <= fidelity_months <= 120):
            raise ValueError("fidelity_months")
        for pct_field in ("ref_avg_pct", "ref_instant_pct", "ref_loss_pct", "ref_availability_pct"):
            if not (0.0 <= data[pct_field] <= 100.0):
                raise ValueError(pct_field)
        if not data.get("currency"):
            data["currency"] = t("plans.currency_default")
        data["wired_only"] = bool(self.query_one("#plan-wired-only", Switch).value)
        preset = self.query_one("#plan-reference-preset", Select).value
        data["reference_preset"] = preset if isinstance(preset, str) else _default_preset()
        if base is None and kind is PlanKind.MOBILE:
            data["match_kind"] = NetworkKind.MOBILE.value
        profile = PlanProfile.from_dict(data)
        if profile is None:
            raise ValueError("name")
        return profile

    def _plans_collect_into(self, cfg: dict) -> bool:
        """Grava o formulário em ``cfg``. Devolve False (e notifica) se inválido."""
        try:
            self.query_one("#plan-select", Select)
        except Exception:
            return True  # aba Configurações ainda não montada
        try:
            profile = self._plan_read_form()
        except ValueError:
            self.notify(t("plans.invalid"), severity="error")
            return False
        from monitor.auto_speed import normalize_minutes

        try:
            raw_minutes = self.query_one("#auto-speed-minutes", Input).value.strip()
            cfg["auto_speed_minutes"] = normalize_minutes(raw_minutes or 0)
            cfg["auto_speed_peak_only"] = bool(
                self.query_one("#auto-speed-peak", Switch).value
            )
        except Exception:
            pass
        profiles = profiles_from_prefs(cfg.get("plan_profiles"))
        if profile is not None:
            previous = find_profile(profiles, profile.id)
            if previous is None:
                profiles.append(profile)
            else:
                profiles[profiles.index(previous)] = profile
                if previous.cycle_start != profile.cycle_start:
                    try:
                        from monitor.data_usage import get_usage_tracker

                        get_usage_tracker().reset(profile)
                    except Exception:
                        pass
            self._plan_form_id = profile.id
            self._plan_form_binding = profile
        cfg["plan_profiles"] = profiles_to_prefs(profiles)
        active = self.query_one("#plan-active-select", Select).value
        cfg["active_profile_id"] = (
            active
            if isinstance(active, str) and find_profile(profiles, active) is not None
            else ""
        )
        # Compatibilidade: ``contracted_*`` espelham o perfil fixo principal.
        fixed = next((p for p in profiles if p.kind is PlanKind.FIXED), None)
        if fixed is not None:
            cfg["contracted_down"] = fixed.down_mbps
            cfg["contracted_up"] = fixed.up_mbps
        try:
            from cli.ui_shared import save_consumer_info

            save_consumer_info(
                self.query_one("#consumer-name", Input).value,
                self.query_one("#consumer-document", Input).value,
            )
        except Exception:
            pass
        return True

    def _plans_after_save(self) -> None:
        self._auto_speed_after_save()
        self._plan_reload_selects()
        self._plan_fill_form(find_profile(self._plan_profiles(), self._plan_form_id))
        self._refresh_active_plan()

    # -- teste de velocidade automático -------------------------------------
    def _auto_speed_after_save(self) -> None:
        minutes = int(self._network_config.get("auto_speed_minutes", 0) or 0)
        try:
            # O valor pode ter sido ajustado (mínimo de 15 min).
            self.query_one("#auto-speed-minutes", Input).value = str(minutes)
        except Exception:
            pass
        try:
            wanted = bool(self.query_one("#auto-speed-cron", Switch).value)
        except Exception:
            return
        self._apply_auto_speed_background(wanted and minutes > 0)

    def _auto_speed_switch_changed(self, wanted: bool) -> None:
        """O interruptor age na hora: desligar remove a tarefa/cron sem salvar."""
        minutes = int(self._network_config.get("auto_speed_minutes", 0) or 0)
        if wanted and minutes <= 0:
            # Sem intervalo salvo não há o que agendar; o Salvar liga os dois.
            self.notify(t("autospeed.needs_interval"), severity="warning")
            return
        self._apply_auto_speed_background(wanted)

    def _auto_speed_status_text(self, status: dict) -> str:
        minutes = int(self._network_config.get("auto_speed_minutes", 0) or 0)
        last = status.get("last_run")
        return t(
            "autospeed.status",
            state=t("autospeed.state_on", minutes=minutes)
            if minutes > 0
            else t("autospeed.state_off"),
            background=t("termux.status_on")
            if status.get("background")
            else t("termux.status_off"),
            last=last.strftime("%d/%m %H:%M") if last else "—",
        )

    def _refresh_auto_speed_status(self, status: dict | None = None) -> None:
        if status is None:
            self._load_auto_speed_status_bg()
            return
        try:
            self.query_one("#auto-speed-status", Label).update(
                self._auto_speed_status_text(status)
            )
            switch = self.query_one("#auto-speed-cron", Switch)
            with switch.prevent(Switch.Changed):
                switch.value = bool(status.get("background"))
        except Exception:
            pass

    @work(thread=True, exclusive=True, group="auto-speed-status")
    def _load_auto_speed_status_bg(self) -> None:
        from monitor.auto_speed import describe_status

        status = describe_status()
        self.call_from_thread(self._refresh_auto_speed_status, status)

    @work(thread=True, exclusive=True, group="auto-speed-cron")
    def _apply_auto_speed_background(self, enabled: bool) -> None:
        """Liga/desliga o agendamento do sistema (tarefa no Windows, cron nos demais)."""
        from monitor.auto_speed import (
            describe_status,
            is_background_enabled,
            set_background_enabled,
        )

        if is_background_enabled() != enabled:
            ok, message = set_background_enabled(enabled)
            if not ok:
                self.call_from_thread(
                    self.notify,
                    t("autospeed.cron_failed", error=message),
                    severity="warning",
                )
            else:
                self.call_from_thread(
                    self.notify,
                    t("autospeed.cron_on") if enabled else t("autospeed.cron_off"),
                )
        self.call_from_thread(self._refresh_auto_speed_status, describe_status())

    def _auto_speed_tick(self) -> None:
        """A cada minuto: dispara um teste se o intervalo configurado venceu."""
        minutes = int(self._network_config.get("auto_speed_minutes", 0) or 0)
        if minutes <= 0 or self._auto_speed_running:
            return
        if getattr(self, "_speed_test_active", False):
            return
        from monitor.auto_speed import _in_peak_window, is_due, network_block_reason

        if network_block_reason(self._active_network) or not is_due(minutes):
            return
        if bool(self._network_config.get("auto_speed_peak_only", False)):
            if not _in_peak_window(self._active_profile, datetime.datetime.now()):
                return
        self._auto_speed_running = True
        self._run_auto_speed(minutes)

    @work(thread=True, exclusive=True, group="auto-speed")
    def _run_auto_speed(self, minutes: int) -> None:
        from monitor.auto_speed import run_scheduled

        try:
            outcome = run_scheduled(
                network=self._active_network,
                profile=self._active_profile,
                minutes=minutes,
                peak_only=bool(self._network_config.get("auto_speed_peak_only", False)),
            )
        except Exception as exc:
            outcome = {"status": "failed", "error": str(exc)[:120]}
        self.call_from_thread(self._finish_auto_speed, outcome)

    def _finish_auto_speed(self, outcome: dict) -> None:
        self._auto_speed_running = False
        status = outcome.get("status")
        if status == "ok":
            message = t(
                "autospeed.done",
                provider=outcome.get("provider", ""),
                down=outcome.get("download_mbps", 0),
                up=outcome.get("upload_mbps", 0),
            )
        elif status == "failed":
            message = t("autospeed.failed", error=outcome.get("error", ""))
        else:
            return
        self._refresh_auto_speed_status()
        try:
            self._network_log(message)
            from monitor.speed_tester import get_speed_tester

            self._render_speed_table(get_speed_tester().get_stats_snapshot())
            self._refresh_contract_panel()
        except Exception:
            pass  # aba Rede ainda não montada

    # -- eventos -------------------------------------------------------------
    # Mixins comuns não registram ``@on``: usamos o handler por nome (despachado
    # por classe no MRO) e o roteamento de botões do app.
    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id != "plan-select":
            return
        value = event.value if isinstance(event.value, str) else _NEW_PLAN
        profile = None if value == _NEW_PLAN else find_profile(self._plan_profiles(), value)
        self._plan_fill_form(profile)

    def _plans_handle_button(self, button_id: str | None) -> bool:
        handler = {
            "plan-bind": self._on_plan_bind,
            "plan-unbind": self._on_plan_unbind,
            "plan-delete": self._on_plan_delete,
        }.get(button_id or "")
        if handler is None:
            return False
        handler()
        return True

    def _on_plan_bind(self) -> None:
        network = self._active_network
        if network is None or network.kind is NetworkKind.UNKNOWN:
            self.notify(t("plans.bind_unknown"), severity="warning")
            self._detect_active_network_bg()
            return
        base = self._plan_form_binding or PlanProfile(id="", name="-")
        self._plan_form_binding = bind_to_network(base, network)
        self.query_one("#plan-binding", Label).update(
            self._plan_binding_text(self._plan_form_binding)
        )
        self.notify(t("plans.bound_pending", network=network.describe()))

    def _on_plan_unbind(self) -> None:
        base = self._plan_form_binding
        if base is None:
            return
        data = base.to_dict()
        data.update(match_kind="", match_ssid="", match_gateway="")
        self._plan_form_binding = PlanProfile.from_dict(data) or base
        self.query_one("#plan-binding", Label).update(
            self._plan_binding_text(self._plan_form_binding)
        )

    def _on_plan_delete(self) -> None:
        if not self._plan_form_id:
            self._plan_fill_form(None)
            return
        from cli.ui_shared import save_network_config

        cfg = dict(self._network_config)
        profiles = [p for p in self._plan_profiles() if p.id != self._plan_form_id]
        cfg["plan_profiles"] = profiles_to_prefs(profiles)
        if cfg.get("active_profile_id") == self._plan_form_id:
            cfg["active_profile_id"] = ""
        save_network_config(cfg)
        self._network_config = cfg
        self._plan_form_id = profiles[0].id if profiles else ""
        self._plans_after_save()
        self.notify(t("plans.deleted"))
