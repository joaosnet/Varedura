"""Unit and integration tests for Edge AI Video Analytics Pipeline."""

import time

from varedura.ai_vision.detector import (
    Detection,
    compute_iou,
    nms,
)
from varedura.ai_vision.rules import (
    EventSeverity,
    LineCrossingRule,
    MotionHeatmap,
    ZoneIntrusionRule,
    point_in_polygon,
    segments_intersect,
)
from varedura.ai_vision.stream_processor import AIStreamProcessor


def test_iou_calculation():
    b1 = [0.0, 0.0, 1.0, 1.0]
    b2 = [0.0, 0.0, 1.0, 1.0]
    assert compute_iou(b1, b2) == 1.0

    b3 = [0.5, 0.5, 1.5, 1.5]
    iou = compute_iou(b1, b3)
    assert 0.14 < iou < 0.15

    b4 = [2.0, 2.0, 3.0, 3.0]
    assert compute_iou(b1, b4) == 0.0


def test_nms_suppression():
    d1 = Detection(class_id=0, class_name="person", confidence=0.9, bbox=(0.1, 0.1, 0.5, 0.5))
    d2 = Detection(class_id=0, class_name="person", confidence=0.8, bbox=(0.12, 0.12, 0.52, 0.52))
    d3 = Detection(class_id=2, class_name="car", confidence=0.85, bbox=(0.6, 0.6, 0.9, 0.9))

    kept = nms([d1, d2, d3], iou_threshold=0.45)
    assert len(kept) == 2
    assert d1 in kept
    assert d3 in kept
    assert d2 not in kept


def test_geometric_line_intersection():
    # Perpendicular intersecting segments
    A = (0.0, 0.5)
    B = (1.0, 0.5)
    C = (0.5, 0.0)
    D = (0.5, 1.0)
    assert segments_intersect(A, B, C, D) is True

    # Parallel non-intersecting segments
    E = (0.0, 0.2)
    F = (1.0, 0.2)
    assert segments_intersect(A, B, E, F) is False


def test_point_in_polygon():
    polygon = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]
    assert point_in_polygon((0.5, 0.5), polygon) is True
    assert point_in_polygon((0.1, 0.1), polygon) is False
    assert point_in_polygon((0.9, 0.9), polygon) is False


def test_line_crossing_rule():
    rule = LineCrossingRule(
        rule_id="rule_tripwire_1",
        name="Front Gate Line",
        line_start=(0.0, 0.5),
        line_end=(1.0, 0.5),
        target_classes=["person"],
    )

    det = Detection(
        class_id=0,
        class_name="person",
        confidence=0.95,
        bbox=(0.4, 0.55, 0.6, 0.75),  # centroid at (0.5, 0.65)
        track_id=1,
    )

    # History where track moved from (0.5, 0.3) -> (0.5, 0.65)
    history = {1: [(0.5, 0.3, time.time() - 0.2), (0.5, 0.65, time.time())]}

    events = rule.evaluate(camera_id="cam_01", detections=[det], history=history)
    assert len(events) == 1
    assert events[0].rule_id == "rule_tripwire_1"
    assert events[0].severity == EventSeverity.WARNING


def test_zone_intrusion_rule():
    polygon = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]
    rule = ZoneIntrusionRule(
        rule_id="rule_zone_1",
        name="Restricted Yard",
        polygon=polygon,
        min_dwell_seconds=0.0,  # immediate trigger
        target_classes=["person", "car"],
    )

    det_inside = Detection(
        class_id=0,
        class_name="person",
        confidence=0.9,
        bbox=(0.4, 0.4, 0.6, 0.6),  # centroid at (0.5, 0.5)
        track_id=2,
    )

    events = rule.evaluate(camera_id="cam_01", detections=[det_inside], history={})
    assert len(events) == 1
    assert events[0].rule_id == "rule_zone_1"
    assert events[0].severity == EventSeverity.CRITICAL


def test_motion_heatmap():
    hm = MotionHeatmap(grid_size=16, decay_rate=0.5)
    hm.add_point(0.5, 0.5, weight=2.0)
    matrix1 = hm.get_normalized_matrix()
    assert matrix1[8][8] == 1.0

    hm.decay()
    matrix2 = hm.get_normalized_matrix()
    assert matrix2[8][8] == 1.0  # normalized max is still 1.0 if only 1 point


