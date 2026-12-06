# Graph Report - Varedura  (2026-12-06)

## Corpus Check
- 119 files · ~180,206 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 6)

## Summary
- 3485 nodes · 9352 edges · 205 communities (89 shown, 116 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 712 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9d237f85`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- PlansMixin
- json
- get_speed_tester
- test_textual_app.py
- .configure_wsl_sparse
- CameraBridge
- test_docker_cleanup.py
- load_network_config
- PingScheduler
- compute_health_score
- report_pdf.py
- network_repairs.py
- test_rtsp_modules.py
- netinfo.py
- credenciais.py
- camera_bridge.py
- CamerasMixin
- test_network_diagnostics.py
- main
- ContinuousSpeedTester
- test_camera_bridge.py
- test_network_repairs.py
- outage_log.py
- stalker.py
- PlanProfile
- CommandResult
- steps
- .compact_vhdx_files_async
- handle_key
- server.py
- WSLDockerCleaner
- PTZCommand
- PingTarget
- FFmpegRunner
- SpeedTestProvider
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
- ._cameras_handle_button
- termux_env.py
- load_private_inventory
- NetworkSnapshot
- fake_run_command
- port_scanner.py
- test_camera_engine.py
- quick_cleanup
- mapa.py
- TermuxMixin
- LocationStore
- TargetPickerScreen
- tickets.py
- test_textual_cameras.py
- camera_bridge.py
- MLabNdt7Provider
- test_netinfo.py
- DailyLogWriter
- test_i18n_parity.py
- DataUsageTracker
- get_language
- list_network_adapters
- test_textual_termux.py
- Detection
- CaptureResult
- t
- TargetSelection
- test_android_adaptations.py
- test_bridge_restart_terminates_only_matching_orphan_ffmpeg
- t
- _HangingPopen
- shutil
- ._compose_cameras
- monitor/__init__.py
- platform
- .is_admin
- auto_speed.py
- descobrir_stream
- test_compact_vhdx_async_skips_recreate_by_default_and_nonblocking
- run_textual_app
- textual_app.py
- textual_cameras.py
- os
- varedura
- termux_install.sh
- network_diagnostics.py
- ._worker_browse
- has_claro_suite
- BridgeAlreadyRunning
- PlansMixin
- MotionHeatmap
- speed_worker.py
- _load_camera_backend
- _ManualFuture
- ping_targets.py
- SofiaP2PClient
- ContractMixin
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
- `_report()` --uses--> `ProbeKind`  [INFERRED]
  tests/test_network_repairs.py → monitor/network_diagnostics.py
- `fake_validar()` --calls--> `InfoStream`  [EXTRACTED]
  tests/test_rtsp_modules.py → rtsp/video.py
- `fake_validar()` --calls--> `InfoStream`  [EXTRACTED]
  tests/test_rtsp_modules.py → rtsp/video.py
- `fake_validar()` --calls--> `InfoStream`  [EXTRACTED]
  tests/test_rtsp_modules.py → rtsp/video.py
- `fake_validar()` --calls--> `InfoStream`  [EXTRACTED]
  tests/test_rtsp_modules.py → rtsp/video.py

## Import Cycles
- 2-file cycle: `cli/textual_app.py -> cli/textual_cameras.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_contract.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_plans.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_termux.py -> cli/textual_app.py`

## Communities (205 total, 116 thin omitted)

### Community 0 - "PlansMixin"
Cohesion: 0.07
Nodes (6): _default_preset(), _fmt_number(), _fmt_optional(), _fmt_speed(), PlansMixin, test_new_plan_defaults_follow_the_app_language()

### Community 1 - "json"
Cohesion: 0.08
Nodes (30): disk_cleanup(), disk_top(), test_bleachbit_summary_in_portuguese_and_english(), test_children_are_direct_subfolders_largest_first(), test_cleaner_policy_keeps_personal_data_out(), test_mcp_cleanup_needs_confirmation_and_previews_by_default(), test_old_temp_files_go_recent_ones_stay(), test_usb_drives_count_as_external() (+22 more)

### Community 2 - "get_speed_tester"
Cohesion: 0.13
Nodes (13): get_speed_tester(), start_continuous_testing(), export_combined_report(), _generate_combined_pdf_worker(), get_last_export_path(), snapshot_ping_history(), wait_for_export(), _pdf_reader() (+5 more)

### Community 3 - "test_textual_app.py"
Cohesion: 0.05
Nodes (37): ShutdownScreen, PortInfo, PortScannerState, ProcessConnections, _patch_network(), fake_probe(), test_capture_screenshot_saves_svg_and_txt(), test_contract_form_and_panel_follow_the_active_plan() (+29 more)

### Community 4 - ".configure_wsl_sparse"
Cohesion: 0.11
Nodes (4): test_ensure_sparse_wslconfig_handles_bom_encodings(), test_fstrim_wsl_distros_checks_dd_trap_and_returncode(), fake_run(), test_parse_wsl_distros_drops_shell_metacharacters()

### Community 5 - "CameraBridge"
Cohesion: 0.13
Nodes (10): test_shutdown_oserror_still_terminates_process_shuts_executor_and_releases_lock(), ActiveSession, _atomic_write_json(), CameraBridge, order(), _is_link_like(), _iso_now(), main() (+2 more)

### Community 6 - "test_docker_cleanup.py"
Cohesion: 0.08
Nodes (15): main(), run_cmd(), _wait_enter_if_tty(), CleanupStepResult, get_docker_vhdx_paths(), _strip_powershell_clixml(), test_compact_vhdx_skips_recreate_unless_opted_in_and_tracks_partial_failure(), test_get_docker_vhdx_paths_discovers_disk_layout() (+7 more)

### Community 7 - "load_network_config"
Cohesion: 0.08
Nodes (22): load_network_config(), save_network_config(), _verified_stored_app_ca(), PingStats, test_background_switch_in_settings_drives_the_scheduler(), test_settings_saves_auto_speed_interval(), test_speed_tab_shows_plan_history_including_background_runs(), _set_prefs() (+14 more)

### Community 8 - "PingScheduler"
Cohesion: 0.11
Nodes (25): PingScheduler, loop(), TargetRole, _TargetState, TargetCategory, _Clock, _gateway(), _ManualExecutor (+17 more)

### Community 9 - "compute_health_score"
Cohesion: 0.26
Nodes (8): _clamp(), compute_health_score(), test_health_score_all_timeouts_is_critical(), test_health_score_falls_back_to_local_history_and_respects_window(), test_health_score_great_connection_is_top_tier(), test_health_score_laggy_is_lower_than_clean(), test_health_score_no_data_is_neutral(), test_health_score_speed_compliance_weights_10_percent()

### Community 11 - "report_pdf.py"
Cohesion: 0.06
Nodes (46): date_format(), _detect_system_language(), init(), _load_preference(), _load_translations(), _normalize_locale(), save_preference(), set_language() (+38 more)

### Community 12 - "network_repairs.py"
Cohesion: 0.05
Nodes (35): _system_ssl_context(), _action_id(), _certificate_is_ca(), visit(), _der_contains_fortinet_untrusted(), visit(), _der_tlvs(), _disruptive_block_reason() (+27 more)

### Community 13 - "test_rtsp_modules.py"
Cohesion: 0.08
Nodes (31): carregar_lista(), hosts_da_faixa(), normalizar_faixa(), _monta_url_teste(), _setup_resolver(), test_carregar_lista_arquivo_ausente(), test_carregar_lista_ignora_branco_e_comentarios(), test_combinar_credenciais_apenas_uma_lista() (+23 more)

### Community 14 - "netinfo.py"
Cohesion: 0.16
Nodes (11): _clean_ssid(), detect_active_network(), _kind_from_interface(), parse_netsh_wlan(), parse_route_adapter(), parse_route_get(), _sysfs_link_speed(), _windows_route_adapter() (+3 more)

### Community 15 - "credenciais.py"
Cohesion: 0.05
Nodes (28): _load_camera_backend(), adicionar_par(), carregar_conhecidos(), carregar_vault(), combinar_credenciais(), CredencialIP, esquecer_ip(), lembrar_ip() (+20 more)

### Community 16 - "camera_bridge.py"
Cohesion: 0.14
Nodes (9): configurar(), _redact_arg(), redact_sensitive(), RedactingFilter, RedactingFormatter, test_redacting_formatter_covers_exception_text(), test_redaction_removes_rtsp_userinfo_password_and_basic_auth(), test_log_redact_sensitive_covers_all_camera_schemes_and_http_auth() (+1 more)

### Community 18 - "test_network_diagnostics.py"
Cohesion: 0.08
Nodes (35): collect_network_snapshot(), DiagnosticOptions, HttpObservation, NetworkDiagnosticEngine, ProxyConfiguration, run_network_diagnosis(), SnapshotCollector, _diagnose() (+27 more)

### Community 19 - "main"
Cohesion: 0.07
Nodes (15): run_full_scan(), stop_continuous_testing(), analyze_lag_source(), get_export_status(), is_android(), main(), _initial_port_scan(), make_connections_panel() (+7 more)

### Community 20 - "ContinuousSpeedTester"
Cohesion: 0.06
Nodes (15): ContinuousSpeedTester, SpeedStats, SpeedTestConfig, SpeedTestResult, test_bandwidth_worker_cancellation_is_observed_promptly(), test_continuous_loop_uses_the_same_reservation_path(), test_continuous_stop_cleans_active_drivers(), test_every_bandwidth_provider_runs_in_an_isolated_worker() (+7 more)

### Community 21 - "test_camera_bridge.py"
Cohesion: 0.22
Nodes (32): command(), make_bridge(), new_id(), put_command(), shutdown_executor(), test_active_session_json_not_overwritten_by_stale_or_conflicting_start(), test_capture_logs_only_sanitized_state_transitions(), test_catalog_is_sanitized_and_atomic() (+24 more)

### Community 24 - "test_network_repairs.py"
Cohesion: 0.18
Nodes (34): NetworkInterface, NetworkState, RepairExecutor, RepairKind, RepairStatus, _action(), _fake_der_certificate(), FakeRunner (+26 more)

### Community 25 - "outage_log.py"
Cohesion: 0.10
Nodes (22): _atomic_write(), load_outages(), load_quality_samples(), monitored_seconds(), Outage, _outage_from_dict(), _outage_to_dict(), OutageTracker (+14 more)

### Community 26 - "stalker.py"
Cohesion: 0.06
Nodes (14): check_keyboard(), ContractInfo, _flush_stdin(), get_ping_command(), get_top_network_hogs(), _get_top_network_hogs_fallback(), _has_persisted_evidence(), make_ascii_graph() (+6 more)

### Community 28 - "PlanProfile"
Cohesion: 0.10
Nodes (32): _in_peak_window(), _add_months(), ClauseCheck, ComplianceReport, evaluate_contract(), evidence_window(), fidelity_status(), FidelityStatus (+24 more)

### Community 29 - "CommandResult"
Cohesion: 0.15
Nodes (12): CommandResult, DiagnosisReport, RepairAction, RepairResult, RepairRunner, run(), run(), run() (+4 more)

### Community 30 - "steps"
Cohesion: 0.10
Nodes (23): concurrency, cancel-in-progress, group, jobs, lint, test, name, runs-on (+15 more)

### Community 31 - ".compact_vhdx_files_async"
Cohesion: 0.14
Nodes (5): _powershell_encoded_command(), _ps_single_quoted(), _temp_file_path(), test_elevated_command_skips_uac_when_already_admin_and_uses_exec_on_unix(), test_windows_elevated_command_encodes_child_and_cleans_temp_files()

### Community 32 - "handle_key"
Cohesion: 0.12
Nodes (13): handle_key(), load_prefs(), prompt_change_contracted_speed(), prompt_change_external(), prompt_change_gateway(), prompt_change_interval(), prompt_change_threshold(), prompt_export_report() (+5 more)

### Community 33 - "server.py"
Cohesion: 0.12
Nodes (12): _confirmation_required(), disk_overview(), docker_full_cleanup(), docker_quick_cleanup(), docker_status(), _dry_run_preview(), get_logs(), _is_docker_running() (+4 more)

### Community 34 - "WSLDockerCleaner"
Cohesion: 0.11
Nodes (5): WSLDockerCleaner, test_cleanup_temp_files_async_uses_to_thread_and_returns_true_when_clean(), test_cleanup_temp_files_never_touches_docker_config_or_containers(), test_normalize_cleanup_steps_preserves_explicit_empty_list(), test_stop_docker_wsl_uses_elevated_batch_without_process_errors()

### Community 36 - "PingTarget"
Cohesion: 0.11
Nodes (15): mask_ip(), NetworkHistoryRecord, NetworkSessionHistory, summarize_latencies(), SchedulerTargetSnapshot, PingProbeResult, PingSample, PingTarget (+7 more)

### Community 37 - "FFmpegRunner"
Cohesion: 0.09
Nodes (9): FakeProcess, test_capture_snapshot_flags_and_redacted_403_classification(), test_hls_h264_uses_remux_without_audio(), test_set_location_rejects_invalid_or_free_text_payload(), test_snapshot_failure_is_reduced_to_safe_enum(), test_snapshot_is_published_atomically_with_subprocess_mock(), fake_run(), FFmpegRunner (+1 more)

### Community 40 - "SpeedTestProvider"
Cohesion: 0.07
Nodes (6): get_multi_provider(), MultiProviderSpeedTester, SpeedtestNetProvider, SpeedTestProvider, test_speedtest_provider_uses_isolated_json_subprocess(), fake_popen()

### Community 41 - "Event"
Cohesion: 0.06
Nodes (14): _bounded_daemon_call(), CommandRunner, _detect_platform_name(), _drain_stream(), ProbeBackend, _redact_text(), SubprocessCommandRunner, SystemProbeBackend (+6 more)

### Community 47 - "XiongmaiNetIPClient"
Cohesion: 0.18
Nodes (4): NetIPPacket, XiongmaiNetIPClient, test_netip_client_workflow(), test_netip_multipacket_reassembly_garbage_resync_and_eof_close()

### Community 48 - "test_speed_cleanup.py"
Cohesion: 0.07
Nodes (14): BrasilBandaLargaProvider, _chrome_service(), ProgressState, _safe_quit(), _sane_ping(), SimetProvider, FakeDriver, test_chrome_service_suppresses_console_window() (+6 more)

### Community 49 - "amostra_ips_belem.py"
Cohesion: 0.20
Nodes (4): buscar_prefixos_por_asn(), obter_amostra_aleatoria(), obter_blocos_rede(), obter_espaco_amostral_completo()

### Community 50 - "test_port_catalog.py"
Cohesion: 0.14
Nodes (12): sort_key(), classify_exposure(), describe_port(), is_exposed(), _load(), test_catalog_keys_translated(), test_classify_exposure(), test_describe_port_ephemeral() (+4 more)

### Community 51 - "ExportDestinationScreen"
Cohesion: 0.13
Nodes (5): ExportDestinationScreen, merge_visible_selection(), test_export_destination_screen_validates_and_handles_browse_fallback(), on_mount(), test_filtered_target_changes_preserve_hidden_selections()

### Community 52 - "test_layout.py"
Cohesion: 0.13
Nodes (6): columns_for(), layout_tier(), _prefs(), test_compact_mode_only_on_narrow_screens(), test_layout_tiers_and_columns(), test_theme_toggle_persists_and_narrow_header_has_no_subtitle()

### Community 53 - "contract_view.py"
Cohesion: 0.17
Nodes (15): format_datetime(), adapter_rows(), AdapterRow, build_contract_panel(), complaint_text(), ContractPanelState, ContractRow, format_duration() (+7 more)

### Community 54 - ".run_command_async"
Cohesion: 0.12
Nodes (6): _emit(), _drain_and_wait(), stream_reader(), test_recreate_vhdx_handles_existing_bak_and_async_never_calls_blocking_sleep(), fake_run_async(), test_run_command_async_handles_long_lines_tuples_and_cancellation()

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
Cohesion: 0.04
Nodes (53): salvar_snapshot(), _vlc_android_instalado(), test_collect_android_telemetry_battery_api_fallback_and_never_raises(), test_collect_android_telemetry_parses_sysfs_proc_and_ip(), fake_run(), test_discover_termux_tools_builtins_claro_shortcuts_and_custom(), test_discover_termux_tools_ignores_invalid_custom_json(), test_env_detection_flags() (+45 more)

### Community 61 - "load_private_inventory"
Cohesion: 0.11
Nodes (11): test_inventory_does_not_create_ghost_camera_for_matched_region(), test_inventory_id_survives_password_change_inside_vendor_path(), test_inventory_ids_are_stable_and_private_state_has_no_endpoint(), test_inventory_never_uses_ip_as_default_name(), _canonical_rtsp_identity(), IdentityStore, load_private_inventory(), _resolution_parts() (+3 more)

### Community 62 - "NetworkSnapshot"
Cohesion: 0.12
Nodes (15): classify_diagnosis(), Confidence, Evidence, _evidence_for_snapshot(), _failure_probe(), FailureCause, _http_failure_cause(), _local_probes() (+7 more)

### Community 63 - "fake_run_command"
Cohesion: 0.11
Nodes (10): test_compact_vhdx_files_requests_elevation_and_falls_back(), test_compact_vhdx_reports_failure_when_diskpart_fails_without_optimize_vhd(), test_configure_wsl_sparse_elevates_manage_commands(), test_configure_wsl_sparse_skips_missing_docker_distros_and_keeps_config(), test_configure_wsl_sparse_warns_but_does_not_fail_when_manage_fails(), test_container_step_only_prunes_stopped_containers(), test_docker_cleanup_preserves_running_containers(), fake_run_command() (+2 more)

### Community 66 - "port_scanner.py"
Cohesion: 0.13
Nodes (19): get_listening_ports(), get_process_connections_count(), get_system_network_stats(), _read_proc_meminfo(), _read_proc_net_totals(), _safe_net_connections(), search_port(), _conn() (+11 more)

### Community 67 - "test_camera_engine.py"
Cohesion: 0.16
Nodes (6): CameraFleetManager, CameraProtocol, parse_camera_url(), test_camera_fleet_manager(), test_parse_camera_url(), test_register_camera_closes_replaced_camera()

### Community 68 - "quick_cleanup"
Cohesion: 0.09
Nodes (8): quick_cleanup(), test_cleaner_lazy_daily_log_writer_and_context_manager(), close(), test_mcp_server_uses_stderr_console_and_shell_false_commands(), close(), __init__(), test_quick_cleanup_reuses_central_cleaner(), __init__()

### Community 69 - "mapa.py"
Cohesion: 0.16
Nodes (9): _widget(), cor_para(), _eh_terra(), _gerar_bitmap(), _interp(), Pino, projetar_celula(), _px_para_latlon() (+1 more)

### Community 71 - "TermuxMixin"
Cohesion: 0.11
Nodes (4): _format_bytes(), TermuxMixin, list_termux_services(), is_cron_update_enabled()

### Community 72 - "LocationStore"
Cohesion: 0.16
Nodes (5): CameraLocation, LocationStore, _parse_iso(), _utc_now(), _valid_uuid()

### Community 74 - "TargetPickerScreen"
Cohesion: 0.09
Nodes (6): RepairConfirmationScreen, TargetPickerScreen, on, pull_request, push, branches

### Community 75 - "tickets.py"
Cohesion: 0.18
Nodes (12): build_report(), add_ticket(), _clean(), delete_ticket(), load_tickets(), _new_id(), _read(), resolve_ticket() (+4 more)

### Community 76 - "test_textual_cameras.py"
Cohesion: 0.10
Nodes (28): number(), text(), _base24(), detectar_redes(), _eh_privado_utilizavel(), _ip_primario(), _ips_hostname(), RedeLocal (+20 more)

### Community 77 - "camera_bridge.py"
Cohesion: 0.08
Nodes (7): measure_parallel(), CameraCapabilities, Geo, geolocalizar(), DiscoveredCamera, XiongmaiDiscovery, _finite_real()

### Community 78 - "MLabNdt7Provider"
Cohesion: 0.14
Nodes (3): MLabNdt7Provider, _WebSocket, SpeedTestResult

### Community 79 - "test_netinfo.py"
Cohesion: 0.21
Nodes (11): detect_default_gateway(), _detect_unix(), _detect_windows(), _patch_run(), test_detect_default_gateway_dispatches_by_platform(), test_detect_default_gateway_returns_none_on_total_failure(), test_detect_unix_falls_back_through_android_strategies(), test_detect_unix_falls_back_to_netstat() (+3 more)

### Community 80 - "DailyLogWriter"
Cohesion: 0.13
Nodes (9): DailyLogWriter, test_daily_log_writer_async_ui_write_and_future_handling(), async_ui(), run_in_loop(), test_daily_log_writer_closes_coroutine_on_error(), test_daily_log_writer_reopens_if_fp_closed_externally(), test_daily_log_writer_thread_safety(), test_daily_log_writer_ui_write_outside_lock_no_deadlock() (+1 more)

### Community 81 - "test_i18n_parity.py"
Cohesion: 0.29
Nodes (5): _field_names(), _load_locale(), test_i18n_all_values_non_empty_strings(), test_i18n_placeholder_parity(), test_i18n_pt_en_key_parity()

### Community 83 - "DataUsageTracker"
Cohesion: 0.23
Nodes (3): _atomic_write(), DataUsageTracker, test_usage_counts_deltas_survives_reboot_and_rolls_cycle()

### Community 85 - "list_network_adapters"
Cohesion: 0.25
Nodes (7): AdapterInfo, _linux_adapters(), list_network_adapters(), _max_listed_speed(), parse_wifi_standards(), parse_windows_adapters(), test_adapters_report_current_and_supported_link()

### Community 86 - "test_textual_termux.py"
Cohesion: 0.08
Nodes (13): TermuxKeysMixin, isolated_termux_env(), test_docker_tab_visibility_in_termux_mode(), test_narrow_mobile_dashboard_layout_and_quick_actions(), test_termux_hub_claro_and_services_subtabs(), test_termux_onboarding_non_blocking_f12_and_screenshot(), test_termux_outage_notifications(), test_termux_password_dialog_hides_value_width_resets_rows_and_tools_no_dup() (+5 more)

### Community 87 - "Detection"
Cohesion: 0.06
Nodes (22): test_detector_1to1_greedy_tracking_no_duplicate_track_ids(), test_geometric_line_intersection(), test_iou_calculation(), test_line_crossing_rule(), test_nms_suppression(), test_point_in_polygon(), test_rules_handle_track_id_zero_explicitly(), test_zone_intrusion_rule() (+14 more)

### Community 88 - "CaptureResult"
Cohesion: 0.19
Nodes (4): FakeRunner, test_runtime_subdirectory_link_is_rejected(), CaptureResult, _require_safe_child()

### Community 89 - "t"
Cohesion: 0.04
Nodes (7): _cleanup_checkbox_id(), VareduraTextualApp, test_additional_targets_do_not_update_primary_health_sparkline(), test_callback_from_previous_network_run_is_discarded(), test_shutdown_close_resources_terminates_players(), test_shutdown_stop_monitors_sets_events(), test_startup_merge_and_pause_resume_generation_guard()

### Community 90 - "TargetSelection"
Cohesion: 0.13
Nodes (8): _drain_pipe_text(), target_by_id(), target_catalog(), TargetSelection, test_catalog_has_stable_ids_and_unique_entries(), test_probe_ping_returns_structured_success(), test_selection_enforces_five_persistent_and_primary(), test_selection_round_trip_and_legacy_migration()

### Community 91 - "test_android_adaptations.py"
Cohesion: 0.14
Nodes (9): build_dashboard_status(), _fmt_android_battery(), _fmt_data_mb(), _fmt_memory(), _fmt_ping(), _fmt_traffic(), _render(), test_dashboard_hides_docker_and_mcp_rows_without_docker_tab() (+1 more)

### Community 93 - "t"
Cohesion: 0.06
Nodes (6): TicketScreen, RichRenderable, TargetPingCard, get_supported_languages(), t(), is_termux()

### Community 95 - "shutil"
Cohesion: 0.05
Nodes (37): abrir_stream(), _achar_exe(), classificar_erro_rtsp(), comando_mpv_terminal(), descobrir_stream(), detectar_player(), _drain_stderr(), _eh_erro_rede_fatal() (+29 more)

### Community 97 - "monitor/__init__.py"
Cohesion: 0.28
Nodes (4): __getattr__(), StalkerConfig, test_legacy_defaults_never_restore_speculative_external_target(), test_legacy_monitor_returns_without_ping_when_onboarding_is_incomplete()

### Community 103 - "platform"
Cohesion: 0.33
Nodes (3): _run(), _is_windows_admin(), test_run_uses_errors_replace_for_non_utf8_output()

### Community 104 - ".is_admin"
Cohesion: 0.12
Nodes (5): main(), parse_args(), main(), test_admin_tasks_closes_cleaner_in_finally(), test_run_as_admin_checks_shellexecute_rc_cwd_argv_and_modes()

### Community 105 - "auto_speed.py"
Cohesion: 0.07
Nodes (35): _command(), describe_status(), is_background_enabled(), is_cron_enabled(), is_due(), last_run(), _load_state(), main() (+27 more)

### Community 108 - "descobrir_stream"
Cohesion: 0.35
Nodes (4): monta(), monta(), _prog(), _worker_cancelled()

### Community 111 - "textual_app.py"
Cohesion: 0.04
Nodes (35): theme_name(), _add_common_status_rows(), anatel_minimums(), build_cleanup_status_panel(), build_cleanup_steps_table(), build_ports_summary(), build_scanner_tables(), build_settings_status_table() (+27 more)

### Community 112 - "textual_cameras.py"
Cohesion: 0.10
Nodes (3): caminhos(), _dedup(), test_graphify_artifact_excludes_private_runtime_sources()

### Community 116 - "os"
Cohesion: 0.07
Nodes (30): _write_prefs_atomic(), test_contract_core_imports_no_interface_or_heavy_backend(), _probe_modules(), test_entrypoint_import_is_a_lightweight_dispatcher(), test_first_textual_frame_does_not_import_monitor_backends(), test_idle_speed_tester_does_not_materialize_providers(), test_textual_shell_defers_optional_backends_and_images(), test_cli_status_and_check_json() (+22 more)

### Community 145 - "network_diagnostics.py"
Cohesion: 0.06
Nodes (37): _valid_legacy_host(), _collect_linux_dhcp_configuration(), _collect_proxy_configuration(), _default_route_command(), DiagnosticCancelled, _interface_addresses(), _is_vpn_interface(), _parse_macos_dhcp_configuration() (+29 more)

### Community 175 - "PlansMixin"
Cohesion: 0.05
Nodes (49): get_usage_tracker(), load_speed_samples(), record_speed_sample(), samples_for_report(), _stored_medium(), ActiveNetwork, apply_profile(), bind_to_network() (+41 more)

### Community 185 - "MotionHeatmap"
Cohesion: 0.11
Nodes (7): test_motion_heatmap(), test_stream_processor_monotonic_low_fps_and_listener_outside_lock(), detect(), test_stream_processor_pipeline(), MotionHeatmap, AIStreamProcessor, VideoFrame

### Community 188 - "speed_worker.py"
Cohesion: 0.08
Nodes (12): FastComProvider, _ChunkStream, CloudflareProvider, http_download_worker(), worker(), http_upload_worker(), worker(), add() (+4 more)

### Community 190 - "_load_camera_backend"
Cohesion: 0.11
Nodes (9): _build_rtsp_request(), escanear_portas_camera(), escanear_rede(), _probe(), ResultadoRTSP, _strip_userinfo(), testar_porta(), testar_rtsp() (+1 more)

### Community 196 - "ping_targets.py"
Cohesion: 0.08
Nodes (25): _Flight, build_ping_command(), create_custom_target(), _failure_status(), HostKind, _is_android_env(), parse_ping_latency(), PingStatus (+17 more)

### Community 200 - "SofiaP2PClient"
Cohesion: 0.13
Nodes (6): encrypt_xiongmai_digest(), encrypt_xiongmai_password(), NetIPMsgId, SofiaP2PClient, test_sofia_p2p_validates_peer_endpoint(), test_xiongmai_password_encryption()

### Community 217 - "NetIPPacket"
Cohesion: 0.21
Nodes (5): MockNetIPServer, handler(), test_netip_packet_incomplete_buffer(), test_netip_packet_serialization(), test_netip_ptz_timer_cancelled_on_close_never_reconnects()

## Knowledge Gaps
- **1 isolated node(s):** `varedura`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 1209 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **116 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `t()` connect `t` to `PlansMixin`, `get_speed_tester`, `test_textual_app.py`, `.configure_wsl_sparse`, `test_docker_cleanup.py`, `load_network_config`, `report_pdf.py`, `credenciais.py`, `CamerasMixin`, `._worker_browse`, `has_claro_suite`, `main`, `outage_log.py`, `stalker.py`, `.compact_vhdx_files_async`, `handle_key`, `WSLDockerCleaner`, `PingTarget`, `PlansMixin`, `ExportDestinationScreen`, `test_layout.py`, `contract_view.py`, `.run_command_async`, `._cameras_handle_button`, `quick_cleanup`, `TermuxMixin`, `ContractMixin`, `TargetPickerScreen`, `tickets.py`, `camera_bridge.py`, `get_language`, `test_textual_termux.py`, `t`, `TargetSelection`, `test_android_adaptations.py`, `._compose_cameras`, `._render_cards`, `._scan_faixa`, `.is_admin`, `auto_speed.py`, `descobrir_stream`, `textual_app.py`, `textual_cameras.py`?**
  _High betweenness centrality (0.160) - this node is a cross-community bridge._
- **Are the 63 inferred relationships involving `VareduraTextualApp` (e.g. with `ExportDestinationScreen` and `RepairConfirmationScreen`) actually correct?**
  _`VareduraTextualApp` has 63 INFERRED edges - model-reasoned connections that need verification._
- **What connects `varedura` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `PlansMixin` be split into smaller, more focused modules?**
  _Cohesion score 0.07428571428571429 - nodes in this community are weakly interconnected._
- **Why does `VareduraTextualApp` connect `t` to `PlansMixin`, `test_textual_app.py`, `load_network_config`, `CamerasMixin`, `test_network_diagnostics.py`, `main`, `ContinuousSpeedTester`, `ExportDestinationScreen`, `test_layout.py`, `TermuxMixin`, `ContractMixin`, `TargetPickerScreen`, `test_textual_cameras.py`, `get_language`, `test_textual_termux.py`, `t`, `auto_speed.py`, `run_textual_app`, `textual_app.py`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.08080808080808081 - nodes in this community are weakly interconnected._
- **Why does `CamerasMixin` connect `CamerasMixin` to `._compose_cameras`, `._render_cards`, `._scan_faixa`, `mapa.py`, `descobrir_stream`, `textual_app.py`, `textual_cameras.py`, `credenciais.py`, `._worker_browse`, `t`, `._cameras_handle_button`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._