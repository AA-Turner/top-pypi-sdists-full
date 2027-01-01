import threading

from cosmosforge.server.execution import consumer


def test_growing_consumers_keeps_active_work_and_drain_stops_growth(monkeypatch):
    started = []
    condition = threading.Condition()
    def work(stop, lock):
        with condition:
            started.append(threading.get_ident())
            condition.notify_all()
        stop.wait()
    monkeypatch.setattr(consumer, '_worker', work)
    worker = consumer.Worker()
    try:
        worker.grow(1)
        original = worker.threads[0]
        worker.grow(4)
        with condition:
            assert condition.wait_for(lambda: len(started) == 4, timeout=3)
        worker.grow(1)
        assert len(worker.threads) == 4
        assert original.is_alive()
        worker.stop.set()
        worker.grow(8)
        assert len(worker.threads) == 4
    finally:
        worker.stop.set()
        worker.wait()
    assert not any(thread.is_alive() for thread in worker.threads)