def test_stream_processor_pipeline():
    processor = AIStreamProcessor(camera_id="cam_garage")
    rule = ZoneIntrusionRule(
        rule_id="rule_garage",
        name="Garage Floor",
        polygon=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
        min_dwell_seconds=0.0,
    )
    processor.add_rule(rule)

    recorded_events = []
    processor.add_event_listener(recorded_events.append)

    # Mock frame bytes
    fake_frame = b"\xff\xd8\xff\xe0...fake_jpeg"
    dets, events = processor.process_frame(fake_frame)

    summary = processor.get_status_summary()
    assert summary["camera_id"] == "cam_garage"
    assert summary["rules_count"] == 1
    assert "heatmap" in summary


def test_detector_1to1_greedy_tracking_no_duplicate_track_ids():
    from varedura.ai_vision.detector import YOLONanoDetector

    detector = YOLONanoDetector(use_onnx=False)
    prev = Detection(class_id=0, class_name="person", confidence=0.9, bbox=(0.1, 0.1, 0.5, 0.5))
    detector._assign_tracking_ids([prev])
    assert prev.track_id == 1

    # Two detections both overlap prev (> 0.25 IoU) in the next frame
    d_best = Detection(class_id=0, class_name="person", confidence=0.9, bbox=(0.1, 0.1, 0.5, 0.5))
    d_other = Detection(class_id=0, class_name="person", confidence=0.8, bbox=(0.15, 0.15, 0.55, 0.55))
    assigned = detector._assign_tracking_ids([d_other, d_best])
    assert d_best.track_id == 1
    assert d_other.track_id == 2
    assert len({d.track_id for d in assigned}) == 2


def test_rules_handle_track_id_zero_explicitly():
    from varedura.ai_vision.rules import LoiteringRule

    polygon = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    zone = ZoneIntrusionRule(
        rule_id="z0",
        name="Z0",
        polygon=polygon,
        min_dwell_seconds=0.0,
    )
    loiter = LoiteringRule(rule_id="l0", name="L0", max_dwell_seconds=0.0)
    det0 = Detection(class_id=0, class_name="person", confidence=0.9, bbox=(0.2, 0.2, 0.4, 0.4), track_id=0)

    zone.evaluate("cam", [det0], {})
    assert 0 in zone._zone_entry and -1 not in zone._zone_entry
    loiter.evaluate("cam", [det0], {})
    assert 0 in loiter._first_seen and -1 not in loiter._first_seen


def test_stream_processor_monotonic_low_fps_and_listener_outside_lock(monkeypatch):
    import varedura.ai_vision.stream_processor as sp

    mono = {"t": 1.0}  # < frame_interval (5.0s)
    monkeypatch.setattr(sp.time, "monotonic", lambda: mono["t"])

    class DummyDetector:
        def detect(self, frame_bytes):
            return [
                Detection(
                    class_id=0,
                    class_name="person",
                    confidence=0.9,
                    bbox=(0.2, 0.2, 0.4, 0.4),
                    track_id=0,
                )
            ]

    proc = AIStreamProcessor("cam1", detector=DummyDetector(), max_fps=0.2)
    assert proc.frame_interval == 5.0
    assert isinstance(proc._history, dict) and type(proc._history) is dict

    proc.add_rule(
        ZoneIntrusionRule(
            rule_id="z",
            name="Z",
            polygon=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
            min_dwell_seconds=0.0,
        )
    )
    lock_held_in_listener = []

    def listener(ev):
        # Verify lock is NOT held when listener runs (RLock wouldn't block same thread,
        # so check from another thread whether lock can be acquired!)
        acquired = proc._lock.acquire(blocking=False)
        lock_held_in_listener.append(not acquired)
        if acquired:
            proc._lock.release()

    def thread_listener(ev):
        import threading

        res = []
        t = threading.Thread(
            target=lambda: (
                res.append(proc._lock.acquire(blocking=False)),
                proc._lock.release() if res[0] else None,
            )
        )
        t.start()
        t.join()
        lock_held_in_listener.append(not res[0])

    proc.add_event_listener(thread_listener)

    # First frame at monotonic=1.0 (< 5.0) MUST NOT be throttled
    dets, events = proc.process_frame(b"frame1")
    assert len(dets) == 1 and len(events) == 1
    assert lock_held_in_listener == [False]

    # Second frame at monotonic=3.0 (< 1.0 + 5.0) IS throttled
    mono["t"] = 3.0
    dets2, events2 = proc.process_frame(b"frame2")
    assert len(dets2) == 1 and events2 == []

    # Accessing missing key on plain dict does not pollute _history with empty list
    assert 999 not in proc._history
