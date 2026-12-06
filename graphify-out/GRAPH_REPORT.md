# Graph Report - Varedura  (2026-12-06)

## Corpus Check
- 119 files · ~179,785 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 6)

## Summary
- 3481 nodes · 9341 edges · 207 communities (90 shown, 117 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 712 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c1ead352`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- speed_worker.py
- json
- SpeedSample
- test_textual_app.py
- .configure_wsl_sparse
- CameraBridge
- stream_processor.py
- load_network_config
- PingScheduler
- compute_health_score
- report_pdf.py
- network_repairs.py
- test_rtsp_modules.py
- re
- credenciais.py
- camera_bridge.py
- CamerasMixin
- test_network_diagnostics.py
- socket
- ContinuousSpeedTester
- test_camera_bridge.py
- test_network_repairs.py
- outage_log.py
- stalker.py
- PlanProfile
- CommandResult
- steps
- .compact_vhdx_files_async
- set_keyboard_key
- server.py
- WSLDockerCleaner
- xiongmai.py
- PingTarget
- FFmpegRunner
- MultiProviderSpeedTester
- Event
- XiongmaiNetIPClient
- test_speed_cleanup.py
- core.py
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
- camera_engine.py
- quick_cleanup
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
- DataUsageTracker
- SpeedtestNetProvider
- copy_to_clipboard
- TermuxKeysMixin
- Detection
- FakeProcess
- t
- TargetSelection
- test_android_adaptations.py
- test_bridge_restart_terminates_only_matching_orphan_ffmpeg
- get_language
- _HangingPopen
- shutil
- textual_termux.py
- test_cleaner_lazy_daily_log_writer_and_context_manager
- SpatialEvent
- test_textual_termux.py
- .run_as_admin
- auto_speed.py
- descobrir_stream
- test_compact_vhdx_async_skips_recreate_by_default_and_nonblocking
- GeometricRule
- textual_app.py
- textual_cameras.py
- os
- varedura
- termux_install.sh
- network_diagnostics.py
- PlansMixin
- MotionHeatmap
- test_ai_vision.py
- speed_providers.py
- test_stream_processor_monotonic_low_fps_and_listener_outside_lock
- _load_camera_backend
- _ManualFuture
- QuotaStatus
- ping_targets.py
- SofiaP2PClient
- ContractMixin
- ping_scheduler.py
- rules.py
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
- `test_network_cards_reflow_for_any_terminal_size()` --uses--> `TargetPingCard`  [INFERRED]
  tests/test_textual_app.py → cli/textual_app.py
- `test_background_switch_in_settings_drives_the_scheduler()` --uses--> `VareduraTextualApp`  [INFERRED]
  tests/test_auto_speed.py → cli/textual_app.py
- `test_settings_saves_auto_speed_interval()` --uses--> `VareduraTextualApp`  [INFERRED]
  tests/test_auto_speed.py → cli/textual_app.py
- `test_speed_tab_shows_plan_history_including_background_runs()` --uses--> `VareduraTextualApp`  [INFERRED]
  tests/test_auto_speed.py → cli/textual_app.py

## Import Cycles
- 2-file cycle: `cli/textual_app.py -> cli/textual_cameras.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_contract.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_plans.py -> cli/textual_app.py`
- 2-file cycle: `cli/textual_app.py -> cli/textual_termux.py -> cli/textual_app.py`

## Communities (207 total, 117 thin omitted)

### Community 0 - "speed_worker.py"
Cohesion: 0.25
Nodes (3): FastComProvider, main(), run_provider()

### Community 1 - "json"
Cohesion: 0.07
Nodes (33): carregar_regioes(), test_contract_core_imports_no_interface_or_heavy_backend(), test_bleachbit_summary_in_portuguese_and_english(), test_children_are_direct_subfolders_largest_first(), test_cleaner_policy_keeps_personal_data_out(), test_mcp_answers_are_compact(), test_mcp_cleanup_needs_confirmation_and_previews_by_default(), test_usb_drives_count_as_external() (+25 more)

### Community 2 - "SpeedSample"
Cohesion: 0.13
Nodes (17): build_report(), _atomic_write(), get_usage_tracker(), load_speed_samples(), record_speed_sample(), samples_for_report(), _stored_medium(), SpeedSample (+9 more)

### Community 3 - "test_textual_app.py"
Cohesion: 0.05
Nodes (37): ShutdownScreen, PortInfo, PortScannerState, ProcessConnections, _patch_network(), fake_probe(), test_capture_screenshot_saves_svg_and_txt(), test_desktop_export_dialog_persisted_evidence_and_auto_open() (+29 more)

### Community 5 - "CameraBridge"
Cohesion: 0.10
Nodes (11): test_shutdown_oserror_still_terminates_process_shuts_executor_and_releases_lock(), _atomic_write_json(), CameraBridge, order(), CaptureResult, _is_link_like(), _iso_now(), _parse_iso() (+3 more)

### Community 6 - "stream_processor.py"
Cohesion: 0.23
Nodes (3): ObjectDetector, YOLONanoDetector, AIStreamProcessor

### Community 7 - "load_network_config"
Cohesion: 0.09
Nodes (22): load_network_config(), save_network_config(), _verified_stored_app_ca(), prompt_change_external(), test_background_switch_in_settings_drives_the_scheduler(), test_settings_saves_auto_speed_interval(), test_speed_tab_shows_plan_history_including_background_runs(), _set_prefs() (+14 more)

### Community 8 - "PingScheduler"
Cohesion: 0.13
Nodes (23): PingScheduler, loop(), PingStatus, _Clock, _gateway(), _ManualExecutor, _result(), _selection() (+15 more)

### Community 9 - "compute_health_score"
Cohesion: 0.26
Nodes (8): _clamp(), compute_health_score(), test_health_score_all_timeouts_is_critical(), test_health_score_falls_back_to_local_history_and_respects_window(), test_health_score_great_connection_is_top_tier(), test_health_score_laggy_is_lower_than_clean(), test_health_score_no_data_is_neutral(), test_health_score_speed_compliance_weights_10_percent()

### Community 11 - "report_pdf.py"
Cohesion: 0.06
Nodes (46): date_format(), _detect_system_language(), init(), _load_preference(), _load_translations(), _normalize_locale(), save_preference(), set_language() (+38 more)

### Community 12 - "network_repairs.py"
Cohesion: 0.06
Nodes (35): DiagnosisReport, ProbeKind, _system_ssl_context(), _action_id(), _certificate_is_ca(), visit(), _der_contains_fortinet_untrusted(), visit() (+27 more)

### Community 13 - "test_rtsp_modules.py"
Cohesion: 0.08
Nodes (31): carregar_lista(), combinar_credenciais(), hosts_da_faixa(), normalizar_faixa(), InfoStream, _monta_url_teste(), _setup_resolver(), test_carregar_lista_arquivo_ausente() (+23 more)

### Community 14 - "re"
Cohesion: 0.07
Nodes (33): AdapterInfo, _clean_ssid(), detect_active_network(), detect_default_gateway(), _detect_unix(), _detect_windows(), _kind_from_interface(), _linux_adapters() (+25 more)

### Community 15 - "credenciais.py"
Cohesion: 0.08
Nodes (17): adicionar_par(), carregar_conhecidos(), carregar_vault(), CredencialIP, esquecer_ip(), lembrar_ip(), Par, _promover_caminho() (+9 more)

### Community 16 - "camera_bridge.py"
Cohesion: 0.09
Nodes (15): configurar(), _redact_arg(), redact_sensitive(), RedactingFilter, RedactingFormatter, test_redacting_formatter_covers_exception_text(), test_redaction_removes_rtsp_userinfo_password_and_basic_auth(), test_log_redact_sensitive_covers_all_camera_schemes_and_http_auth() (+7 more)

### Community 17 - "CamerasMixin"
Cohesion: 0.06
Nodes (6): CamerasMixin, _worker(), _redact(), remover_regiao(), comando_mpv_terminal(), test_video_android_player_priority_and_commands()

### Community 18 - "test_network_diagnostics.py"
Cohesion: 0.08
Nodes (35): collect_network_snapshot(), DiagnosticOptions, HttpObservation, NetworkDiagnosticEngine, ProxyConfiguration, run_network_diagnosis(), SnapshotCollector, _diagnose() (+27 more)

### Community 19 - "socket"
Cohesion: 0.14
Nodes (8): _base24(), detectar_redes(), _eh_privado_utilizavel(), _ip_primario(), _ips_hostname(), RedeLocal, test_rede_colliding_24_keeps_primario_and_geo_no_permanent_error_cache(), fake_urlopen()

### Community 20 - "ContinuousSpeedTester"
Cohesion: 0.06
Nodes (13): ContinuousSpeedTester, SpeedStats, SpeedTestConfig, SpeedTestResult, test_bandwidth_worker_cancellation_is_observed_promptly(), test_continuous_loop_uses_the_same_reservation_path(), test_continuous_stop_cleans_active_drivers(), test_prepared_bandwidth_test_honors_cancel_before_worker_starts() (+5 more)

### Community 21 - "test_camera_bridge.py"
Cohesion: 0.21
Nodes (34): command(), make_bridge(), new_id(), put_command(), shutdown_executor(), test_active_session_json_not_overwritten_by_stale_or_conflicting_start(), test_capture_logs_only_sanitized_state_transitions(), test_catalog_is_sanitized_and_atomic() (+26 more)

### Community 24 - "test_network_repairs.py"
Cohesion: 0.18
Nodes (34): NetworkInterface, NetworkState, RepairExecutor, RepairKind, RepairStatus, _action(), _fake_der_certificate(), FakeRunner (+26 more)

### Community 25 - "outage_log.py"
Cohesion: 0.11
Nodes (20): _atomic_write(), load_outages(), load_quality_samples(), monitored_seconds(), Outage, _outage_from_dict(), _outage_to_dict(), OutageTracker (+12 more)

### Community 26 - "stalker.py"
Cohesion: 0.03
Nodes (52): __getattr__(), start_continuous_testing(), analyze_lag_source(), check_keyboard(), ContractInfo, export_combined_report(), _flush_stdin(), get_export_status() (+44 more)

### Community 28 - "PlanProfile"
Cohesion: 0.09
Nodes (33): _add_months(), ClauseCheck, ComplianceReport, evaluate_contract(), evidence_window(), fidelity_status(), FidelityStatus, _in_peak() (+25 more)

### Community 29 - "CommandResult"
Cohesion: 0.10
Nodes (14): CommandResult, RepairAction, RepairResult, SubprocessRepairRunner, run(), run(), run(), run() (+6 more)

### Community 30 - "steps"
Cohesion: 0.10
Nodes (23): concurrency, cancel-in-progress, group, jobs, lint, test, name, runs-on (+15 more)

### Community 31 - ".compact_vhdx_files_async"
Cohesion: 0.10
Nodes (7): get_docker_vhdx_paths(), _ps_single_quoted(), _temp_file_path(), test_compact_vhdx_skips_recreate_unless_opted_in_and_tracks_partial_failure(), test_elevated_command_skips_uac_when_already_admin_and_uses_exec_on_unix(), test_get_docker_vhdx_paths_discovers_disk_layout(), test_windows_elevated_command_encodes_child_and_cleans_temp_files()

### Community 32 - "set_keyboard_key"
Cohesion: 0.18
Nodes (9): test_extra_keys_macros_and_temporary_keyboard_key(), test_publish_export_copies_to_shared_documents(), extra_key_macros(), visit(), publish_export(), _read_extra_keys(), set_keyboard_key(), shared_documents_dir() (+1 more)

### Community 33 - "server.py"
Cohesion: 0.09
Nodes (14): _confirmation_required(), disk_cleanup(), disk_overview(), disk_top(), docker_full_cleanup(), docker_quick_cleanup(), docker_status(), _dry_run_preview() (+6 more)

### Community 34 - "WSLDockerCleaner"
Cohesion: 0.10
Nodes (5): WSLDockerCleaner, test_cleanup_temp_files_async_uses_to_thread_and_returns_true_when_clean(), test_cleanup_temp_files_never_touches_docker_config_or_containers(), test_normalize_cleanup_steps_preserves_explicit_empty_list(), test_stop_docker_wsl_uses_elevated_batch_without_process_errors()

### Community 35 - "xiongmai.py"
Cohesion: 0.20
Nodes (5): encrypt_xiongmai_digest(), encrypt_xiongmai_password(), NetIPMsgId, PTZCommand, test_xiongmai_password_encryption()

### Community 36 - "PingTarget"
Cohesion: 0.10
Nodes (14): mask_ip(), NetworkHistoryRecord, NetworkSessionHistory, summarize_latencies(), PingProbeResult, PingTarget, TargetCategory, _result() (+6 more)

### Community 37 - "FFmpegRunner"
Cohesion: 0.12
Nodes (7): test_capture_snapshot_flags_and_redacted_403_classification(), test_hls_h264_uses_remux_without_audio(), test_snapshot_failure_is_reduced_to_safe_enum(), fake_run(), FFmpegRunner, HlsProcess, _replace_with_retry()

### Community 41 - "Event"
Cohesion: 0.05
Nodes (16): _bounded_daemon_call(), _collect_linux_dhcp_configuration(), CommandRunner, _drain_stream(), _parse_nm_active_uuid(), _parse_nm_ipv4_method(), ProbeBackend, _redact_text() (+8 more)

### Community 47 - "XiongmaiNetIPClient"
Cohesion: 0.15
Nodes (7): NetIPPacket, XiongmaiNetIPClient, _delayed_stop(), MockNetIPServer, test_netip_client_workflow(), test_netip_multipacket_reassembly_garbage_resync_and_eof_close(), test_netip_ptz_timer_cancelled_on_close_never_reconnects()

### Community 48 - "test_speed_cleanup.py"
Cohesion: 0.12
Nodes (11): BrasilBandaLargaProvider, _chrome_service(), _safe_quit(), _sane_ping(), FakeDriver, test_chrome_service_suppresses_console_window(), test_provider_cleanup_quits_and_clears_driver(), test_safe_quit_calls_quit() (+3 more)

### Community 49 - "core.py"
Cohesion: 0.07
Nodes (13): main(), parse_args(), main(), run_cmd(), _wait_enter_if_tty(), main(), _powershell_encoded_command(), buscar_prefixos_por_asn() (+5 more)

### Community 50 - "test_port_catalog.py"
Cohesion: 0.14
Nodes (12): sort_key(), classify_exposure(), describe_port(), is_exposed(), _load(), test_catalog_keys_translated(), test_classify_exposure(), test_describe_port_ephemeral() (+4 more)

### Community 51 - "ExportDestinationScreen"
Cohesion: 0.12
Nodes (5): ExportDestinationScreen, merge_visible_selection(), test_export_destination_screen_validates_and_handles_browse_fallback(), on_mount(), test_filtered_target_changes_preserve_hidden_selections()

### Community 52 - "test_layout.py"
Cohesion: 0.09
Nodes (8): columns_for(), layout_tier(), run_textual_app(), main(), _prefs(), test_compact_mode_only_on_narrow_screens(), test_layout_tiers_and_columns(), test_theme_toggle_persists_and_narrow_header_has_no_subtitle()

### Community 53 - "contract_view.py"
Cohesion: 0.16
Nodes (15): format_datetime(), adapter_rows(), AdapterRow, build_contract_panel(), complaint_text(), ContractPanelState, ContractRow, format_duration() (+7 more)

### Community 54 - ".run_command_async"
Cohesion: 0.08
Nodes (10): _strip_powershell_clixml(), _emit(), _drain_and_wait(), stream_reader(), test_fstrim_wsl_distros_checks_dd_trap_and_returncode(), fake_run(), test_powershell_clixml_progress_is_removed_from_stderr(), test_recreate_vhdx_handles_existing_bak_and_async_never_calls_blocking_sleep() (+2 more)

### Community 55 - "install.ps1"
Cohesion: 0.27
Nodes (18): Add-ToUserPath(), Get-CmdVersion(), Ask-Action(), Check-Dependencies(), Confirm-Yes(), Detect-OS(), Do-Check(), Do-Install() (+10 more)

### Community 56 - "install.sh"
Cohesion: 0.28
Nodes (20): cmd_exists(), get_version(), is_installed(), main(), refresh_path(), install.sh script, ask_action(), check_dependencies() (+12 more)

### Community 58 - "camera_engine.py"
Cohesion: 0.14
Nodes (5): CameraMetadata, UnifiedCameraSource, test_camera_engine_snapshot_uses_timeout_and_redacts_logs(), test_camera_engine_url_encoding_empty_username_and_ipv6(), test_unified_camera_source_netip()

### Community 59 - "SimetProvider"
Cohesion: 0.16
Nodes (3): ProgressState, SimetProvider, test_provider_cleanup_without_driver_is_safe()

### Community 60 - "termux_env.py"
Cohesion: 0.07
Nodes (31): test_collect_android_telemetry_battery_api_fallback_and_never_raises(), test_discover_termux_tools_builtins_claro_shortcuts_and_custom(), test_discover_termux_tools_ignores_invalid_custom_json(), test_env_detection_flags(), test_mobile_bytes_zombie_pid_and_wakelock_marker(), test_root_and_claro_suite_detection(), test_termux_services_list_and_toggle(), AndroidTelemetry (+23 more)

### Community 61 - "load_private_inventory"
Cohesion: 0.12
Nodes (11): test_inventory_does_not_create_ghost_camera_for_matched_region(), test_inventory_id_survives_password_change_inside_vendor_path(), test_inventory_ids_are_stable_and_private_state_has_no_endpoint(), test_inventory_never_uses_ip_as_default_name(), _canonical_rtsp_identity(), IdentityStore, load_private_inventory(), _resolution_parts() (+3 more)

### Community 62 - "NetworkSnapshot"
Cohesion: 0.13
Nodes (13): classify_diagnosis(), Confidence, Evidence, _evidence_for_snapshot(), _failure_probe(), FailureCause, _http_failure_cause(), _local_probes() (+5 more)

### Community 63 - "fake_run_command"
Cohesion: 0.08
Nodes (16): CleanupStepResult, test_compact_vhdx_files_requests_elevation_and_falls_back(), test_compact_vhdx_reports_failure_when_diskpart_fails_without_optimize_vhd(), test_configure_wsl_sparse_elevates_manage_commands(), test_configure_wsl_sparse_skips_missing_docker_distros_and_keeps_config(), test_configure_wsl_sparse_warns_but_does_not_fail_when_manage_fails(), test_container_step_only_prunes_stopped_containers(), test_docker_cleanup_preserves_running_containers() (+8 more)

### Community 66 - "port_scanner.py"
Cohesion: 0.12
Nodes (21): get_listening_ports(), get_process_connections_count(), get_system_network_stats(), _read_proc_meminfo(), _read_proc_net_totals(), run_full_scan(), _safe_net_connections(), search_port() (+13 more)

### Community 67 - "camera_engine.py"
Cohesion: 0.17
Nodes (6): _build_stream_url(), CameraCapabilities, CameraProtocol, _format_host(), parse_camera_url(), test_parse_camera_url()

### Community 68 - "quick_cleanup"
Cohesion: 0.22
Nodes (4): quick_cleanup(), __init__(), test_quick_cleanup_reuses_central_cleaner(), __init__()

### Community 69 - "mapa.py"
Cohesion: 0.16
Nodes (9): _widget(), cor_para(), _eh_terra(), _gerar_bitmap(), _interp(), Pino, projetar_celula(), _px_para_latlon() (+1 more)

### Community 71 - "TermuxMixin"
Cohesion: 0.09
Nodes (5): _format_bytes(), TermuxMixin, list_termux_services(), is_cron_update_enabled(), _read_crontab()

### Community 72 - "LocationStore"
Cohesion: 0.24
Nodes (3): CameraLocation, LocationStore, _valid_uuid()

### Community 74 - "TargetPickerScreen"
Cohesion: 0.07
Nodes (7): RepairConfirmationScreen, TargetPickerScreen, TicketScreen, on, pull_request, push, branches

### Community 75 - "tickets.py"
Cohesion: 0.21
Nodes (10): add_ticket(), _clean(), delete_ticket(), load_tickets(), _new_id(), _read(), resolve_ticket(), Ticket (+2 more)

### Community 76 - "test_textual_cameras.py"
Cohesion: 0.13
Nodes (25): number(), text(), adicionar_regiao(), Regiao, salvar_regioes(), isolated_state(), open_cameras(), test_cameras_401_limit_preserves_saved_url_and_opens_on_click() (+17 more)

### Community 77 - "CameraFleetManager"
Cohesion: 0.18
Nodes (5): CameraFleetManager, DiscoveredCamera, XiongmaiDiscovery, test_camera_fleet_manager(), test_register_camera_closes_replaced_camera()

### Community 80 - "DailyLogWriter"
Cohesion: 0.12
Nodes (9): DailyLogWriter, test_daily_log_writer_async_ui_write_and_future_handling(), async_ui(), run_in_loop(), test_daily_log_writer_closes_coroutine_on_error(), test_daily_log_writer_reopens_if_fp_closed_externally(), test_daily_log_writer_thread_safety(), test_daily_log_writer_ui_write_outside_lock_no_deadlock() (+1 more)

### Community 81 - "test_i18n_parity.py"
Cohesion: 0.29
Nodes (5): _field_names(), _load_locale(), test_i18n_all_values_non_empty_strings(), test_i18n_placeholder_parity(), test_i18n_pt_en_key_parity()

### Community 84 - "SpeedtestNetProvider"
Cohesion: 0.18
Nodes (4): SpeedtestNetProvider, test_every_bandwidth_provider_runs_in_an_isolated_worker(), test_speedtest_provider_uses_isolated_json_subprocess(), fake_popen()

### Community 85 - "copy_to_clipboard"
Cohesion: 0.13
Nodes (8): test_collect_android_telemetry_parses_sysfs_proc_and_ip(), fake_run(), test_native_text_dialog_parses_ok_and_cancel(), test_termux_api_helpers(), copy_to_clipboard(), native_text_dialog(), share_file(), toggle_keyboard_page()

### Community 87 - "Detection"
Cohesion: 0.17
Nodes (3): test_line_crossing_rule(), Detection, LineCrossingRule

### Community 88 - "FakeProcess"
Cohesion: 0.15
Nodes (4): FakeProcess, FakeRunner, test_runtime_subdirectory_link_is_rejected(), fake_popen()

### Community 89 - "t"
Cohesion: 0.03
Nodes (9): VareduraTextualApp, t(), stop_continuous_testing(), PingStats, test_additional_targets_do_not_update_primary_health_sparkline(), test_callback_from_previous_network_run_is_discarded(), test_shutdown_close_resources_terminates_players(), test_shutdown_stop_monitors_sets_events() (+1 more)

### Community 90 - "TargetSelection"
Cohesion: 0.25
Nodes (4): _drain_pipe_text(), TargetSelection, test_selection_enforces_five_persistent_and_primary(), test_selection_round_trip_and_legacy_migration()

### Community 91 - "test_android_adaptations.py"
Cohesion: 0.32
Nodes (4): _render(), test_dashboard_hides_docker_and_mcp_rows_without_docker_tab(), test_dashboard_traffic_uses_android_wifi_counters(), test_interfaces_fall_back_to_sysfs_when_stats_are_denied()

### Community 93 - "get_language"
Cohesion: 0.06
Nodes (9): RichRenderable, TargetPingCard, build_settings_status_table(), is_mcp_configured(), load_git_autoupdate_pref(), toggle_mcp_config(), get_language(), get_supported_languages() (+1 more)

### Community 95 - "shutil"
Cohesion: 0.06
Nodes (27): abrir_stream(), _achar_exe(), classificar_erro_rtsp(), detectar_player(), _drain_stderr(), erro_se_morreu(), _ffplay_disponivel(), _ffprobe_disponivel() (+19 more)

### Community 97 - "test_cleaner_lazy_daily_log_writer_and_context_manager"
Cohesion: 0.33
Nodes (3): test_cleaner_lazy_daily_log_writer_and_context_manager(), close(), close()

### Community 103 - "test_textual_termux.py"
Cohesion: 0.17
Nodes (12): isolated_termux_env(), test_docker_tab_visibility_in_termux_mode(), test_narrow_mobile_dashboard_layout_and_quick_actions(), test_termux_hub_claro_and_services_subtabs(), test_termux_onboarding_non_blocking_f12_and_screenshot(), test_termux_outage_notifications(), test_termux_password_dialog_hides_value_width_resets_rows_and_tools_no_dup(), test_termux_tool_launcher_modes_and_arg_guard() (+4 more)

### Community 105 - "auto_speed.py"
Cohesion: 0.06
Nodes (36): _command(), describe_status(), _in_peak_window(), is_background_enabled(), is_cron_enabled(), is_due(), last_run(), _load_state() (+28 more)

### Community 108 - "descobrir_stream"
Cohesion: 0.15
Nodes (14): monta(), monta(), _prog(), _worker_cancelled(), descobrir_stream(), _eh_erro_rede_fatal(), test_descobrir_stream_continua_apos_404_e_para_no_401_anotando_caminho(), fake_validar() (+6 more)

### Community 110 - "GeometricRule"
Cohesion: 0.19
Nodes (6): test_rules_handle_track_id_zero_explicitly(), test_zone_intrusion_rule(), EventSeverity, GeometricRule, LoiteringRule, ZoneIntrusionRule

### Community 111 - "textual_app.py"
Cohesion: 0.04
Nodes (36): _cleanup_checkbox_id(), theme_name(), _add_common_status_rows(), anatel_minimums(), build_cleanup_status_panel(), build_cleanup_steps_table(), build_dashboard_status(), build_ports_summary() (+28 more)

### Community 112 - "textual_cameras.py"
Cohesion: 0.07
Nodes (7): _campo(), ClickOpenDataTable, _escolher_arquivo_txt(), Geo, geolocalizar(), caminhos(), _dedup()

### Community 116 - "os"
Cohesion: 0.08
Nodes (25): _write_prefs_atomic(), _salvar_json(), test_cli_status_and_check_json(), test_cron_toggle_preserves_other_entries(), test_resolve_github_token_precedence_and_no_secret_in_label(), test_run_git_authenticated_uses_ephemeral_askpass_and_redacts(), fake_run(), test_save_token_file_rejects_empty_or_multiline() (+17 more)

### Community 145 - "network_diagnostics.py"
Cohesion: 0.07
Nodes (35): _valid_legacy_host(), _collect_proxy_configuration(), _default_route_command(), _detect_platform_name(), DiagnosticCancelled, _interface_addresses(), _is_vpn_interface(), _parse_macos_dhcp_configuration() (+27 more)

### Community 175 - "PlansMixin"
Cohesion: 0.04
Nodes (41): _default_preset(), _fmt_number(), _fmt_optional(), _fmt_speed(), PlansMixin, ActiveNetwork, apply_profile(), bind_to_network() (+33 more)

### Community 185 - "MotionHeatmap"
Cohesion: 0.19
Nodes (3): test_motion_heatmap(), MotionHeatmap, VideoFrame

### Community 186 - "test_ai_vision.py"
Cohesion: 0.23
Nodes (7): test_detector_1to1_greedy_tracking_no_duplicate_track_ids(), test_iou_calculation(), test_nms_suppression(), test_point_in_polygon(), compute_iou(), nms(), point_in_polygon()

### Community 188 - "speed_providers.py"
Cohesion: 0.08
Nodes (10): _ChunkStream, CloudflareProvider, http_download_worker(), worker(), http_upload_worker(), worker(), measure_parallel(), add() (+2 more)

### Community 189 - "test_stream_processor_monotonic_low_fps_and_listener_outside_lock"
Cohesion: 0.20
Nodes (3): test_stream_processor_monotonic_low_fps_and_listener_outside_lock(), detect(), test_stream_processor_pipeline()

### Community 190 - "_load_camera_backend"
Cohesion: 0.07
Nodes (14): _load_camera_backend(), obter_logger(), _build_rtsp_request(), escanear_portas_camera(), escanear_rede(), _probe(), ResultadoRTSP, _strip_userinfo() (+6 more)

### Community 196 - "ping_targets.py"
Cohesion: 0.06
Nodes (30): ping(), build_ping_command(), create_custom_target(), _failure_status(), _is_android_env(), parse_ping_latency(), PingSample, probe_ping() (+22 more)

### Community 202 - "ping_scheduler.py"
Cohesion: 0.16
Nodes (5): _Flight, SchedulerTargetSnapshot, TargetRole, _TargetState, HostKind

### Community 207 - "rules.py"
Cohesion: 0.29
Nodes (3): test_geometric_line_intersection(), ccw(), segments_intersect()

### Community 217 - "NetIPPacket"
Cohesion: 0.36
Nodes (3): handler(), test_netip_packet_incomplete_buffer(), test_netip_packet_serialization()

## Knowledge Gaps
- **1 isolated node(s):** `varedura`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 1208 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **117 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `t()` connect `t` to `SpeedSample`, `test_textual_app.py`, `.configure_wsl_sparse`, `load_network_config`, `report_pdf.py`, `credenciais.py`, `CamerasMixin`, `stalker.py`, `.compact_vhdx_files_async`, `WSLDockerCleaner`, `PingTarget`, `PlansMixin`, `core.py`, `ExportDestinationScreen`, `test_layout.py`, `contract_view.py`, `.run_command_async`, `_load_camera_backend`, `ping_targets.py`, `quick_cleanup`, `TermuxMixin`, `ContractMixin`, `TargetPickerScreen`, `tickets.py`, `run_cleanup_steps`, `TermuxKeysMixin`, `test_android_adaptations.py`, `get_language`, `textual_termux.py`, `.run_as_admin`, `auto_speed.py`, `descobrir_stream`, `textual_app.py`, `textual_cameras.py`?**
  _High betweenness centrality (0.149) - this node is a cross-community bridge._
- **Are the 63 inferred relationships involving `VareduraTextualApp` (e.g. with `ExportDestinationScreen` and `RepairConfirmationScreen`) actually correct?**
  _`VareduraTextualApp` has 63 INFERRED edges - model-reasoned connections that need verification._
- **What connects `varedura` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.07013574660633484 - nodes in this community are weakly interconnected._
- **Why does `VareduraTextualApp` connect `t` to `SpeedSample`, `test_textual_app.py`, `load_network_config`, `CamerasMixin`, `test_network_diagnostics.py`, `ContinuousSpeedTester`, `PlansMixin`, `ExportDestinationScreen`, `test_layout.py`, `TermuxMixin`, `ContractMixin`, `TargetPickerScreen`, `test_textual_cameras.py`, `run_cleanup_steps`, `TermuxKeysMixin`, `get_language`, `test_textual_termux.py`, `auto_speed.py`, `textual_app.py`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Should `SpeedSample` be split into smaller, more focused modules?**
  _Cohesion score 0.12773109243697478 - nodes in this community are weakly interconnected._
- **Why does `ContinuousSpeedTester` connect `ContinuousSpeedTester` to `SpeedSample`, `test_textual_app.py`, `auto_speed.py`, `test_speed_cleanup.py`, `SpeedtestNetProvider`, `stalker.py`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._