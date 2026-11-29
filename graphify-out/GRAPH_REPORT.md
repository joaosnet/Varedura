# Graph Report - Varedura  (2026-11-29)

## Corpus Check
- 117 files · ~177,959 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 6)

## Summary
- 3432 nodes · 9238 edges · 227 communities (100 shown, 127 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 727 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b1a31df8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- speed_worker.py
- get_speed_tester
- SpeedSample
- test_textual_app.py
- WSLDockerCleaner
- CameraBridge
- stream_processor.py
- load_network_config
- PingScheduler
- compute_health_score
- report_pdf.py
- network_repairs.py
- test_rtsp_modules.py
- re
- test_netinfo.py
- camera_bridge.py
- CamerasMixin
- test_network_diagnostics.py
- auto_speed.py
- ContinuousSpeedTester
- test_camera_bridge.py
- test_network_repairs.py
- outage_log.py
- stalker.py
- PlanProfile
- SubprocessRepairRunner
- ci.yml
- .compact_vhdx_files_async
- validar_stream
- server.py
- .compact_vhdx_files
- xiongmai.py
- PingTarget
- FFmpegRunner
- MultiProviderSpeedTester
- Event
- XiongmaiNetIPClient
- test_speed_cleanup.py
- amostra_ips_belem.py
- test_port_catalog.py
- ExportDestinationScreen
- test_layout.py
- contract_view.py
- .run_command_async
- install.ps1
- install.sh
- camera_engine.py
- SimetProvider
- termux_env.py
- load_private_inventory
- NetworkSnapshot
- fake_run_command
- port_scanner.py
- CommandResult
- test_mcp_server_uses_stderr_console_and_shell_false_commands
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
- CaptureResult
- SpeedtestNetProvider
- _validate_app_ca
- TermuxKeysMixin
- FakeProcess
- .on_button_pressed
- is_android
- run_textual_app
- test_bridge_restart_terminates_only_matching_orphan_ffmpeg
- VareduraTextualApp
- ._fstrim_wsl_distros_async
- video.py
- i18n/__init__.py
- typing
- test_port_scanner.py
- handle_key
- quick_cleanup.py
- on
- test_textual_termux.py
- .run_as_admin
- test_auto_speed.py
- descobrir_stream
- test_compact_vhdx_async_skips_recreate_by_default_and_nonblocking
- GeometricRule
- textual_app.py
- ._compose_cameras
- os
- varedura
- termux_install.sh
- save_network_config
- network_diagnostics.py
- ShutdownScreen
- PingStats
- PlansMixin
- ._accept_ping_result
- ._render_target_cards
- test_textual_cleanup_worker_uses_fake_cleaner
- MotionHeatmap
- test_ai_vision.py
- test_textual_docker_reward_and_achievement
- _ChunkStream
- test_stream_processor_monotonic_low_fps_and_listener_outside_lock
- _load_camera_backend
- _ManualFuture
- PlanProfile
- admin_tasks.py
- ping_targets.py
- RepairConfirmationScreen
- SofiaP2PClient
- t
- PingProbeResult
- test_shutdown_close_resources_terminates_players
- steps
- ContractInfo
- rules.py
- BridgeAlreadyRunning
- test
- paths.py
- ._get_all_vhdx_paths
- test_export_destination_screen_validates_and_handles_browse_fallback
- NetIPPacket

## God Nodes (most connected - your core abstractions)
1. `t()` - 267 edges
2. `VareduraTextualApp` - 209 edges
3. `WSLDockerCleaner` - 95 edges
4. `CamerasMixin` - 75 edges
5. `PlanProfile` - 58 edges
6. `CameraBridge` - 53 edges
7. `evaluate_contract()` - 45 edges
8. `PlansMixin` - 43 edges
9. `PingTarget` - 41 edges
10. `SpeedSample` - 40 edges

## Surprising Connections (you probably didn't know these)
- `test_first_run_requires_selection_before_external_monitoring()` --uses--> `TargetPickerScreen`  [INFERRED]
  tests/test_textual_app.py → cli/network_ui.py
- `on_mount()` --calls--> `ExportDestinationScreen`  [EXTRACTED]
  tests/test_network_ui.py → cli/network_ui.py
- `test_network_cards_reflow_for_any_terminal_size()` --uses--> `TargetPingCard`  [INFERRED]
  tests/test_textual_app.py → cli/textual_app.py
- `test_quit_exits_immediately_when_idle()` --uses--> `ShutdownScreen`  [INFERRED]
  tests/test_textual_app.py → cli/textual_app.py
- `test_quit_shows_shutdown_screen_when_busy()` --uses--> `ShutdownScreen`  [INFERRED]
  tests/test_textual_app.py → cli/textual_app.py

## Import Cycles
- 2-file cycle: `cli/textual_app.py -> cli/textual_cameras.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_contract.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_plans.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_termux.py -> cli/textual_app.py`

## Communities (227 total, 127 thin omitted)

### Community 0 - "speed_worker.py"
Cohesion: 0.17
Nodes (4): FastComProvider, CloudflareProvider, main(), run_provider()

### Community 1 - "get_speed_tester"
Cohesion: 0.13
Nodes (14): export_combined_report(), _generate_combined_pdf_worker(), get_export_status(), get_last_export_path(), prompt_export_report(), snapshot_ping_history(), wait_for_export(), _pdf_reader() (+6 more)

### Community 2 - "SpeedSample"
Cohesion: 0.09
Nodes (17): _atomic_write(), DataUsageTracker, get_usage_tracker(), load_speed_samples(), record_speed_sample(), samples_for_report(), _stored_medium(), SpeedSample (+9 more)

### Community 3 - "test_textual_app.py"
Cohesion: 0.11
Nodes (32): profiles_from_prefs(), PortScannerState, _patch_network(), test_capture_screenshot_saves_svg_and_txt(), test_contract_form_and_panel_follow_the_active_plan(), test_desktop_export_dialog_persisted_evidence_and_auto_open(), test_diagnosis_renders_repair_actions_inside_responsive_grid(), test_first_run_requires_selection_before_external_monitoring() (+24 more)

### Community 4 - "WSLDockerCleaner"
Cohesion: 0.12
Nodes (5): WSLDockerCleaner, test_cleanup_temp_files_async_uses_to_thread_and_returns_true_when_clean(), test_cleanup_temp_files_never_touches_docker_config_or_containers(), test_compact_vhdx_skips_recreate_unless_opted_in_and_tracks_partial_failure(), test_parse_wsl_distros_drops_shell_metacharacters()

### Community 5 - "CameraBridge"
Cohesion: 0.12
Nodes (9): test_shutdown_oserror_still_terminates_process_shuts_executor_and_releases_lock(), ActiveSession, _atomic_write_json(), CameraBridge, order(), _is_link_like(), _iso_now(), _read_json() (+1 more)

### Community 6 - "stream_processor.py"
Cohesion: 0.18
Nodes (4): test_detector_1to1_greedy_tracking_no_duplicate_track_ids(), ObjectDetector, YOLONanoDetector, VideoFrame

### Community 7 - "load_network_config"
Cohesion: 0.14
Nodes (20): load_network_config(), _verified_stored_app_ca(), _drain_pipe_text(), target_by_id(), TargetSelection, prompt_change_external(), _set_prefs(), test_clean_install_requires_target_onboarding() (+12 more)

### Community 8 - "PingScheduler"
Cohesion: 0.12
Nodes (24): PingScheduler, loop(), TargetRole, PingStatus, _Clock, _gateway(), _ManualExecutor, _result() (+16 more)

### Community 9 - "compute_health_score"
Cohesion: 0.26
Nodes (8): _clamp(), compute_health_score(), test_health_score_all_timeouts_is_critical(), test_health_score_falls_back_to_local_history_and_respects_window(), test_health_score_great_connection_is_top_tier(), test_health_score_laggy_is_lower_than_clean(), test_health_score_no_data_is_neutral(), test_health_score_speed_compliance_weights_10_percent()

### Community 11 - "report_pdf.py"
Cohesion: 0.08
Nodes (38): date_format(), counts_for_verdict(), Evidence, _analysis_period(), build_consumer_report_pdf(), _add_id_row(), draw(), _field() (+30 more)

### Community 12 - "network_repairs.py"
Cohesion: 0.11
Nodes (20): DiagnosisReport, ProbeKind, _action_id(), _disruptive_block_reason(), _flush_preview(), _is_linux_networkd_managed(), list_repair_actions(), list_repair_guidance() (+12 more)

### Community 13 - "test_rtsp_modules.py"
Cohesion: 0.08
Nodes (31): carregar_lista(), combinar_credenciais(), hosts_da_faixa(), normalizar_faixa(), _monta_url_teste(), _setup_resolver(), test_carregar_lista_arquivo_ausente(), test_carregar_lista_ignora_branco_e_comentarios() (+23 more)

### Community 14 - "re"
Cohesion: 0.11
Nodes (20): _valid_legacy_host(), AdapterInfo, _clean_ssid(), detect_active_network(), _kind_from_interface(), _linux_adapters(), list_network_adapters(), _max_listed_speed() (+12 more)

### Community 15 - "test_netinfo.py"
Cohesion: 0.16
Nodes (12): detect_default_gateway(), _detect_unix(), _detect_windows(), _patch_run(), test_detect_default_gateway_dispatches_by_platform(), test_detect_default_gateway_returns_none_on_total_failure(), test_detect_unix_falls_back_through_android_strategies(), test_detect_unix_falls_back_to_netstat() (+4 more)

### Community 16 - "camera_bridge.py"
Cohesion: 0.04
Nodes (29): _write_prefs_atomic(), _store_app_ca(), measure_parallel(), CameraCapabilities, carregar_conhecidos(), configurar(), obter_logger(), _redact_arg() (+21 more)

### Community 17 - "CamerasMixin"
Cohesion: 0.07
Nodes (8): CamerasMixin, _worker(), _widget(), _escolher_arquivo_txt(), _redact(), cor_para(), remover_regiao(), comando_mpv_terminal()

### Community 18 - "test_network_diagnostics.py"
Cohesion: 0.09
Nodes (33): DiagnosticOptions, NetworkDiagnosticEngine, ProxyConfiguration, run_network_diagnosis(), SnapshotCollector, _diagnose(), FakeBackend, FakeCommandRunner (+25 more)

### Community 19 - "auto_speed.py"
Cohesion: 0.12
Nodes (14): _command(), describe_status(), is_background_enabled(), is_cron_enabled(), last_run(), main(), _read_crontab(), resolve_context() (+6 more)

### Community 20 - "ContinuousSpeedTester"
Cohesion: 0.06
Nodes (13): ContinuousSpeedTester, SpeedStats, SpeedTestConfig, SpeedTestResult, test_bandwidth_worker_cancellation_is_observed_promptly(), test_continuous_loop_uses_the_same_reservation_path(), test_continuous_stop_cleans_active_drivers(), test_prepared_bandwidth_test_honors_cancel_before_worker_starts() (+5 more)

### Community 21 - "test_camera_bridge.py"
Cohesion: 0.21
Nodes (33): command(), make_bridge(), new_id(), put_command(), shutdown_executor(), test_active_session_json_not_overwritten_by_stale_or_conflicting_start(), test_capture_logs_only_sanitized_state_transitions(), test_catalog_is_sanitized_and_atomic() (+25 more)

### Community 24 - "test_network_repairs.py"
Cohesion: 0.18
Nodes (34): NetworkInterface, NetworkState, RepairExecutor, RepairKind, RepairStatus, _action(), _fake_der_certificate(), FakeRunner (+26 more)

### Community 25 - "outage_log.py"
Cohesion: 0.06
Nodes (24): ContractMixin, sample_quality(), _atomic_write(), get_outage_tracker(), load_outages(), load_quality_samples(), monitored_seconds(), Outage (+16 more)

### Community 26 - "stalker.py"
Cohesion: 0.05
Nodes (21): collect_network_snapshot(), stop_continuous_testing(), analyze_lag_source(), check_keyboard(), _flush_stdin(), get_ping_command(), get_top_network_hogs(), _get_top_network_hogs_fallback() (+13 more)

### Community 28 - "PlanProfile"
Cohesion: 0.10
Nodes (32): _in_peak_window(), _add_months(), evaluate_contract(), evidence_window(), fidelity_status(), FidelityStatus, _in_peak(), _months_elapsed() (+24 more)

### Community 29 - "SubprocessRepairRunner"
Cohesion: 0.11
Nodes (10): _drain_repair_stream(), _kill_process(), _powershell_single_quote(), SubprocessRepairRunner, _windows_elevated_script(), test_networkmanager_checkpoint_receives_explicit_restore_answer(), test_subprocess_repair_runner_drains_large_pipes_and_handles_wait_failed(), test_windows_helper_script_accepts_only_enumerated_operations() (+2 more)

### Community 30 - "ci.yml"
Cohesion: 0.22
Nodes (8): concurrency, cancel-in-progress, group, jobs, lint, name, runs-on, name

### Community 31 - ".compact_vhdx_files_async"
Cohesion: 0.15
Nodes (5): _powershell_encoded_command(), _ps_single_quoted(), _temp_file_path(), test_elevated_command_skips_uac_when_already_admin_and_uses_exec_on_unix(), test_windows_elevated_command_encodes_child_and_cleans_temp_files()

### Community 32 - "validar_stream"
Cohesion: 0.10
Nodes (19): classificar_erro_rtsp(), _ffprobe_disponivel(), validar_stream(), _only_ffmpeg(), fake_run(), test_classificar_erro_rtsp_cobre_tipos_principais(), test_descobrir_stream_continua_apos_404_e_para_no_401_anotando_caminho(), fake_validar() (+11 more)

### Community 33 - "server.py"
Cohesion: 0.08
Nodes (19): _confirmation_required(), docker_full_cleanup(), docker_quick_cleanup(), docker_status(), _dry_run_preview(), get_logs(), _is_docker_running(), port_scan() (+11 more)

### Community 35 - "xiongmai.py"
Cohesion: 0.15
Nodes (7): encrypt_xiongmai_digest(), encrypt_xiongmai_password(), NetIPMsgId, PTZCommand, MockNetIPServer, test_netip_ptz_timer_cancelled_on_close_never_reconnects(), test_xiongmai_password_encryption()

### Community 36 - "PingTarget"
Cohesion: 0.14
Nodes (13): mask_ip(), NetworkHistoryRecord, NetworkSessionHistory, summarize_latencies(), PingTarget, TargetCategory, _result(), test_csv_rows_are_contiguous_by_target_generation() (+5 more)

### Community 37 - "FFmpegRunner"
Cohesion: 0.23
Nodes (6): test_capture_snapshot_flags_and_redacted_403_classification(), test_set_location_rejects_invalid_or_free_text_payload(), test_snapshot_failure_is_reduced_to_safe_enum(), test_snapshot_is_published_atomically_with_subprocess_mock(), fake_run(), FFmpegRunner

### Community 40 - "MultiProviderSpeedTester"
Cohesion: 0.10
Nodes (3): get_multi_provider(), MultiProviderSpeedTester, SpeedTestProvider

### Community 41 - "Event"
Cohesion: 0.06
Nodes (17): _bounded_daemon_call(), _collect_linux_dhcp_configuration(), CommandRunner, _detect_platform_name(), HttpObservation, _parse_nm_active_uuid(), _parse_nm_ipv4_method(), ProbeBackend (+9 more)

### Community 47 - "XiongmaiNetIPClient"
Cohesion: 0.17
Nodes (4): XiongmaiNetIPClient, _delayed_stop(), test_netip_client_workflow(), test_netip_multipacket_reassembly_garbage_resync_and_eof_close()

### Community 48 - "test_speed_cleanup.py"
Cohesion: 0.12
Nodes (11): BrasilBandaLargaProvider, _chrome_service(), _safe_quit(), _sane_ping(), FakeDriver, test_chrome_service_suppresses_console_window(), test_provider_cleanup_quits_and_clears_driver(), test_safe_quit_calls_quit() (+3 more)

### Community 49 - "amostra_ips_belem.py"
Cohesion: 0.24
Nodes (4): buscar_prefixos_por_asn(), obter_amostra_aleatoria(), obter_blocos_rede(), obter_espaco_amostral_completo()

### Community 50 - "test_port_catalog.py"
Cohesion: 0.12
Nodes (13): sort_key(), build_ports_summary(), classify_exposure(), describe_port(), is_exposed(), _load(), test_catalog_keys_translated(), test_classify_exposure() (+5 more)

### Community 52 - "test_layout.py"
Cohesion: 0.14
Nodes (5): columns_for(), layout_tier(), test_compact_mode_only_on_narrow_screens(), test_layout_tiers_and_columns(), test_theme_toggle_persists_and_narrow_header_has_no_subtitle()

### Community 53 - "contract_view.py"
Cohesion: 0.13
Nodes (18): format_datetime(), ClauseCheck, ComplianceReport, adapter_rows(), AdapterRow, build_contract_panel(), build_report(), complaint_text() (+10 more)

### Community 54 - ".run_command_async"
Cohesion: 0.13
Nodes (5): _strip_powershell_clixml(), _drain_and_wait(), stream_reader(), test_powershell_clixml_progress_is_removed_from_stderr(), test_run_command_async_handles_long_lines_tuples_and_cancellation()

### Community 55 - "install.ps1"
Cohesion: 0.27
Nodes (18): Add-ToUserPath(), Get-CmdVersion(), Ask-Action(), Check-Dependencies(), Confirm-Yes(), Detect-OS(), Do-Check(), Do-Install() (+10 more)

### Community 56 - "install.sh"
Cohesion: 0.28
Nodes (20): cmd_exists(), get_version(), is_installed(), main(), refresh_path(), install.sh script, ask_action(), check_dependencies() (+12 more)

### Community 58 - "camera_engine.py"
Cohesion: 0.13
Nodes (7): _build_stream_url(), CameraMetadata, _format_host(), UnifiedCameraSource, test_camera_engine_snapshot_uses_timeout_and_redacts_logs(), test_camera_engine_url_encoding_empty_username_and_ipv6(), test_unified_camera_source_netip()

### Community 59 - "SimetProvider"
Cohesion: 0.16
Nodes (3): ProgressState, SimetProvider, test_provider_cleanup_without_driver_is_safe()

### Community 60 - "termux_env.py"
Cohesion: 0.04
Nodes (53): _ffplay_disponivel(), salvar_snapshot(), _vlc_android_instalado(), test_collect_android_telemetry_battery_api_fallback_and_never_raises(), test_collect_android_telemetry_parses_sysfs_proc_and_ip(), fake_run(), test_discover_termux_tools_builtins_claro_shortcuts_and_custom(), test_discover_termux_tools_ignores_invalid_custom_json() (+45 more)

### Community 61 - "load_private_inventory"
Cohesion: 0.13
Nodes (10): test_inventory_does_not_create_ghost_camera_for_matched_region(), test_inventory_id_survives_password_change_inside_vendor_path(), test_inventory_ids_are_stable_and_private_state_has_no_endpoint(), test_inventory_never_uses_ip_as_default_name(), _canonical_rtsp_identity(), IdentityStore, load_private_inventory(), _resolution_parts() (+2 more)

### Community 62 - "NetworkSnapshot"
Cohesion: 0.13
Nodes (12): classify_diagnosis(), Confidence, _drain_stream(), Evidence, _evidence_for_snapshot(), _failure_probe(), FailureCause, _http_failure_cause() (+4 more)

### Community 63 - "fake_run_command"
Cohesion: 0.07
Nodes (18): CleanupStepResult, test_compact_vhdx_files_requests_elevation_and_falls_back(), test_compact_vhdx_reports_failure_when_diskpart_fails_without_optimize_vhd(), test_configure_wsl_sparse_elevates_manage_commands(), test_configure_wsl_sparse_skips_missing_docker_distros_and_keeps_config(), test_configure_wsl_sparse_warns_but_does_not_fail_when_manage_fails(), test_container_step_only_prunes_stopped_containers(), test_docker_cleanup_preserves_running_containers() (+10 more)

### Community 66 - "port_scanner.py"
Cohesion: 0.12
Nodes (14): get_listening_ports(), get_process_connections_count(), get_system_network_stats(), PortInfo, ProcessConnections, _read_proc_meminfo(), _read_proc_net_totals(), run_full_scan() (+6 more)

### Community 67 - "CommandResult"
Cohesion: 0.12
Nodes (11): CommandResult, RepairRunner, run(), run(), run(), run(), run(), run() (+3 more)

### Community 68 - "test_mcp_server_uses_stderr_console_and_shell_false_commands"
Cohesion: 0.12
Nodes (7): test_cleaner_lazy_daily_log_writer_and_context_manager(), close(), test_mcp_server_uses_stderr_console_and_shell_false_commands(), close(), __init__(), test_quick_cleanup_reuses_central_cleaner(), __init__()

### Community 69 - "mapa.py"
Cohesion: 0.20
Nodes (7): _eh_terra(), _gerar_bitmap(), _interp(), Pino, projetar_celula(), _px_para_latlon(), render()

### Community 71 - "TermuxMixin"
Cohesion: 0.11
Nodes (3): _format_bytes(), TermuxMixin, is_cron_update_enabled()

### Community 72 - "LocationStore"
Cohesion: 0.20
Nodes (5): CameraLocation, LocationStore, _parse_iso(), _utc_now(), _valid_uuid()

### Community 75 - "tickets.py"
Cohesion: 0.23
Nodes (11): _has_persisted_evidence(), add_ticket(), _clean(), delete_ticket(), load_tickets(), _new_id(), _read(), resolve_ticket() (+3 more)

### Community 76 - "test_textual_cameras.py"
Cohesion: 0.06
Nodes (38): CredencialIP, esquecer_ip(), lembrar_ip(), _registrar_diag(), _sucesso(), salvar_conhecidos(), _salvar_json(), _so_path() (+30 more)

### Community 77 - "CameraFleetManager"
Cohesion: 0.14
Nodes (6): CameraFleetManager, CameraProtocol, parse_camera_url(), test_camera_fleet_manager(), test_parse_camera_url(), test_register_camera_closes_replaced_camera()

### Community 78 - "MLabNdt7Provider"
Cohesion: 0.14
Nodes (3): MLabNdt7Provider, _WebSocket, SpeedTestResult

### Community 79 - ".docker_cleanup"
Cohesion: 0.14
Nodes (3): cleanup_label(), run_cleanup_steps(), test_normalize_cleanup_steps_preserves_explicit_empty_list()

### Community 80 - "DailyLogWriter"
Cohesion: 0.13
Nodes (9): DailyLogWriter, test_daily_log_writer_async_ui_write_and_future_handling(), async_ui(), run_in_loop(), test_daily_log_writer_closes_coroutine_on_error(), test_daily_log_writer_reopens_if_fp_closed_externally(), test_daily_log_writer_thread_safety(), test_daily_log_writer_ui_write_outside_lock_no_deadlock() (+1 more)

### Community 81 - "test_i18n_parity.py"
Cohesion: 0.29
Nodes (5): _field_names(), _load_locale(), test_i18n_all_values_non_empty_strings(), test_i18n_placeholder_parity(), test_i18n_pt_en_key_parity()

### Community 83 - "CaptureResult"
Cohesion: 0.24
Nodes (3): FakeRunner, test_runtime_subdirectory_link_is_rejected(), CaptureResult

### Community 84 - "SpeedtestNetProvider"
Cohesion: 0.18
Nodes (4): SpeedtestNetProvider, test_every_bandwidth_provider_runs_in_an_isolated_worker(), test_speedtest_provider_uses_isolated_json_subprocess(), fake_popen()

### Community 85 - "_validate_app_ca"
Cohesion: 0.16
Nodes (9): _system_ssl_context(), _certificate_is_ca(), visit(), _der_contains_fortinet_untrusted(), visit(), _der_tlvs(), _normalized_ca_pem(), _validate_app_ca() (+1 more)

### Community 88 - "FakeProcess"
Cohesion: 0.12
Nodes (4): FakeProcess, test_hls_h264_uses_remux_without_audio(), fake_popen(), HlsProcess

### Community 90 - "is_android"
Cohesion: 0.19
Nodes (4): test_env_detection_flags(), is_android(), is_termux(), should_show_docker_tab()

### Community 93 - "VareduraTextualApp"
Cohesion: 0.06
Nodes (7): _cleanup_checkbox_id(), RichRenderable, VareduraTextualApp, build_cleanup_status_panel(), get_language(), test_shutdown_stop_monitors_sets_events(), test_startup_merge_and_pause_resume_generation_guard()

### Community 94 - "._fstrim_wsl_distros_async"
Cohesion: 0.17
Nodes (5): _emit(), test_fstrim_wsl_distros_checks_dd_trap_and_returncode(), fake_run(), test_recreate_vhdx_handles_existing_bak_and_async_never_calls_blocking_sleep(), fake_run_async()

### Community 95 - "video.py"
Cohesion: 0.08
Nodes (12): abrir_stream(), _achar_exe(), capturar_e_abrir_snapshot(), detectar_player(), _drain_stderr(), erro_se_morreu(), _montar_comando(), _spawn_player() (+4 more)

### Community 96 - "i18n/__init__.py"
Cohesion: 0.07
Nodes (8): merge_visible_selection(), _detect_system_language(), get_supported_languages(), _load_translations(), _normalize_locale(), save_preference(), set_language(), test_filtered_target_changes_preserve_hidden_selections()

### Community 97 - "typing"
Cohesion: 0.24
Nodes (4): __getattr__(), StalkerConfig, test_legacy_defaults_never_restore_speculative_external_target(), test_legacy_monitor_returns_without_ping_when_onboarding_is_incomplete()

### Community 99 - "test_port_scanner.py"
Cohesion: 0.38
Nodes (9): _conn(), _patch_processes(), test_get_listening_ports_access_denied_label(), test_get_listening_ports_filters_dedups_and_sorts(), test_get_listening_ports_keeps_distinct_bind_ips_for_same_pid_and_port(), test_get_process_connections_count_orders_and_limits(), test_run_full_scan_aggregates_state(), test_search_port_includes_none_and_zero_pid_sockets() (+1 more)

### Community 100 - "handle_key"
Cohesion: 0.14
Nodes (11): handle_key(), load_prefs(), prompt_change_contracted_speed(), prompt_change_gateway(), prompt_change_interval(), prompt_change_threshold(), save_prefs(), set_allow_full_history_export() (+3 more)

### Community 101 - "quick_cleanup.py"
Cohesion: 0.22
Nodes (5): main(), quick_cleanup(), run_cmd(), _wait_enter_if_tty(), test_quick_cleanup_main_guards_tty_and_exit_code()

### Community 102 - "on"
Cohesion: 0.19
Nodes (4): on, pull_request, push, branches

### Community 103 - "test_textual_termux.py"
Cohesion: 0.15
Nodes (14): init(), _load_preference(), isolated_termux_env(), test_docker_tab_visibility_in_termux_mode(), test_narrow_mobile_dashboard_layout_and_quick_actions(), test_termux_hub_claro_and_services_subtabs(), test_termux_onboarding_non_blocking_f12_and_screenshot(), test_termux_outage_notifications() (+6 more)

### Community 105 - "test_auto_speed.py"
Cohesion: 0.11
Nodes (19): is_due(), _load_state(), network_block_reason(), normalize_minutes(), run_scheduled(), _save_state(), NetworkKind, _FakeTester (+11 more)

### Community 108 - "descobrir_stream"
Cohesion: 0.14
Nodes (10): monta(), monta(), _prog(), _worker_cancelled(), Par, _promover_caminho(), resolver_ip(), _tratar_falha_step() (+2 more)

### Community 110 - "GeometricRule"
Cohesion: 0.22
Nodes (7): test_rules_handle_track_id_zero_explicitly(), detect(), test_zone_intrusion_rule(), Detection, GeometricRule, LoiteringRule, ZoneIntrusionRule

### Community 111 - "textual_app.py"
Cohesion: 0.04
Nodes (40): theme_name(), _add_common_status_rows(), build_cleanup_steps_table(), build_dashboard_status(), build_scanner_tables(), build_settings_status_table(), build_tool_option(), cleanup_label_key() (+32 more)

### Community 116 - "os"
Cohesion: 0.09
Nodes (23): test_cli_status_and_check_json(), test_cron_toggle_preserves_other_entries(), test_resolve_github_token_precedence_and_no_secret_in_label(), test_run_git_authenticated_uses_ephemeral_askpass_and_redacts(), fake_run(), test_save_token_file_rejects_empty_or_multiline(), test_update_repository_states_and_cooldown(), test_updater_posix_python_askpass_single_token_redaction_and_safe_prefs() (+15 more)

### Community 122 - "save_network_config"
Cohesion: 0.21
Nodes (6): save_network_config(), test_background_switch_in_settings_drives_the_scheduler(), test_settings_saves_auto_speed_interval(), test_speed_tab_shows_plan_history_including_background_runs(), _prefs(), isolated_ui_prefs()

### Community 145 - "network_diagnostics.py"
Cohesion: 0.07
Nodes (33): _collect_proxy_configuration(), _default_route_command(), DiagnosticCancelled, _interface_addresses(), _is_vpn_interface(), _parse_macos_dhcp_configuration(), _parse_macos_network_services(), _parse_resolv_lines() (+25 more)

### Community 148 - "PingStats"
Cohesion: 0.29
Nodes (3): make_ascii_graph(), make_graph_panel(), PingStats

### Community 175 - "PlansMixin"
Cohesion: 0.06
Nodes (18): _default_preset(), _fmt_number(), _fmt_optional(), _fmt_speed(), PlansMixin, ActiveNetwork, apply_profile(), bind_to_network() (+10 more)

### Community 181 - "._accept_ping_result"
Cohesion: 0.10
Nodes (4): anatel_minimums(), SpeedVerdict, test_additional_targets_do_not_update_primary_health_sparkline(), test_callback_from_previous_network_run_is_discarded()

### Community 186 - "test_ai_vision.py"
Cohesion: 0.17
Nodes (9): test_geometric_line_intersection(), test_iou_calculation(), test_nms_suppression(), test_point_in_polygon(), compute_iou(), nms(), ccw(), point_in_polygon() (+1 more)

### Community 188 - "_ChunkStream"
Cohesion: 0.17
Nodes (6): _ChunkStream, http_download_worker(), worker(), http_upload_worker(), worker(), add()

### Community 189 - "test_stream_processor_monotonic_low_fps_and_listener_outside_lock"
Cohesion: 0.17
Nodes (4): test_stream_processor_monotonic_low_fps_and_listener_outside_lock(), test_stream_processor_pipeline(), SpatialEvent, AIStreamProcessor

### Community 190 - "_load_camera_backend"
Cohesion: 0.08
Nodes (10): _load_camera_backend(), adicionar_par(), carregar_vault(), remover_par(), salvar_vault(), escanear_portas_camera(), escanear_rede(), _probe() (+2 more)

### Community 193 - "PlanProfile"
Cohesion: 0.07
Nodes (25): number(), text(), current_cycle(), CycleWindow, describe_binding(), evaluate_speed(), _iso_date(), legacy_fixed_profile() (+17 more)

### Community 194 - "admin_tasks.py"
Cohesion: 0.33
Nodes (3): main(), parse_args(), test_admin_tasks_closes_cleaner_in_finally()

### Community 196 - "ping_targets.py"
Cohesion: 0.05
Nodes (30): ping(), build_ping_command(), create_custom_target(), _failure_status(), _is_android_env(), parse_ping_latency(), probe_ping(), target_catalog() (+22 more)

### Community 202 - "PingProbeResult"
Cohesion: 0.12
Nodes (8): _Flight, SchedulerTargetSnapshot, _TargetState, HostKind, PingProbeResult, PingSample, fake_probe(), burst()

### Community 205 - "steps"
Cohesion: 0.36
Nodes (8): steps, continue-on-error, name, run, uses, with, steps, enable-cache

### Community 207 - "rules.py"
Cohesion: 0.24
Nodes (3): test_line_crossing_rule(), EventSeverity, LineCrossingRule

### Community 210 - "test"
Cohesion: 0.29
Nodes (7): test, os, fail-fast, matrix, name, runs-on, strategy

### Community 217 - "NetIPPacket"
Cohesion: 0.23
Nodes (4): NetIPPacket, handler(), test_netip_packet_incomplete_buffer(), test_netip_packet_serialization()

## Knowledge Gaps
- **1 isolated node(s):** `varedura`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 1193 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **127 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `t()` connect `t` to `get_speed_tester`, `test_textual_app.py`, `WSLDockerCleaner`, `load_network_config`, `report_pdf.py`, `camera_bridge.py`, `CamerasMixin`, `ShutdownScreen`, `auto_speed.py`, `PingStats`, `outage_log.py`, `stalker.py`, `.compact_vhdx_files_async`, `.compact_vhdx_files`, `PingTarget`, `PlansMixin`, `test_port_catalog.py`, `ExportDestinationScreen`, `test_layout.py`, `._accept_ping_result`, `contract_view.py`, `._render_target_cards`, `.run_command_async`, `_load_camera_backend`, `PlanProfile`, `admin_tasks.py`, `TermuxMixin`, `TargetPickerScreen`, `._speed_summary_text`, `.docker_cleanup`, `TermuxKeysMixin`, `.on_button_pressed`, `is_android`, `VareduraTextualApp`, `._fstrim_wsl_distros_async`, `video.py`, `i18n/__init__.py`, `handle_key`, `quick_cleanup.py`, `test_textual_termux.py`, `.run_as_admin`, `descobrir_stream`, `textual_app.py`, `._compose_cameras`, `save_network_config`?**
  _High betweenness centrality (0.125) - this node is a cross-community bridge._
- **Are the 63 inferred relationships involving `VareduraTextualApp` (e.g. with `ExportDestinationScreen` and `RepairConfirmationScreen`) actually correct?**
  _`VareduraTextualApp` has 63 INFERRED edges - model-reasoned connections that need verification._
- **What connects `varedura` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `get_speed_tester` be split into smaller, more focused modules?**
  _Cohesion score 0.12535612535612536 - nodes in this community are weakly interconnected._
- **Why does `VareduraTextualApp` connect `VareduraTextualApp` to `test_textual_app.py`, `load_network_config`, `test_netinfo.py`, `CamerasMixin`, `ShutdownScreen`, `ContinuousSpeedTester`, `outage_log.py`, `stalker.py`, `PlansMixin`, `test_port_catalog.py`, `ExportDestinationScreen`, `test_layout.py`, `._accept_ping_result`, `._render_target_cards`, `test_textual_cleanup_worker_uses_fake_cleaner`, `test_textual_docker_reward_and_achievement`, `RepairConfirmationScreen`, `TermuxMixin`, `t`, `TargetPickerScreen`, `test_shutdown_close_resources_terminates_players`, `test_textual_cameras.py`, `TermuxKeysMixin`, `.on_button_pressed`, `is_android`, `run_textual_app`, `on`, `test_textual_termux.py`, `test_auto_speed.py`, `textual_app.py`, `save_network_config`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `WSLDockerCleaner` (e.g. with `DailyLogWriter` and `docker_full_cleanup()`) actually correct?**
  _`WSLDockerCleaner` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `SpeedSample` be split into smaller, more focused modules?**
  _Cohesion score 0.09468599033816426 - nodes in this community are weakly interconnected._