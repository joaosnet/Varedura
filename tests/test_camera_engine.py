"""Unit tests for the Unified Camera Engine."""

from rtsp.camera_engine import (
    CameraFleetManager,
    CameraProtocol,
    UnifiedCameraSource,
    parse_camera_url,
)
from tests.test_xiongmai_p2p import MockNetIPServer


def test_parse_camera_url():
    # RTSP URL
    p1 = parse_camera_url("rtsp://admin:pass123@192.168.1.50:554/live/ch0")
    assert p1["protocol"] == CameraProtocol.RTSP
    assert p1["host"] == "192.168.1.50"
    assert p1["port"] == 554
    assert p1["username"] == "admin"
    assert p1["password"] == "pass123"
    assert p1["path"] == "/live/ch0"

    # iCSee / NetIP URL
    p2 = parse_camera_url("icsee://admin:@192.168.1.60")
    assert p2["protocol"] == CameraProtocol.ICSEE_NETIP
    assert p2["host"] == "192.168.1.60"
    assert p2["port"] == 34567

    # Sofia P2P URL
    p3 = parse_camera_url("p2p://admin:secret@d76a0123456789ab")
    assert p3["protocol"] == CameraProtocol.SOFIA_P2P
    assert p3["host"] == "d76a0123456789ab"
    assert p3["username"] == "admin"
    assert p3["password"] == "secret"


def test_unified_camera_source_netip():
    server = MockNetIPServer()
    try:
        source = UnifiedCameraSource(
            url=f"icsee://admin:pass123@{server.host}:{server.port}",
            camera_id="test_cam_01",
            name="Front Porch",
        )

        assert source.protocol == CameraProtocol.ICSEE_NETIP
        assert source.camera_id == "test_cam_01"

        meta = source.validate()
        assert meta.is_online is True
        assert meta.capabilities.ptz is True

        snap = source.capture_snapshot()
        assert snap is not None
        assert snap.startswith(b"\xff\xd8")

        assert source.ptz_move("DirectionUp", step=4) is True
        assert source.ptz_stop() is True

        source.close()
    finally:
        server.stop()


def test_camera_fleet_manager():
    fleet = CameraFleetManager()
    cam1 = fleet.register_camera("rtsp://admin:pass@192.168.1.10/stream")
    cam2 = fleet.register_camera("icsee://admin:1234@192.168.1.20:34567")

    assert len(fleet.list_cameras()) == 2
    assert fleet.get_camera(cam1.camera_id) is not None
    assert fleet.get_camera(cam2.camera_id) is not None

    fleet.close_all()
    assert len(fleet.list_cameras()) == 0


def test_camera_engine_url_encoding_empty_username_and_ipv6():
    src = UnifiedCameraSource(
        url="rtsps://[::1]:7441/live/main?token=abc&hd=1",
        username="",
        password="p@ss:word/1",
    )
    assert src.username == ""
    built = src.get_rtsp_url()
    assert built == "rtsps://:p%40ss%3Aword%2F1@[::1]:7441/live/main?token=abc&hd=1"

    src_no_auth = UnifiedCameraSource(url="rtsp://192.168.1.10:8554/ch1")
    assert src_no_auth.username == ""
    assert src_no_auth.get_rtsp_url() == "rtsp://192.168.1.10:8554/ch1"


def test_camera_engine_snapshot_uses_timeout_and_redacts_logs(monkeypatch, caplog):
    import logging
    import subprocess

    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        raise RuntimeError("boom on rtsp://admin:SuperSecret@10.0.0.5:554/live")

    monkeypatch.setattr("rtsp.camera_engine.subprocess.run", fake_run)
    src = UnifiedCameraSource("rtsp://admin:SuperSecret@10.0.0.5:554/live", camera_id="cam_x")

    with caplog.at_level(logging.DEBUG, logger="varedura.camera_engine"):
        assert src.capture_snapshot(timeout=2.0) is None

    assert any("rtsp://<redacted>" in rec.message for rec in caplog.records)
    assert all("SuperSecret" not in rec.message for rec in caplog.records)

    # Also check successful command flags
    calls.clear()
    monkeypatch.setattr(
        "rtsp.camera_engine.subprocess.run",
        lambda cmd, **kwargs: calls.append((cmd, kwargs))
        or subprocess.CompletedProcess(cmd, 0, stdout=b"\xff\xd8" + b"x" * 600, stderr=b""),
    )
    snap = src.capture_snapshot(timeout=2.0)
    assert snap is not None
    cmd, kwargs = calls[0]
    assert "-stimeout" not in cmd
    assert "-timeout" in cmd and cmd[cmd.index("-timeout") + 1] == "2000000"
    assert "-nostdin" in cmd
    assert kwargs["stdin"] is subprocess.DEVNULL


def test_register_camera_closes_replaced_camera():
    fleet = CameraFleetManager()
    cam1 = fleet.register_camera("rtsp://192.168.1.10/ch1", camera_id="same_id")
    closed = []
    orig_close = cam1.close
    cam1.close = lambda: (closed.append(True), orig_close())[1]

    cam2 = fleet.register_camera("rtsp://192.168.1.11/ch2", camera_id="same_id")
    assert closed == [True]
    assert fleet.get_camera("same_id") is cam2
    fleet.close_all()
