# Graph Report - Varedura  (2026-11-28)

## Corpus Check
- 119 files · ~180,809 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 6)

## Summary
- 3503 nodes · 9461 edges · 204 communities (95 shown, 109 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 690 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f3e03a93`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- speed_worker.py
- test_report_pdf.py
- SpeedSample
- test_textual_app.py
- test_termux_env.py
- CameraBridge
- rules.py
- load_network_config
- PingScheduler
- compute_health_score
- report_pdf.py
- network_repairs.py
- test_rtsp_modules.py
- re
- credenciais.py
- threading
- CamerasMixin
- test_network_diagnostics.py
- subprocess
- ContinuousSpeedTester
- test_camera_bridge.py
- test_network_repairs.py
- OutageTracker
- outage_log.py
- PlanProfile
- CommandResult
- steps
- WSLDockerCleaner
- contract_view.py
- server.py
- .compact_vhdx_files
- xiongmai.py
- PingTarget
- FFmpegRunner
- speed_providers.py
- Event
- XiongmaiNetIPClient
- test_speed_cleanup.py
- core.py
- test_port_catalog.py
- ExportDestinationScreen
- QualityAggregator
- ContractMixin
- test_fstrim_wsl_distros_checks_dd_trap_and_returncode
- install.ps1
- install.sh
- camera_engine.py
- SimetProvider
- termux_env.py
- camera_bridge.py
- test_networkmanager_checkpoint_receives_explicit_restore_answer
- fake_run_command
- time
- port_scanner.py
- discover_termux_tools
- test_quick_cleanup_reuses_central_cleaner
- mapa.py
- TermuxMixin
- LocationStore
- TargetPickerScreen
- tickets.py
- test_textual_cameras.py
- CameraFleetManager
- MLabNdt7Provider
- .docker_cleanup
- DailyLogWriter
- test_i18n_parity.py
- FakeProcess
- SpeedtestNetProvider
- testar_rtsp
- TermuxKeysMixin
- Detection
- set_keyboard_key
- t
- test_cleaner_lazy_daily_log_writer_and_context_manager
- textual_app.py
- test_bridge_restart_terminates_only_matching_orphan_ffmpeg
- is_termux
- video.py
- ._compose_cameras
- typing
- TargetSelection
- test_shutdown_close_resources_terminates_players
- has_claro_suite
- .cleanup_temp_files
- test_textual_termux.py
- admin_tasks.py
- auto_speed.py
- test_update_repository_states_and_cooldown
- test_compact_vhdx_async_skips_recreate_by_default_and_nonblocking
- test_outage_log.py
- textual_app.py
- geolocalizar
- os
- varedura
- termux_install.sh
- network_diagnostics.py
- ShutdownScreen
- stalker.py
- PlansMixin
- DataUsageTracker
- FastComProvider
- i18n/__init__.py
- speed_providers_http.py
- _ManualFuture
- PlanProfile
- ping_targets.py
- test_league_detector.py
- SofiaP2PClient
- t
- PingProbeResult
- paths.py
- QuotaStatus
- NetIPPacket

## God Nodes (most connected - your core abstractions)
1. `t()` - 268 edges
2. `VareduraTextualApp` - 220 edges
3. `WSLDockerCleaner` - 95 edges
4. `CamerasMixin` - 75 edges
5. `PlanProfile` - 58 edges
6. `CameraBridge` - 53 edges
7. `evaluate_contract()` - 45 edges
8. `PingTarget` - 45 edges
9. `PlansMixin` - 43 edges
10. `SpeedSample` - 40 edges

## Surprising Connections (you probably didn't know these)
- `ContractMixin` --uses--> `QualityAggregator`  [INFERRED]
  cli/textual_contract.py → monitor/outage_log.py
- `test_termux_password_dialog_hides_value_width_resets_rows_and_tools_no_dup()` --uses--> `TermuxKeysMixin`  [INFERRED]
  tests/test_textual_termux.py → cli/textual_termux_keys.py
- `VareduraTextualApp` --uses--> `LeagueDetectorState`  [INFERRED]
  cli/textual_app.py → monitor/league_detector.py
- `test_late_league_callback_cannot_reenable_disabled_detector()` --uses--> `LeagueDetectorState`  [INFERRED]
  tests/test_textual_app.py → monitor/league_detector.py
- `VareduraTextualApp` --uses--> `LeagueMatchDetector`  [INFERRED]
  cli/textual_app.py → monitor/league_detector.py

## Import Cycles
- 2-file cycle: `cli/textual_app.py -> cli/textual_cameras.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_contract.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_plans.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_termux.py -> cli/textual_app.py`

## Communities (204 total, 109 thin omitted)

### Community 0 - "speed_worker.py"
Cohesion: 0.24
Nodes (3): CloudflareProvider, main(), run_provider()

### Community 1 - "test_report_pdf.py"
Cohesion: 0.20
Nodes (17): init(), Evidence, ReportPayload, _speed_averages_for_chart(), _assert_a4(), _extract_text(), _pdf_reader(), _simple_payload() (+9 more)

### Community 2 - "SpeedSample"
Cohesion: 0.10
Nodes (23): _atomic_write(), load_speed_samples(), record_speed_sample(), samples_for_report(), _stored_medium(), SpeedSample, _FakeTester, _result() (+15 more)

### Community 3 - "test_textual_app.py"
Cohesion: 0.06
Nodes (36): _default_preset(), get_language(), PortInfo, PortScannerState, ProcessConnections, _patch_network(), test_capture_screenshot_saves_svg_and_txt(), test_contract_form_and_panel_follow_the_active_plan() (+28 more)

### Community 4 - "test_termux_env.py"
Cohesion: 0.14
Nodes (7): target_by_id(), target_catalog(), TargetCategory, test_catalog_has_stable_ids_and_unique_entries(), test_collect_android_telemetry_parses_sysfs_proc_and_ip(), fake_run(), test_native_text_dialog_parses_ok_and_cancel()

### Community 5 - "CameraBridge"
Cohesion: 0.12
Nodes (10): test_shutdown_oserror_still_terminates_process_shuts_executor_and_releases_lock(), _atomic_write_json(), CameraBridge, order(), _is_link_like(), _iso_now(), _parse_iso(), _read_json() (+2 more)

### Community 6 - "rules.py"
Cohesion: 0.08
Nodes (10): test_motion_heatmap(), test_stream_processor_pipeline(), ObjectDetector, YOLONanoDetector, ccw(), GeometricRule, MotionHeatmap, SpatialEvent (+2 more)

### Community 7 - "load_network_config"
Cohesion: 0.10
Nodes (19): load_network_config(), save_network_config(), _valid_legacy_host(), _verified_stored_app_ca(), prompt_change_external(), test_background_switch_in_settings_drives_the_scheduler(), test_settings_saves_auto_speed_interval(), test_speed_tab_shows_plan_history_including_background_runs() (+11 more)

### Community 8 - "PingScheduler"
Cohesion: 0.10
Nodes (27): _Flight, PingScheduler, loop(), SchedulerTargetSnapshot, TargetRole, _TargetState, _Clock, _gateway() (+19 more)

### Community 9 - "compute_health_score"
Cohesion: 0.24
Nodes (8): _clamp(), compute_health_score(), test_health_score_all_timeouts_is_critical(), test_health_score_falls_back_to_local_history_and_respects_window(), test_health_score_great_connection_is_top_tier(), test_health_score_laggy_is_lower_than_clean(), test_health_score_no_data_is_neutral(), test_health_score_speed_compliance_weights_10_percent()

### Community 11 - "report_pdf.py"
Cohesion: 0.10
Nodes (22): date_format(), counts_for_verdict(), _analysis_period(), build_consumer_report_pdf(), _add_id_row(), draw(), _field(), _draw_page_chrome() (+14 more)

### Community 12 - "network_repairs.py"
Cohesion: 0.06
Nodes (37): DiagnosisReport, ProbeKind, _action_id(), _certificate_is_ca(), visit(), _der_contains_fortinet_untrusted(), visit(), _der_tlvs() (+29 more)

### Community 13 - "test_rtsp_modules.py"
Cohesion: 0.08
Nodes (31): carregar_lista(), combinar_credenciais(), hosts_da_faixa(), normalizar_faixa(), _monta_url_teste(), _setup_resolver(), test_carregar_lista_arquivo_ausente(), test_carregar_lista_ignora_branco_e_comentarios() (+23 more)

### Community 14 - "re"
Cohesion: 0.07
Nodes (32): AdapterInfo, _clean_ssid(), detect_active_network(), detect_default_gateway(), _detect_unix(), _detect_windows(), _kind_from_interface(), _linux_adapters() (+24 more)

### Community 15 - "credenciais.py"
Cohesion: 0.08
Nodes (17): adicionar_par(), carregar_conhecidos(), carregar_vault(), CredencialIP, esquecer_ip(), lembrar_ip(), Par, _promover_caminho() (+9 more)

### Community 16 - "threading"
Cohesion: 0.08
Nodes (10): _is_linux_networkd_managed(), CameraCapabilities, obter_logger(), _base24(), detectar_redes(), _eh_privado_utilizavel(), _ip_primario(), _ips_hostname() (+2 more)

### Community 17 - "CamerasMixin"
Cohesion: 0.05
Nodes (11): CamerasMixin, _worker(), _widget(), monta(), monta(), _prog(), _escolher_arquivo_txt(), _redact() (+3 more)

### Community 18 - "test_network_diagnostics.py"
Cohesion: 0.09
Nodes (31): NetworkDiagnosticEngine, ProxyConfiguration, SnapshotCollector, _diagnose(), FakeBackend, FakeCommandRunner, _interface(), _snapshot() (+23 more)

### Community 19 - "subprocess"
Cohesion: 0.10
Nodes (17): _command(), _read_crontab(), set_cron_enabled(), _ffplay_disponivel(), salvar_snapshot(), _vlc_android_instalado(), test_contract_core_imports_no_interface_or_heavy_backend(), _probe_modules() (+9 more)

### Community 20 - "ContinuousSpeedTester"
Cohesion: 0.06
Nodes (13): ContinuousSpeedTester, SpeedStats, SpeedTestConfig, SpeedTestResult, test_bandwidth_worker_cancellation_is_observed_promptly(), test_continuous_loop_uses_the_same_reservation_path(), test_continuous_stop_cleans_active_drivers(), test_prepared_bandwidth_test_honors_cancel_before_worker_starts() (+5 more)

### Community 21 - "test_camera_bridge.py"
Cohesion: 0.21
Nodes (33): command(), make_bridge(), new_id(), put_command(), shutdown_executor(), test_active_session_json_not_overwritten_by_stale_or_conflicting_start(), test_capture_logs_only_sanitized_state_transitions(), test_catalog_is_sanitized_and_atomic() (+25 more)

### Community 24 - "test_network_repairs.py"
Cohesion: 0.18
Nodes (34): NetworkInterface, NetworkState, RepairExecutor, RepairKind, RepairStatus, _action(), _fake_der_certificate(), FakeRunner (+26 more)

### Community 25 - "OutageTracker"
Cohesion: 0.35
Nodes (7): OutageTracker, _at(), test_gateway_down_is_a_local_outage(), test_open_outage_is_capped_when_monitoring_stopped(), test_outage_opens_after_consecutive_failures_and_closes_on_reply(), test_outage_tracker_closes_external_outage_via_mtime_and_aggregator_flushes(), test_short_blip_is_not_an_outage()

### Community 26 - "outage_log.py"
Cohesion: 0.40
Nodes (4): load_outages(), Outage, _outage_from_dict(), _outage_to_dict()

### Community 28 - "PlanProfile"
Cohesion: 0.08
Nodes (39): _add_months(), evaluate_contract(), evidence_window(), fidelity_status(), FidelityStatus, _in_peak(), _months_elapsed(), _quality_check() (+31 more)

### Community 29 - "CommandResult"
Cohesion: 0.14
Nodes (11): CommandResult, RepairAction, RepairResult, RepairRunner, run(), run(), run(), run() (+3 more)

### Community 30 - "steps"
Cohesion: 0.10
Nodes (23): concurrency, cancel-in-progress, group, jobs, lint, test, name, runs-on (+15 more)

### Community 31 - "WSLDockerCleaner"
Cohesion: 0.07
Nodes (12): _powershell_encoded_command(), _ps_single_quoted(), _temp_file_path(), WSLDockerCleaner, _emit(), _drain_and_wait(), stream_reader(), test_elevated_command_skips_uac_when_already_admin_and_uses_exec_on_unix() (+4 more)

### Community 32 - "contract_view.py"
Cohesion: 0.16
Nodes (17): format_datetime(), ClauseCheck, ComplianceReport, adapter_rows(), AdapterRow, build_contract_panel(), complaint_text(), ContractPanelState (+9 more)

### Community 33 - "server.py"
Cohesion: 0.10
Nodes (10): _confirmation_required(), docker_full_cleanup(), docker_quick_cleanup(), docker_status(), _dry_run_preview(), get_logs(), _is_docker_running(), port_scan() (+2 more)

### Community 35 - "xiongmai.py"
Cohesion: 0.15
Nodes (7): encrypt_xiongmai_digest(), encrypt_xiongmai_password(), NetIPMsgId, PTZCommand, MockNetIPServer, test_netip_ptz_timer_cancelled_on_close_never_reconnects(), test_xiongmai_password_encryption()

### Community 36 - "PingTarget"
Cohesion: 0.15
Nodes (13): mask_ip(), NetworkHistoryRecord, NetworkSessionHistory, summarize_latencies(), PingTarget, _result(), test_csv_rows_are_contiguous_by_target_generation(), test_history_groups_targets_generations_and_sessions() (+5 more)

### Community 37 - "FFmpegRunner"
Cohesion: 0.12
Nodes (8): test_capture_snapshot_flags_and_redacted_403_classification(), test_hls_h264_uses_remux_without_audio(), test_snapshot_failure_is_reduced_to_safe_enum(), test_snapshot_is_published_atomically_with_subprocess_mock(), fake_run(), FFmpegRunner, HlsProcess, _replace_with_retry()

### Community 41 - "Event"
Cohesion: 0.05
Nodes (21): _bounded_daemon_call(), _collect_linux_dhcp_configuration(), CommandRunner, _detect_platform_name(), _drain_stream(), HttpObservation, _parse_nm_active_uuid(), _parse_nm_ipv4_method() (+13 more)

### Community 47 - "XiongmaiNetIPClient"
Cohesion: 0.17
Nodes (4): XiongmaiNetIPClient, _delayed_stop(), test_netip_client_workflow(), test_netip_multipacket_reassembly_garbage_resync_and_eof_close()

### Community 48 - "test_speed_cleanup.py"
Cohesion: 0.12
Nodes (11): BrasilBandaLargaProvider, _chrome_service(), _safe_quit(), _sane_ping(), FakeDriver, test_chrome_service_suppresses_console_window(), test_provider_cleanup_quits_and_clears_driver(), test_safe_quit_calls_quit() (+3 more)

### Community 49 - "core.py"
Cohesion: 0.09
Nodes (9): main(), quick_cleanup(), run_cmd(), _wait_enter_if_tty(), buscar_prefixos_por_asn(), obter_amostra_aleatoria(), obter_blocos_rede(), obter_espaco_amostral_completo() (+1 more)

### Community 50 - "test_port_catalog.py"
Cohesion: 0.15
Nodes (11): sort_key(), describe_port(), is_exposed(), _load(), test_catalog_keys_translated(), test_classify_exposure(), test_describe_port_ephemeral(), test_describe_port_known() (+3 more)

### Community 51 - "ExportDestinationScreen"
Cohesion: 0.18
Nodes (3): ExportDestinationScreen, test_export_destination_screen_validates_and_handles_browse_fallback(), on_mount()

### Community 52 - "QualityAggregator"
Cohesion: 0.27
Nodes (3): QualityAggregator, summarize_pings(), test_summarize_and_aggregate_pings()

### Community 54 - "test_fstrim_wsl_distros_checks_dd_trap_and_returncode"
Cohesion: 0.29
Nodes (4): test_fstrim_wsl_distros_checks_dd_trap_and_returncode(), fake_run(), test_recreate_vhdx_handles_existing_bak_and_async_never_calls_blocking_sleep(), fake_run_async()

### Community 55 - "install.ps1"
Cohesion: 0.27
Nodes (18): Add-ToUserPath(), Get-CmdVersion(), Ask-Action(), Check-Dependencies(), Confirm-Yes(), Detect-OS(), Do-Check(), Do-Install() (+10 more)

### Community 56 - "install.sh"
Cohesion: 0.28
Nodes (20): cmd_exists(), get_version(), is_installed(), main(), refresh_path(), install.sh script, ask_action(), check_dependencies() (+12 more)

### Community 58 - "camera_engine.py"
Cohesion: 0.13
Nodes (7): _build_stream_url(), CameraMetadata, _format_host(), UnifiedCameraSource, test_camera_engine_snapshot_uses_timeout_and_redacts_logs(), test_camera_engine_url_encoding_empty_username_and_ipv6(), test_unified_camera_source_netip()

### Community 60 - "termux_env.py"
Cohesion: 0.12
Nodes (19): test_collect_android_telemetry_battery_api_fallback_and_never_raises(), test_mobile_bytes_zombie_pid_and_wakelock_marker(), AndroidTelemetry, collect_android_telemetry(), _collect_battery(), _collect_ips(), _collect_memory(), _collect_proc_net_dev() (+11 more)

### Community 61 - "camera_bridge.py"
Cohesion: 0.06
Nodes (22): configurar(), RedactingFilter, RedactingFormatter, test_inventory_does_not_create_ghost_camera_for_matched_region(), test_inventory_id_survives_password_change_inside_vendor_path(), test_inventory_ids_are_stable_and_private_state_has_no_endpoint(), test_inventory_never_uses_ip_as_default_name(), test_redacting_formatter_covers_exception_text() (+14 more)

### Community 63 - "fake_run_command"
Cohesion: 0.07
Nodes (18): CleanupStepResult, _strip_powershell_clixml(), test_compact_vhdx_files_requests_elevation_and_falls_back(), test_compact_vhdx_reports_failure_when_diskpart_fails_without_optimize_vhd(), test_compact_vhdx_skips_recreate_unless_opted_in_and_tracks_partial_failure(), test_configure_wsl_sparse_elevates_manage_commands(), test_configure_wsl_sparse_skips_missing_docker_distros_and_keeps_config(), test_configure_wsl_sparse_warns_but_does_not_fail_when_manage_fails() (+10 more)

### Community 64 - "time"
Cohesion: 0.23
Nodes (6): _basename_cf(), _default_process_iter(), fetch_live_client_data(), _is_game_process(), _remote_address(), _validate_live_client_url()

### Community 66 - "port_scanner.py"
Cohesion: 0.09
Nodes (25): get_listening_ports(), get_process_connections_count(), get_system_network_stats(), _read_proc_meminfo(), _read_proc_net_totals(), run_full_scan(), _safe_net_connections(), search_port() (+17 more)

### Community 67 - "discover_termux_tools"
Cohesion: 0.29
Nodes (5): test_discover_termux_tools_builtins_claro_shortcuts_and_custom(), test_discover_termux_tools_ignores_invalid_custom_json(), discover_termux_tools(), _load_custom_termux_tools(), _safe_resolve()

### Community 68 - "test_quick_cleanup_reuses_central_cleaner"
Cohesion: 0.33
Nodes (3): __init__(), test_quick_cleanup_reuses_central_cleaner(), __init__()

### Community 69 - "mapa.py"
Cohesion: 0.22
Nodes (7): _eh_terra(), _gerar_bitmap(), _interp(), Pino, projetar_celula(), _px_para_latlon(), render()

### Community 71 - "TermuxMixin"
Cohesion: 0.10
Nodes (5): _format_bytes(), TermuxMixin, test_termux_services_list_and_toggle(), list_termux_services(), is_cron_update_enabled()

### Community 72 - "LocationStore"
Cohesion: 0.17
Nodes (4): test_runtime_subdirectory_link_is_rejected(), CameraLocation, LocationStore, _require_safe_child()

### Community 74 - "TargetPickerScreen"
Cohesion: 0.11
Nodes (5): TargetPickerScreen, on, pull_request, push, branches

### Community 75 - "tickets.py"
Cohesion: 0.21
Nodes (11): add_ticket(), _clean(), delete_ticket(), load_tickets(), _new_id(), _read(), resolve_ticket(), Ticket (+3 more)

### Community 76 - "test_textual_cameras.py"
Cohesion: 0.10
Nodes (27): number(), text(), RedeLocal, adicionar_regiao(), carregar_regioes(), Regiao, remover_regiao(), salvar_regioes() (+19 more)

### Community 77 - "CameraFleetManager"
Cohesion: 0.14
Nodes (6): CameraFleetManager, CameraProtocol, parse_camera_url(), test_camera_fleet_manager(), test_parse_camera_url(), test_register_camera_closes_replaced_camera()

### Community 78 - "MLabNdt7Provider"
Cohesion: 0.14
Nodes (3): MLabNdt7Provider, _WebSocket, SpeedTestResult

### Community 79 - ".docker_cleanup"
Cohesion: 0.13
Nodes (5): cleanup_label(), run_cleanup_steps(), test_container_step_only_prunes_stopped_containers(), test_image_step_does_not_stop_containers_before_prune(), test_normalize_cleanup_steps_preserves_explicit_empty_list()

### Community 80 - "DailyLogWriter"
Cohesion: 0.11
Nodes (9): DailyLogWriter, test_daily_log_writer_async_ui_write_and_future_handling(), async_ui(), run_in_loop(), test_daily_log_writer_closes_coroutine_on_error(), test_daily_log_writer_reopens_if_fp_closed_externally(), test_daily_log_writer_thread_safety(), test_daily_log_writer_ui_write_outside_lock_no_deadlock() (+1 more)

### Community 81 - "test_i18n_parity.py"
Cohesion: 0.29
Nodes (5): _field_names(), _load_locale(), test_i18n_all_values_non_empty_strings(), test_i18n_placeholder_parity(), test_i18n_pt_en_key_parity()

### Community 83 - "FakeProcess"
Cohesion: 0.16
Nodes (4): FakeProcess, FakeRunner, fake_popen(), CaptureResult

### Community 84 - "SpeedtestNetProvider"
Cohesion: 0.18
Nodes (4): SpeedtestNetProvider, test_every_bandwidth_provider_runs_in_an_isolated_worker(), test_speedtest_provider_uses_isolated_json_subprocess(), fake_popen()

### Community 85 - "testar_rtsp"
Cohesion: 0.08
Nodes (12): _load_camera_backend(), escanear_portas_camera(), escanear_rede(), _probe(), ResultadoRTSP, _strip_userinfo(), testar_porta(), testar_rtsp() (+4 more)

### Community 86 - "TermuxKeysMixin"
Cohesion: 0.12
Nodes (3): TermuxKeysMixin, has_native_dialog(), native_text_dialog()

### Community 87 - "Detection"
Cohesion: 0.07
Nodes (19): test_detector_1to1_greedy_tracking_no_duplicate_track_ids(), test_geometric_line_intersection(), test_iou_calculation(), test_line_crossing_rule(), test_nms_suppression(), test_point_in_polygon(), test_rules_handle_track_id_zero_explicitly(), test_stream_processor_monotonic_low_fps_and_listener_outside_lock() (+11 more)

### Community 88 - "set_keyboard_key"
Cohesion: 0.15
Nodes (10): test_extra_keys_macros_and_temporary_keyboard_key(), test_publish_export_copies_to_shared_documents(), extra_key_macros(), visit(), _is_redundant_shortcut(), publish_export(), _read_extra_keys(), set_keyboard_key() (+2 more)

### Community 89 - "t"
Cohesion: 0.04
Nodes (10): VareduraTextualApp, format_duration(), PingStats, test_additional_targets_do_not_update_primary_health_sparkline(), test_callback_from_previous_network_run_is_discarded(), test_late_league_callback_cannot_reenable_disabled_detector(), test_shutdown_stop_monitors_sets_events(), test_startup_merge_and_pause_resume_generation_guard() (+2 more)

### Community 90 - "test_cleaner_lazy_daily_log_writer_and_context_manager"
Cohesion: 0.33
Nodes (3): test_cleaner_lazy_daily_log_writer_and_context_manager(), close(), close()

### Community 91 - "textual_app.py"
Cohesion: 0.06
Nodes (13): columns_for(), layout_tier(), merge_visible_selection(), RepairConfirmationScreen, run_textual_app(), theme_name(), get_supported_languages(), main() (+5 more)

### Community 93 - "is_termux"
Cohesion: 0.16
Nodes (5): test_env_detection_flags(), get_termux_prefix(), has_docker(), is_termux(), should_show_docker_tab()

### Community 95 - "video.py"
Cohesion: 0.05
Nodes (37): _redact_arg(), redact_sensitive(), abrir_stream(), _achar_exe(), classificar_erro_rtsp(), descobrir_stream(), detectar_player(), _drain_stderr() (+29 more)

### Community 97 - "typing"
Cohesion: 0.22
Nodes (4): __getattr__(), StalkerConfig, test_legacy_defaults_never_restore_speculative_external_target(), test_legacy_monitor_returns_without_ping_when_onboarding_is_incomplete()

### Community 98 - "TargetSelection"
Cohesion: 0.29
Nodes (3): TargetSelection, test_selection_enforces_five_persistent_and_primary(), test_selection_round_trip_and_legacy_migration()

### Community 103 - "test_textual_termux.py"
Cohesion: 0.20
Nodes (12): isolated_termux_env(), test_docker_tab_visibility_in_termux_mode(), test_narrow_mobile_dashboard_layout_and_quick_actions(), test_termux_hub_claro_and_services_subtabs(), test_termux_lol_disabled_and_outage_notifications(), test_termux_onboarding_non_blocking_f12_and_screenshot(), test_termux_password_dialog_hides_value_width_resets_rows_and_tools_no_dup(), test_termux_tool_launcher_modes_and_arg_guard() (+4 more)

### Community 104 - "admin_tasks.py"
Cohesion: 0.12
Nodes (5): main(), parse_args(), main(), test_admin_tasks_closes_cleaner_in_finally(), test_run_as_admin_checks_shellexecute_rc_cwd_argv_and_modes()

### Community 105 - "auto_speed.py"
Cohesion: 0.10
Nodes (23): describe_status(), _in_peak_window(), is_background_enabled(), is_cron_enabled(), is_due(), last_run(), _load_state(), main() (+15 more)

### Community 110 - "test_outage_log.py"
Cohesion: 0.17
Nodes (6): _atomic_write(), load_quality_samples(), monitored_seconds(), record_quality_sample(), test_quality_samples_round_trip_and_monitored_time(), test_scheduled_quality_burst_records_sample_and_outage()

### Community 111 - "textual_app.py"
Cohesion: 0.04
Nodes (32): _add_common_status_rows(), anatel_minimums(), build_cleanup_status_panel(), build_cleanup_steps_table(), build_dashboard_status(), build_scanner_tables(), build_settings_status_table(), build_tool_option() (+24 more)

### Community 112 - "geolocalizar"
Cohesion: 0.25
Nodes (4): Geo, geolocalizar(), test_rede_colliding_24_keeps_primario_and_geo_no_permanent_error_cache(), fake_urlopen()

### Community 116 - "os"
Cohesion: 0.08
Nodes (26): _write_prefs_atomic(), _salvar_json(), test_graphify_artifact_excludes_private_runtime_sources(), test_cli_status_and_check_json(), test_cron_toggle_preserves_other_entries(), test_resolve_github_token_precedence_and_no_secret_in_label(), test_run_git_authenticated_uses_ephemeral_askpass_and_redacts(), fake_run() (+18 more)

### Community 145 - "network_diagnostics.py"
Cohesion: 0.05
Nodes (45): classify_diagnosis(), _collect_proxy_configuration(), Confidence, _default_route_command(), DiagnosticCancelled, DiagnosticOptions, Evidence, _evidence_for_snapshot() (+37 more)

### Community 146 - "ShutdownScreen"
Cohesion: 0.08
Nodes (5): _cleanup_checkbox_id(), RichRenderable, ShutdownScreen, TargetPingCard, cleanup_label_key()

### Community 148 - "stalker.py"
Cohesion: 0.04
Nodes (49): collect_network_snapshot(), get_speed_tester(), analyze_lag_source(), check_keyboard(), ContractInfo, export_combined_report(), _flush_stdin(), _generate_combined_pdf_worker() (+41 more)

### Community 175 - "PlansMixin"
Cohesion: 0.07
Nodes (3): _fmt_number(), _fmt_optional(), PlansMixin

### Community 184 - "FastComProvider"
Cohesion: 0.12
Nodes (4): FastComProvider, get_multi_provider(), MultiProviderSpeedTester, ProgressState

### Community 185 - "i18n/__init__.py"
Cohesion: 0.16
Nodes (6): _detect_system_language(), _load_preference(), _load_translations(), _normalize_locale(), save_preference(), set_language()

### Community 188 - "speed_providers_http.py"
Cohesion: 0.10
Nodes (8): _ChunkStream, http_download_worker(), worker(), http_upload_worker(), worker(), measure_parallel(), add(), start_continuous_testing()

### Community 193 - "PlanProfile"
Cohesion: 0.07
Nodes (31): _fmt_speed(), get_usage_tracker(), ActiveNetwork, apply_profile(), bind_to_network(), describe_binding(), evaluate_speed(), find_profile() (+23 more)

### Community 196 - "ping_targets.py"
Cohesion: 0.05
Nodes (29): build_ping_command(), create_custom_target(), _drain_pipe_text(), _failure_status(), HostKind, _is_android_env(), parse_ping_latency(), PingStatus (+21 more)

### Community 198 - "test_league_detector.py"
Cohesion: 0.07
Nodes (36): _is_game_port(), LeagueCandidate, LeagueDetectionResult, LeagueDetectorState, LeagueEndpoint, LeagueMatchDetector, loop(), mask_endpoint_ip() (+28 more)

### Community 201 - "t"
Cohesion: 0.05
Nodes (7): TicketScreen, build_ports_summary(), is_mcp_configured(), save_git_autoupdate_pref(), toggle_mcp_config(), t(), classify_exposure()

### Community 202 - "PingProbeResult"
Cohesion: 0.22
Nodes (3): PingProbeResult, PingSample, fake_probe()

### Community 217 - "NetIPPacket"
Cohesion: 0.23
Nodes (4): NetIPPacket, handler(), test_netip_packet_incomplete_buffer(), test_netip_packet_serialization()

## Knowledge Gaps
- **1 isolated node(s):** `varedura`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 1203 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **109 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `t()` connect `t` to `test_report_pdf.py`, `test_textual_app.py`, `load_network_config`, `report_pdf.py`, `test_rtsp_modules.py`, `credenciais.py`, `threading`, `CamerasMixin`, `ShutdownScreen`, `stalker.py`, `PlanProfile`, `WSLDockerCleaner`, `contract_view.py`, `.compact_vhdx_files`, `PingTarget`, `PlansMixin`, `core.py`, `ExportDestinationScreen`, `ContractMixin`, `i18n/__init__.py`, `PlanProfile`, `port_scanner.py`, `TermuxMixin`, `TargetPickerScreen`, `tickets.py`, `.docker_cleanup`, `testar_rtsp`, `TermuxKeysMixin`, `t`, `textual_app.py`, `._execute_network_export`, `._compose_cameras`, `has_claro_suite`, `.cleanup_temp_files`, `admin_tasks.py`, `textual_app.py`, `os`?**
  _High betweenness centrality (0.171) - this node is a cross-community bridge._
- **Are the 17 inferred relationships involving `VareduraTextualApp` (e.g. with `ExportDestinationScreen` and `RepairConfirmationScreen`) actually correct?**
  _`VareduraTextualApp` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `varedura` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `SpeedSample` be split into smaller, more focused modules?**
  _Cohesion score 0.09634551495016612 - nodes in this community are weakly interconnected._
- **Why does `VareduraTextualApp` connect `t` to `SpeedSample`, `test_textual_app.py`, `test_termux_env.py`, `load_network_config`, `PingScheduler`, `network_repairs.py`, `CamerasMixin`, `ShutdownScreen`, `network_diagnostics.py`, `test_network_repairs.py`, `CommandResult`, `PingTarget`, `PlansMixin`, `ExportDestinationScreen`, `ContractMixin`, `ping_targets.py`, `test_league_detector.py`, `TermuxMixin`, `t`, `TargetPickerScreen`, `test_textual_cameras.py`, `DailyLogWriter`, `TermuxKeysMixin`, `textual_app.py`, `is_termux`, `._execute_network_export`, `TargetSelection`, `test_shutdown_close_resources_terminates_players`, `test_textual_termux.py`, `textual_app.py`, `os`?**
  _High betweenness centrality (0.085) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `WSLDockerCleaner` (e.g. with `DailyLogWriter` and `docker_full_cleanup()`) actually correct?**
  _`WSLDockerCleaner` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_textual_app.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05754475703324808 - nodes in this community are weakly interconnected._