import asyncio
import threading
import warnings

from cli.richlog import DailyLogWriter


def test_daily_log_writer_write_returns_length_and_reopens_after_close(tmp_path):
    writer = DailyLogWriter(logs_dir=tmp_path)
    assert writer.write("") == 0
    written = writer.write("hello\nworld")
    assert written == len("hello\nworld")

    writer.close()
    assert writer._current_fp is None
    assert writer._last_date is None

    # Writing again after close must reopen cleanly
    assert writer.write("after-close") == len("after-close")
    writer.close()

    log_files = list(tmp_path.glob("*.log"))
    assert len(log_files) == 1
    content = log_files[0].read_text(encoding="utf-8")
    assert "hello" in content
    assert "world" in content
    assert "after-close" in content


def test_daily_log_writer_reopens_if_fp_closed_externally(tmp_path):
    writer = DailyLogWriter(logs_dir=tmp_path)
    writer.write("first")
    assert writer._current_fp is not None
    writer._current_fp.close()

    # Must detect closed fp and reopen without raising
    writer.write("second")
    writer.close()

    log_file = next(tmp_path.glob("*.log"))
    content = log_file.read_text(encoding="utf-8")
    assert "first" in content
    assert "second" in content


def test_daily_log_writer_ui_write_outside_lock_no_deadlock(tmp_path):
    def reentrant_ui(line: str) -> None:
        # Calling flush/write from ui_write must not deadlock
        writer.flush()

    writer = DailyLogWriter(logs_dir=tmp_path, ui_write=reentrant_ui)
    assert writer.write("reentrant") == len("reentrant")
    writer.close()


def test_daily_log_writer_thread_safety(tmp_path):
    seen: list[str] = []
    seen_lock = threading.Lock()

    def ui_write(line: str) -> None:
        with seen_lock:
            seen.append(line)

    writer = DailyLogWriter(logs_dir=tmp_path, ui_write=ui_write)
    errors: list[BaseException] = []

    def worker(idx: int) -> None:
        try:
            for i in range(25):
                writer.write(f"worker-{idx}-msg-{i}")
                writer.flush()
        except BaseException as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(t,)) for t in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    writer.close()
    assert not errors
    assert len(seen) == 100


def test_daily_log_writer_async_ui_write_and_future_handling(tmp_path):
    received: list[str] = []

    async def async_ui(line: str) -> None:
        await asyncio.sleep(0)
        received.append(line)

    # Without running loop
    writer = DailyLogWriter(logs_dir=tmp_path, ui_write=async_ui)
    writer.write("no-loop-line")
    writer.close()
    assert "no-loop-line" in received

    # With running loop + Future return (must not pass Future to create_task/run)
    async def run_in_loop() -> None:
        loop = asyncio.get_running_loop()

        def future_ui(_line: str):
            fut = loop.create_future()
            fut.set_result(None)
            return fut

        writer2 = DailyLogWriter(logs_dir=tmp_path, ui_write=async_ui)
        writer2.write("in-loop-line")
        await asyncio.sleep(0.05)
        writer2.close()

        writer3 = DailyLogWriter(logs_dir=tmp_path, ui_write=future_ui)
        writer3.write("future-line")
        writer3.close()

    asyncio.run(run_in_loop())
    assert "in-loop-line" in received


def test_daily_log_writer_closes_coroutine_on_error(tmp_path, monkeypatch):
    async def async_ui(line: str) -> None:
        await asyncio.sleep(0)

    def boom(_coro):
        raise RuntimeError("loop failure")

    monkeypatch.setattr(asyncio, "run", boom)

    writer = DailyLogWriter(logs_dir=tmp_path, ui_write=async_ui)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", RuntimeWarning)
        writer.write("err-line")
    writer.close()

    unawaited = [w for w in caught if "was never awaited" in str(w.message)]
    assert unawaited == []
