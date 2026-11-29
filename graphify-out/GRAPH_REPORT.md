# Graph Report - Varedura  (2026-11-28)

## Corpus Check
- 119 files · ~180,607 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 5)

## Summary
- 3498 nodes · 9484 edges · 227 communities (102 shown, 125 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 775 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6821fa97`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- NetworkSnapshot
- get_speed_tester
- SpeedSample
- test_textual_app.py
- test_termux_env.py
- CameraBridge
- AIStreamProcessor
- load_network_config
- PingScheduler
- compute_health_score
- report_pdf.py
- network_repairs.py
- test_rtsp_modules.py
- re
- resolver_ip
- threading
- CamerasMixin
- test_network_diagnostics.py
- subprocess
- ContinuousSpeedTester
- test_camera_bridge.py
- test_network_repairs.py
- outage_log.py
- time
- evaluate_contract
- CommandResult
- ci.yml
- .run_command_async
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
- ipaddress
- test_port_catalog.py
- ExportDestinationScreen
- PingStatus
- ContractMixin
- contract_compliance.py
- install.ps1
- install.sh
- camera_engine.py
- SimetProvider
- termux_env.py
- camera_bridge.py
- regioes.py
- fake_run_command
- time
- port_scanner.py
- test_android_adaptations.py
- handle_key
- mapa.py
- TermuxMixin
- LocationStore
- TargetPickerScreen
- tickets.py
- test_textual_cameras.py
- CameraFleetManager
- MLabNdt7Provider
- run_cleanup_steps
- DailyLogWriter
- test_i18n_parity.py
- FakeProcess
- SpeedtestNetProvider
- testar_rtsp
- TermuxKeysMixin
- Detection
- set_keyboard_key
- t
- quick_cleanup
- test_layout.py
- test_bridge_restart_terminates_only_matching_orphan_ffmpeg
- is_android
- .run_elevated_command
- subprocess
- ._compose_cameras
- typing
- TargetSelection
- pytest
- test_ai_vision.py
- .cleanup_temp_files
- test_textual_termux.py
- admin_tasks.py
- auto_speed.py
- GeometricRule
- test_compact_vhdx_async_skips_recreate_by_default_and_nonblocking
- detect_active_network
- textual_app.py
- socket
- _HangingPopen
- os
- varedura
- termux_install.sh
- LeagueMatchDetector
- network_diagnostics.py
- ShutdownScreen
- test_auto_speed.py
- stalker.py
- PlansMixin
- MotionHeatmap
- run_textual_app
- DataUsageTracker
- speed_tester.py
- speed_worker.py
- i18n/__init__.py
- on
- speed_providers_http.py
- RepairConfirmationScreen
- _ManualFuture
- PlanProfile
- ._get_all_vhdx_paths
- ping_targets.py
- test_league_detector.py
- SofiaP2PClient
- ._render_ports_table
- PingProbeResult
- test_network_ui.py
- steps
- LeagueEndpoint
- TicketScreen
- .__init__
- test
- .configure_wsl_sparse_async
- paths.py
- QuotaStatus
- ContractInfo
- get_top_network_hogs
- test_mcp_quick_cleanup_requires_confirmation

## God Nodes (most connected - your core abstractions)
1. `t()` - 268 edges
2. `VareduraTextualApp` - 220 edges
3. `WSLDockerCleaner` - 95 edges
4. `CamerasMixin` - 75 edges
5. `PlanProfile` - 65 edges
6. `CameraBridge` - 53 edges
7. `PingTarget` - 50 edges
8. `evaluate_contract()` - 46 edges
9. `PlansMixin` - 43 edges
10. `SpeedSample` - 41 edges

## Surprising Connections (you probably didn't know these)
- `sample()` --calls--> `QualitySample`  [EXTRACTED]
  tests/test_contract_compliance.py → monitor/outage_log.py
- `test_windows_elevated_command_uses_temp_files_not_start_process_redirects()` --calls--> `WSLDockerCleaner`  [EXTRACTED]
  tests/test_docker_cleanup.py → docker_cleaner/core.py
- `test_line_crossing_rule()` --uses--> `EventSeverity`  [INFERRED]
  tests/test_ai_vision.py → varedura/ai_vision/rules.py
- `VareduraTextualApp` --uses--> `ProbeKind`  [INFERRED]
  cli/textual_app.py → monitor/network_diagnostics.py
- `_report()` --uses--> `ProbeKind`  [INFERRED]
  tests/test_network_repairs.py → monitor/network_diagnostics.py

## Import Cycles
- 2-file cycle: `cli/textual_app.py -> cli/textual_cameras.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_plans.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_contract.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_termux.py -> cli/textual_app.py`

## Communities (227 total, 125 thin omitted)

### Community 0 - "NetworkSnapshot"
Cohesion: 0.10
Nodes (14): classify_diagnosis(), collect_network_snapshot(), Confidence, DiagnosticOptions, Evidence, _evidence_for_snapshot(), _failure_probe(), FailureCause (+6 more)

### Community 1 - "get_speed_tester"
Cohesion: 0.12
Nodes (16): get_speed_tester(), export_combined_report(), _generate_combined_pdf_worker(), get_export_status(), get_last_export_path(), prompt_export_report(), snapshot_ping_history(), wait_for_export() (+8 more)

### Community 2 - "SpeedSample"
Cohesion: 0.15
Nodes (13): build_report(), _atomic_write(), load_speed_samples(), record_speed_sample(), samples_for_report(), _stored_medium(), SpeedSample, _pdf_text() (+5 more)

### Community 3 - "test_textual_app.py"
Cohesion: 0.06
Nodes (35): _default_preset(), PortInfo, PortScannerState, ProcessConnections, _patch_network(), test_capture_screenshot_saves_svg_and_txt(), test_contract_form_and_panel_follow_the_active_plan(), test_desktop_export_dialog_persisted_evidence_and_auto_open() (+27 more)

### Community 4 - "test_termux_env.py"
Cohesion: 0.09
Nodes (11): test_collect_android_telemetry_parses_sysfs_proc_and_ip(), fake_run(), test_discover_termux_tools_builtins_claro_shortcuts_and_custom(), test_discover_termux_tools_ignores_invalid_custom_json(), test_native_text_dialog_parses_ok_and_cancel(), test_root_and_claro_suite_detection(), discover_termux_tools(), has_claro_suite() (+3 more)

### Community 5 - "CameraBridge"
Cohesion: 0.10
Nodes (13): test_runtime_subdirectory_link_is_rejected(), test_shutdown_oserror_still_terminates_process_shuts_executor_and_releases_lock(), _atomic_write_json(), CameraBridge, order(), _is_link_like(), _iso_now(), _parse_iso() (+5 more)

### Community 6 - "AIStreamProcessor"
Cohesion: 0.14
Nodes (6): test_stream_processor_monotonic_low_fps_and_listener_outside_lock(), detect(), test_stream_processor_pipeline(), SpatialEvent, AIStreamProcessor, VideoFrame

### Community 7 - "load_network_config"
Cohesion: 0.10
Nodes (19): load_network_config(), save_network_config(), _valid_legacy_host(), _verified_stored_app_ca(), prompt_change_external(), test_background_switch_in_settings_drives_the_scheduler(), test_settings_saves_auto_speed_interval(), test_speed_tab_shows_plan_history_including_background_runs() (+11 more)

### Community 8 - "PingScheduler"
Cohesion: 0.11
Nodes (26): PingScheduler, loop(), TargetRole, _TargetState, target_by_id(), _Clock, _gateway(), _league() (+18 more)

### Community 9 - "compute_health_score"
Cohesion: 0.24
Nodes (8): _clamp(), compute_health_score(), test_health_score_all_timeouts_is_critical(), test_health_score_falls_back_to_local_history_and_respects_window(), test_health_score_great_connection_is_top_tier(), test_health_score_laggy_is_lower_than_clean(), test_health_score_no_data_is_neutral(), test_health_score_speed_compliance_weights_10_percent()

### Community 11 - "report_pdf.py"
Cohesion: 0.08
Nodes (36): set_language(), counts_for_verdict(), Evidence, _analysis_period(), build_consumer_report_pdf(), _add_id_row(), draw(), _field() (+28 more)

### Community 12 - "network_repairs.py"
Cohesion: 0.06
Nodes (36): DiagnosisReport, ProbeKind, _system_ssl_context(), _action_id(), _certificate_is_ca(), visit(), _der_contains_fortinet_untrusted(), visit() (+28 more)

### Community 13 - "test_rtsp_modules.py"
Cohesion: 0.08
Nodes (32): carregar_lista(), combinar_credenciais(), hosts_da_faixa(), normalizar_faixa(), InfoStream, _monta_url_teste(), _setup_resolver(), test_carregar_lista_arquivo_ausente() (+24 more)

### Community 14 - "re"
Cohesion: 0.08
Nodes (29): AdapterInfo, _clean_ssid(), detect_default_gateway(), _detect_unix(), _detect_windows(), _kind_from_interface(), _linux_adapters(), list_network_adapters() (+21 more)

### Community 15 - "resolver_ip"
Cohesion: 0.22
Nodes (6): _promover_caminho(), resolver_ip(), _registrar_diag(), _sucesso(), _tratar_falha_step(), _so_path()

### Community 16 - "threading"
Cohesion: 0.07
Nodes (5): CameraCapabilities, carregar_conhecidos(), Geo, geolocalizar(), obter_logger()

### Community 17 - "CamerasMixin"
Cohesion: 0.05
Nodes (13): CamerasMixin, _worker(), monta(), monta(), _prog(), _escolher_arquivo_txt(), _redact(), _worker_cancelled() (+5 more)

### Community 18 - "test_network_diagnostics.py"
Cohesion: 0.09
Nodes (33): NetworkDiagnosticEngine, ProxyConfiguration, SnapshotCollector, _diagnose(), FakeBackend, FakeCommandRunner, _interface(), _snapshot() (+25 more)

### Community 19 - "subprocess"
Cohesion: 0.07
Nodes (27): _load_camera_backend(), _redact_arg(), redact_sensitive(), abrir_stream(), _achar_exe(), capturar_e_abrir_snapshot(), classificar_erro_rtsp(), comando_mpv_terminal() (+19 more)

### Community 20 - "ContinuousSpeedTester"
Cohesion: 0.06
Nodes (13): ContinuousSpeedTester, SpeedTestConfig, SpeedTestResult, test_websocket_client_frame_header_and_worker_registry(), test_bandwidth_worker_cancellation_is_observed_promptly(), test_continuous_loop_uses_the_same_reservation_path(), test_continuous_stop_cleans_active_drivers(), test_prepared_bandwidth_test_honors_cancel_before_worker_starts() (+5 more)

### Community 21 - "test_camera_bridge.py"
Cohesion: 0.21
Nodes (34): command(), make_bridge(), new_id(), put_command(), shutdown_executor(), test_active_session_json_not_overwritten_by_stale_or_conflicting_start(), test_capture_logs_only_sanitized_state_transitions(), test_catalog_is_sanitized_and_atomic() (+26 more)

### Community 24 - "test_network_repairs.py"
Cohesion: 0.18
Nodes (34): NetworkInterface, NetworkState, RepairExecutor, RepairKind, RepairStatus, _action(), _fake_der_certificate(), FakeRunner (+26 more)

### Community 25 - "outage_log.py"
Cohesion: 0.10
Nodes (22): _atomic_write(), get_outage_tracker(), load_outages(), load_quality_samples(), monitored_seconds(), Outage, _outage_from_dict(), _outage_to_dict() (+14 more)

### Community 26 - "time"
Cohesion: 0.20
Nodes (3): test_detector_1to1_greedy_tracking_no_duplicate_track_ids(), ObjectDetector, YOLONanoDetector

### Community 28 - "evaluate_contract"
Cohesion: 0.18
Nodes (20): evaluate_contract(), whatsapp_link(), _speed(), _status(), test_availability_counts_only_isp_outages_over_monitored_time(), test_average_and_instant_limits_per_direction(), test_complaint_text_never_leaks_personal_or_contract_fields(), test_custom_limits_override_the_preset() (+12 more)

### Community 29 - "CommandResult"
Cohesion: 0.10
Nodes (14): CommandResult, RepairAction, RepairResult, SubprocessRepairRunner, run(), run(), run(), run() (+6 more)

### Community 30 - "ci.yml"
Cohesion: 0.22
Nodes (8): concurrency, cancel-in-progress, group, jobs, lint, name, runs-on, name

### Community 31 - ".run_command_async"
Cohesion: 0.08
Nodes (10): _strip_powershell_clixml(), _emit(), _drain_and_wait(), stream_reader(), test_fstrim_wsl_distros_checks_dd_trap_and_returncode(), fake_run(), test_powershell_clixml_progress_is_removed_from_stderr(), test_recreate_vhdx_handles_existing_bak_and_async_never_calls_blocking_sleep() (+2 more)

### Community 32 - "contract_view.py"
Cohesion: 0.17
Nodes (15): ComplianceReport, adapter_rows(), AdapterRow, build_contract_panel(), complaint_text(), ContractPanelState, ContractRow, format_duration() (+7 more)

### Community 33 - "server.py"
Cohesion: 0.07
Nodes (19): run_cmd(), _confirmation_required(), docker_full_cleanup(), docker_quick_cleanup(), docker_status(), _dry_run_preview(), get_logs(), _is_docker_running() (+11 more)

### Community 34 - ".compact_vhdx_files"
Cohesion: 0.09
Nodes (5): _ps_single_quoted(), WSLDockerCleaner, test_compact_vhdx_skips_recreate_unless_opted_in_and_tracks_partial_failure(), test_normalize_cleanup_steps_preserves_explicit_empty_list(), test_parse_wsl_distros_drops_shell_metacharacters()

### Community 35 - "xiongmai.py"
Cohesion: 0.16
Nodes (7): encrypt_xiongmai_digest(), encrypt_xiongmai_password(), NetIPMsgId, PTZCommand, MockNetIPServer, test_netip_ptz_timer_cancelled_on_close_never_reconnects(), test_xiongmai_password_encryption()

### Community 36 - "PingTarget"
Cohesion: 0.15
Nodes (14): mask_ip(), NetworkHistoryRecord, NetworkSessionHistory, summarize_latencies(), PingTarget, TargetCategory, _result(), test_csv_rows_are_contiguous_by_target_generation() (+6 more)

### Community 37 - "FFmpegRunner"
Cohesion: 0.13
Nodes (7): test_capture_snapshot_flags_and_redacted_403_classification(), test_hls_h264_uses_remux_without_audio(), test_snapshot_failure_is_reduced_to_safe_enum(), test_snapshot_is_published_atomically_with_subprocess_mock(), fake_run(), FFmpegRunner, HlsProcess

### Community 40 - "speed_providers.py"
Cohesion: 0.10
Nodes (3): get_multi_provider(), MultiProviderSpeedTester, SpeedTestProvider

### Community 41 - "Event"
Cohesion: 0.05
Nodes (18): _bounded_daemon_call(), _collect_linux_dhcp_configuration(), CommandRunner, _detect_platform_name(), _drain_stream(), HttpObservation, _parse_nm_active_uuid(), _parse_nm_ipv4_method() (+10 more)

### Community 47 - "XiongmaiNetIPClient"
Cohesion: 0.13
Nodes (8): NetIPPacket, XiongmaiNetIPClient, _delayed_stop(), test_netip_client_workflow(), test_netip_multipacket_reassembly_garbage_resync_and_eof_close(), handler(), test_netip_packet_incomplete_buffer(), test_netip_packet_serialization()

### Community 48 - "test_speed_cleanup.py"
Cohesion: 0.12
Nodes (11): BrasilBandaLargaProvider, _chrome_service(), _safe_quit(), _sane_ping(), FakeDriver, test_chrome_service_suppresses_console_window(), test_provider_cleanup_quits_and_clears_driver(), test_safe_quit_calls_quit() (+3 more)

### Community 49 - "ipaddress"
Cohesion: 0.23
Nodes (4): buscar_prefixos_por_asn(), obter_amostra_aleatoria(), obter_blocos_rede(), obter_espaco_amostral_completo()

### Community 50 - "test_port_catalog.py"
Cohesion: 0.15
Nodes (10): classify_exposure(), describe_port(), _load(), test_catalog_keys_translated(), test_classify_exposure(), test_describe_port_ephemeral(), test_describe_port_known(), test_describe_port_unknown_low() (+2 more)

### Community 52 - "PingStatus"
Cohesion: 0.15
Nodes (7): _Flight, SchedulerTargetSnapshot, _failure_status(), HostKind, PingStatus, run_ping(), test_failure_status_flags_incompatible_ping_binary_as_error()

### Community 54 - "contract_compliance.py"
Cohesion: 0.14
Nodes (12): _add_months(), ClauseCheck, evidence_window(), fidelity_status(), FidelityStatus, _in_peak(), _months_elapsed(), _quality_check() (+4 more)

### Community 55 - "install.ps1"
Cohesion: 0.27
Nodes (18): Add-ToUserPath(), Get-CmdVersion(), Ask-Action(), Check-Dependencies(), Confirm-Yes(), Detect-OS(), Do-Check(), Do-Install() (+10 more)

### Community 56 - "install.sh"
Cohesion: 0.28
Nodes (20): cmd_exists(), get_version(), is_installed(), main(), refresh_path(), install.sh script, ask_action(), check_dependencies() (+12 more)

### Community 58 - "camera_engine.py"
Cohesion: 0.10
Nodes (9): _build_stream_url(), CameraProtocol, _format_host(), parse_camera_url(), UnifiedCameraSource, test_camera_engine_snapshot_uses_timeout_and_redacts_logs(), test_camera_engine_url_encoding_empty_username_and_ipv6(), test_parse_camera_url() (+1 more)

### Community 59 - "SimetProvider"
Cohesion: 0.16
Nodes (3): ProgressState, SimetProvider, test_provider_cleanup_without_driver_is_safe()

### Community 60 - "termux_env.py"
Cohesion: 0.12
Nodes (21): test_collect_android_telemetry_battery_api_fallback_and_never_raises(), test_mobile_bytes_zombie_pid_and_wakelock_marker(), test_termux_services_list_and_toggle(), AndroidTelemetry, collect_android_telemetry(), _collect_battery(), _collect_ips(), _collect_memory() (+13 more)

### Community 61 - "camera_bridge.py"
Cohesion: 0.06
Nodes (22): configurar(), RedactingFilter, RedactingFormatter, test_inventory_does_not_create_ghost_camera_for_matched_region(), test_inventory_id_survives_password_change_inside_vendor_path(), test_inventory_ids_are_stable_and_private_state_has_no_endpoint(), test_inventory_never_uses_ip_as_default_name(), test_redacting_formatter_covers_exception_text() (+14 more)

### Community 62 - "regioes.py"
Cohesion: 0.15
Nodes (6): adicionar_regiao(), carregar_regioes(), Regiao, remover_regiao(), _salvar_json(), salvar_regioes()

### Community 63 - "fake_run_command"
Cohesion: 0.10
Nodes (15): CleanupStepResult, test_compact_vhdx_files_requests_elevation_and_falls_back(), test_compact_vhdx_reports_failure_when_diskpart_fails_without_optimize_vhd(), test_configure_wsl_sparse_elevates_manage_commands(), test_configure_wsl_sparse_skips_missing_docker_distros_and_keeps_config(), test_configure_wsl_sparse_warns_but_does_not_fail_when_manage_fails(), test_container_step_only_prunes_stopped_containers(), test_docker_cleanup_preserves_running_containers() (+7 more)

### Community 64 - "time"
Cohesion: 0.15
Nodes (8): _basename_cf(), _default_process_iter(), fetch_live_client_data(), _is_game_port(), _is_game_process(), LeagueCandidate, _remote_address(), _validate_live_client_url()

### Community 66 - "port_scanner.py"
Cohesion: 0.17
Nodes (16): get_listening_ports(), get_process_connections_count(), _safe_net_connections(), search_port(), _conn(), _patch_processes(), test_get_listening_ports_access_denied_label(), test_get_listening_ports_filters_dedups_and_sorts() (+8 more)

### Community 67 - "test_android_adaptations.py"
Cohesion: 0.24
Nodes (4): _render(), test_dashboard_hides_docker_and_mcp_rows_without_docker_tab(), test_dashboard_traffic_uses_android_wifi_counters(), test_interfaces_fall_back_to_sysfs_when_stats_are_denied()

### Community 68 - "handle_key"
Cohesion: 0.14
Nodes (11): handle_key(), load_prefs(), prompt_change_contracted_speed(), prompt_change_gateway(), prompt_change_interval(), prompt_change_threshold(), save_prefs(), set_allow_full_history_export() (+3 more)

### Community 69 - "mapa.py"
Cohesion: 0.16
Nodes (9): _widget(), cor_para(), _eh_terra(), _gerar_bitmap(), _interp(), Pino, projetar_celula(), _px_para_latlon() (+1 more)

### Community 71 - "TermuxMixin"
Cohesion: 0.11
Nodes (3): _format_bytes(), TermuxMixin, is_cron_update_enabled()

### Community 75 - "tickets.py"
Cohesion: 0.24
Nodes (10): add_ticket(), _clean(), delete_ticket(), load_tickets(), _new_id(), _read(), resolve_ticket(), Ticket (+2 more)

### Community 76 - "test_textual_cameras.py"
Cohesion: 0.12
Nodes (26): number(), text(), CredencialIP, esquecer_ip(), lembrar_ip(), salvar_conhecidos(), _salvar_json(), isolated_state() (+18 more)

### Community 77 - "CameraFleetManager"
Cohesion: 0.15
Nodes (6): CameraFleetManager, CameraMetadata, DiscoveredCamera, XiongmaiDiscovery, test_camera_fleet_manager(), test_register_camera_closes_replaced_camera()

### Community 78 - "MLabNdt7Provider"
Cohesion: 0.14
Nodes (3): MLabNdt7Provider, _WebSocket, SpeedTestResult

### Community 80 - "DailyLogWriter"
Cohesion: 0.12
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
Cohesion: 0.10
Nodes (8): escanear_portas_camera(), escanear_rede(), _probe(), ResultadoRTSP, _strip_userinfo(), testar_porta(), testar_rtsp(), test_scanner_stop_event_and_testar_rtsp_hardening()

### Community 87 - "Detection"
Cohesion: 0.17
Nodes (3): test_line_crossing_rule(), Detection, LineCrossingRule

### Community 88 - "set_keyboard_key"
Cohesion: 0.17
Nodes (10): test_extra_keys_macros_and_temporary_keyboard_key(), test_publish_export_copies_to_shared_documents(), extra_key_macros(), visit(), _is_redundant_shortcut(), publish_export(), _read_extra_keys(), set_keyboard_key() (+2 more)

### Community 89 - "t"
Cohesion: 0.04
Nodes (10): VareduraTextualApp, t(), PingStats, test_additional_targets_do_not_update_primary_health_sparkline(), test_callback_from_previous_network_run_is_discarded(), test_late_league_callback_cannot_reenable_disabled_detector(), test_shutdown_close_resources_terminates_players(), test_shutdown_stop_monitors_sets_events() (+2 more)

### Community 90 - "quick_cleanup"
Cohesion: 0.08
Nodes (11): main(), quick_cleanup(), _wait_enter_if_tty(), test_cleaner_lazy_daily_log_writer_and_context_manager(), close(), test_mcp_server_uses_stderr_console_and_shell_false_commands(), close(), __init__() (+3 more)

### Community 91 - "test_layout.py"
Cohesion: 0.14
Nodes (5): columns_for(), layout_tier(), test_compact_mode_only_on_narrow_screens(), test_layout_tiers_and_columns(), test_theme_toggle_persists_and_narrow_header_has_no_subtitle()

### Community 93 - "is_android"
Cohesion: 0.10
Nodes (9): get_language(), get_system_network_stats(), _read_proc_meminfo(), _read_proc_net_totals(), test_env_detection_flags(), has_docker(), is_android(), is_termux() (+1 more)

### Community 94 - ".run_elevated_command"
Cohesion: 0.21
Nodes (4): _powershell_encoded_command(), _build_rtsp_request(), test_elevated_command_skips_uac_when_already_admin_and_uses_exec_on_unix(), test_windows_elevated_command_encodes_child_and_cleans_temp_files()

### Community 95 - "subprocess"
Cohesion: 0.08
Nodes (21): descobrir_stream(), _drain_stderr(), _eh_erro_rede_fatal(), _only_ffmpeg(), fake_run(), test_abrir_stream_ffplay_flags_drains_stderr_and_redacts_errors(), test_android_player_skips_uninstalled_vlc_and_falls_back_from_am_error(), test_classificar_erro_rtsp_cobre_tipos_principais() (+13 more)

### Community 97 - "typing"
Cohesion: 0.28
Nodes (4): __getattr__(), StalkerConfig, test_legacy_defaults_never_restore_speculative_external_target(), test_legacy_monitor_returns_without_ping_when_onboarding_is_incomplete()

### Community 98 - "TargetSelection"
Cohesion: 0.25
Nodes (4): _drain_pipe_text(), TargetSelection, test_selection_enforces_five_persistent_and_primary(), test_selection_round_trip_and_legacy_migration()

### Community 100 - "pytest"
Cohesion: 0.29
Nodes (3): _RejectLiveClientRedirects, test_self_signed_tls_exception_cannot_escape_exact_loopback_url(), test_self_signed_tls_exception_rejects_redirects()

### Community 101 - "test_ai_vision.py"
Cohesion: 0.17
Nodes (9): test_geometric_line_intersection(), test_iou_calculation(), test_nms_suppression(), test_point_in_polygon(), compute_iou(), nms(), ccw(), point_in_polygon() (+1 more)

### Community 103 - "test_textual_termux.py"
Cohesion: 0.20
Nodes (12): isolated_termux_env(), test_docker_tab_visibility_in_termux_mode(), test_narrow_mobile_dashboard_layout_and_quick_actions(), test_termux_hub_claro_and_services_subtabs(), test_termux_lol_disabled_and_outage_notifications(), test_termux_onboarding_non_blocking_f12_and_screenshot(), test_termux_password_dialog_hides_value_width_resets_rows_and_tools_no_dup(), test_termux_tool_launcher_modes_and_arg_guard() (+4 more)

### Community 104 - "admin_tasks.py"
Cohesion: 0.12
Nodes (5): main(), parse_args(), main(), test_admin_tasks_closes_cleaner_in_finally(), test_run_as_admin_checks_shellexecute_rc_cwd_argv_and_modes()

### Community 105 - "auto_speed.py"
Cohesion: 0.09
Nodes (23): _command(), describe_status(), _in_peak_window(), is_background_enabled(), is_cron_enabled(), is_due(), last_run(), _load_state() (+15 more)

### Community 108 - "GeometricRule"
Cohesion: 0.18
Nodes (6): test_rules_handle_track_id_zero_explicitly(), test_zone_intrusion_rule(), EventSeverity, GeometricRule, LoiteringRule, ZoneIntrusionRule

### Community 110 - "detect_active_network"
Cohesion: 0.15
Nodes (10): detect_active_network(), ActiveNetwork, NetworkKind, select_profile(), _isolated_plan_storage(), test_peak_only_skips_tests_outside_the_reference_window(), test_scheduled_quality_burst_records_sample_and_outage(), test_detect_active_network_on_android_mobile_and_hidden_ssid() (+2 more)

### Community 111 - "textual_app.py"
Cohesion: 0.04
Nodes (42): _cleanup_checkbox_id(), RichRenderable, _add_common_status_rows(), anatel_minimums(), build_cleanup_status_panel(), build_cleanup_steps_table(), build_dashboard_status(), build_ports_summary() (+34 more)

### Community 112 - "socket"
Cohesion: 0.14
Nodes (8): _base24(), detectar_redes(), _eh_privado_utilizavel(), _ip_primario(), _ips_hostname(), RedeLocal, test_rede_colliding_24_keeps_primario_and_geo_no_permanent_error_cache(), fake_urlopen()

### Community 116 - "os"
Cohesion: 0.08
Nodes (26): _write_prefs_atomic(), _temp_file_path(), test_cli_status_and_check_json(), test_cron_toggle_preserves_other_entries(), test_resolve_github_token_precedence_and_no_secret_in_label(), test_run_git_authenticated_uses_ephemeral_askpass_and_redacts(), fake_run(), test_save_token_file_rejects_empty_or_multiline() (+18 more)

### Community 121 - "LeagueMatchDetector"
Cohesion: 0.21
Nodes (7): LeagueDetectionResult, LeagueMatchDetector, loop(), test_absolute_poll_cadence_ends_session_promptly_after_three_failures(), test_live_api_mapping_must_contain_numeric_game_time(), test_three_live_api_failures_end_and_remove_session(), live_probe()

### Community 145 - "network_diagnostics.py"
Cohesion: 0.08
Nodes (32): _collect_proxy_configuration(), _default_route_command(), DiagnosticCancelled, _interface_addresses(), _is_vpn_interface(), _parse_macos_dhcp_configuration(), _parse_macos_network_services(), _parse_resolv_lines() (+24 more)

### Community 147 - "test_auto_speed.py"
Cohesion: 0.22
Nodes (9): _FakeTester, _result(), test_concurrent_run_is_reported_busy(), test_failed_run_retries_in_fifteen_minutes(), test_never_runs_on_mobile_data_even_when_forced(), test_normalize_minutes_bounds(), test_runs_when_due_records_sample_and_respects_interval(), test_windows_background_uses_scheduled_task_without_console() (+1 more)

### Community 148 - "stalker.py"
Cohesion: 0.05
Nodes (22): run_full_scan(), stop_continuous_testing(), analyze_lag_source(), check_keyboard(), _flush_stdin(), get_ping_command(), is_android(), main() (+14 more)

### Community 175 - "PlansMixin"
Cohesion: 0.09
Nodes (6): _fmt_number(), _fmt_optional(), PlansMixin, get_usage_tracker(), find_profile(), profiles_to_prefs()

### Community 184 - "speed_worker.py"
Cohesion: 0.23
Nodes (3): FastComProvider, main(), run_provider()

### Community 185 - "i18n/__init__.py"
Cohesion: 0.17
Nodes (6): _detect_system_language(), init(), _load_preference(), _load_translations(), _normalize_locale(), save_preference()

### Community 186 - "on"
Cohesion: 0.20
Nodes (4): on, pull_request, push, branches

### Community 188 - "speed_providers_http.py"
Cohesion: 0.10
Nodes (9): _ChunkStream, CloudflareProvider, http_download_worker(), worker(), http_upload_worker(), worker(), measure_parallel(), add() (+1 more)

### Community 193 - "PlanProfile"
Cohesion: 0.09
Nodes (28): _fmt_speed(), reference_for(), apply_profile(), bind_to_network(), current_cycle(), CycleWindow, describe_binding(), evaluate_speed() (+20 more)

### Community 196 - "ping_targets.py"
Cohesion: 0.07
Nodes (25): ping(), build_ping_command(), create_custom_target(), _is_android_env(), parse_ping_latency(), probe_ping(), target_catalog(), _terminate_process() (+17 more)

### Community 198 - "test_league_detector.py"
Cohesion: 0.22
Nodes (21): LeagueDetectorState, _detector(), _Process, _tcp(), test_active_endpoint_is_removed_when_socket_disappears_or_is_ambiguous(), test_ambiguous_public_endpoints_are_never_guessed(), test_direct_poll_still_works_after_start_and_stop(), test_endpoint_requires_two_stable_readings_and_becomes_ephemeral_target() (+13 more)

### Community 202 - "PingProbeResult"
Cohesion: 0.22
Nodes (3): PingProbeResult, PingSample, fake_probe()

### Community 203 - "test_network_ui.py"
Cohesion: 0.29
Nodes (4): merge_visible_selection(), test_export_destination_screen_validates_and_handles_browse_fallback(), on_mount(), test_filtered_target_changes_preserve_hidden_selections()

### Community 204 - "steps"
Cohesion: 0.36
Nodes (8): steps, continue-on-error, name, run, uses, with, steps, enable-cache

### Community 205 - "LeagueEndpoint"
Cohesion: 0.32
Nodes (3): LeagueEndpoint, mask_endpoint_ip(), test_privacy_mask_defaults_to_network_prefixes()

### Community 209 - "test"
Cohesion: 0.29
Nodes (7): test, os, fail-fast, matrix, name, runs-on, strategy

## Knowledge Gaps
- **1 isolated node(s):** `varedura`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 1203 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **125 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `t()` connect `t` to `get_speed_tester`, `test_textual_app.py`, `test_termux_env.py`, `load_network_config`, `report_pdf.py`, `threading`, `CamerasMixin`, `ShutdownScreen`, `subprocess`, `stalker.py`, `outage_log.py`, `.run_command_async`, `contract_view.py`, `server.py`, `.compact_vhdx_files`, `PingTarget`, `PlansMixin`, `ExportDestinationScreen`, `ContractMixin`, `i18n/__init__.py`, `RepairConfirmationScreen`, `regioes.py`, `PlanProfile`, `test_android_adaptations.py`, `ping_targets.py`, `handle_key`, `TermuxMixin`, `._render_ports_table`, `TargetPickerScreen`, `tickets.py`, `TicketScreen`, `run_cleanup_steps`, `.configure_wsl_sparse_async`, `._speed_summary_text`, `TermuxKeysMixin`, `quick_cleanup`, `test_layout.py`, `is_android`, `.run_elevated_command`, `._compose_cameras`, `.cleanup_temp_files`, `admin_tasks.py`, `textual_app.py`?**
  _High betweenness centrality (0.143) - this node is a cross-community bridge._
- **Are the 42 inferred relationships involving `VareduraTextualApp` (e.g. with `ExportDestinationScreen` and `RepairConfirmationScreen`) actually correct?**
  _`VareduraTextualApp` has 42 INFERRED edges - model-reasoned connections that need verification._
- **What connects `varedura` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `NetworkSnapshot` be split into smaller, more focused modules?**
  _Cohesion score 0.10317460317460317 - nodes in this community are weakly interconnected._
- **Why does `VareduraTextualApp` connect `t` to `NetworkSnapshot`, `test_textual_app.py`, `load_network_config`, `PingScheduler`, `network_repairs.py`, `CamerasMixin`, `ShutdownScreen`, `test_auto_speed.py`, `stalker.py`, `test_network_repairs.py`, `PingTarget`, `PlansMixin`, `ExportDestinationScreen`, `run_textual_app`, `ContractMixin`, `PingStatus`, `on`, `RepairConfirmationScreen`, `test_league_detector.py`, `TermuxMixin`, `._render_ports_table`, `TargetPickerScreen`, `test_textual_cameras.py`, `.__init__`, `DailyLogWriter`, `run_cleanup_steps`, `TermuxKeysMixin`, `test_layout.py`, `is_android`, `TargetSelection`, `test_textual_termux.py`, `textual_app.py`, `LeagueMatchDetector`?**
  _High betweenness centrality (0.086) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `WSLDockerCleaner` (e.g. with `DailyLogWriter` and `docker_full_cleanup()`) actually correct?**
  _`WSLDockerCleaner` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `get_speed_tester` be split into smaller, more focused modules?**
  _Cohesion score 0.12413793103448276 - nodes in this community are weakly interconnected._