"""HostClaimsMixin, Run's methods: claim this box for the open run: the run lock against
auto-update and the machine-agent registration."""

from __future__ import annotations


def _global_rank() -> int | None:
    """This process's global rank when above 0, else None (fluent's reading)."""
    from ...fluent.attach import _nonzero_global_rank

    return _nonzero_global_rank()


#: Run locks a frozen home kept from being released: held until the process ends, so dropping the last reference
#: never closes their file on the closing thread (S6).
_unreleased_locks: list = []


#: How long a close waits for its queue's append lock to drop the key kept for the watcher. A drain holding the lock
#: drops it at its end.
_KEY_LOCK_WAIT_SECONDS = 0.2


def _remove_watch_entry(run_id: str, queue_dir: str | None) -> bool:
    """`registry.deregister`, imported where it runs: on the home's helper, never the closing thread (S6). The key of the
    run's own queue goes with it, unless a write of the queue still waits."""
    from probe.sdk.delivery.outbox.kept_key import KeptKey
    from probe.sdk.run.watcher import registry

    is_removed = registry.deregister(run_id)
    kept = KeptKey.find(queue_dir) if queue_dir else None
    if kept is not None:
        kept.clear_if_empty(lock_timeout=_KEY_LOCK_WAIT_SECONDS)
    return is_removed


class HostClaimsMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    def _hold_run_lock(self, *, process_bound: bool) -> None:
        """Claim this box against an auto-update while the run is open.

        Two tiers, and which one applies is decided by whether a process of ours
        outlives this call. A process-bound run takes an flock the kernel
        releases on death -- including SIGKILL and OOM-kill -- so a crashed run
        can never wedge auto-update. A detached run has nothing alive to hold
        anything, so it gets a lease that its own subsequent writes renew.

        Never raises and never blocks. Failing to take the lock leaves the run
        unprotected, which is bad; failing to START the run because the lock
        could not be taken would be worse.
        """
        try:
            from probe.foundation.durable import run_lock
        except Exception:  # noqa: BLE001 -- SDK must not hard-depend on the CLI package
            return
        try:
            if process_bound:
                self._run_lock = run_lock.acquire(self.id)
            else:
                run_lock.touch_lease(self.id, answered_epoch=getattr(self, "write_epoch", None))
                self._run_lock_leased = True
        except Exception:  # noqa: BLE001 -- see docstring
            pass

    def _release_run_lock(self) -> None:
        """Drop the claim. Idempotent, never raises. Off this thread within its bound (`sink.run_on_home`): a lock
        left behind by a home that stopped answering ends with this process (its flock), or goes stale (a lease)."""
        try:
            lock, self._run_lock = self._run_lock, None
            is_leased, self._run_lock_leased = self._run_lock_leased, False
            if lock is None and not is_leased:
                return
            from probe.foundation.durable import run_lock
            from probe.sdk.delivery.sink import run_on_home

            released: list[bool] = []

            def release() -> None:
                if lock is not None:
                    lock.release()
                if is_leased:
                    run_lock.clear_lease(self.id)
                released.append(True)

            run_on_home(release, None, run_lock.runs_dir().parent)
            if lock is not None and not released:
                # Never closed here: closing an flock'd file on a frozen NFS home waits on its server.
                _unreleased_locks.append(lock)
        except Exception:  # noqa: BLE001
            pass

    def _register_with_machine_agent(self) -> None:
        """Tell a watcher on this box which process owns this run.

        Fail-open and silent, and on by default (`PROBE_WATCHER=0` turns it
        off; then this costs one environment read). Nothing here may raise --
        this runs while a training job is starting.
        """
        try:
            from probe.sdk.delivery.outbox.kept_key import find_key_to_keep
            from probe.sdk.run.watcher import registry, watcher as watch

            if not watch.enabled():
                return
            settings = getattr(self._client, "settings", None)
            # The watcher may have no login here, and sends its report with the run's own key (`WatchClaims`).
            found = find_key_to_keep(self._client.journal, settings)
            path = registry.register(
                self.id,
                context=getattr(settings, "context", None),
                base_url=getattr(settings, "base_url", None),
                writer=self._writer_record(),
                queue_dir=found[0].folder if found else None,
            )
            if found and path is not None:
                kept, env = found
                kept.keep_while_watched(env, path)
            # Every owner tries; the lease makes all but one a no-op. No run
            # can know whether it is the first on this machine, and asking the
            # server would be a round trip in the run's start path.
            from probe.sdk.run.watcher import lease as spawn

            spawn.maybe_spawn()
        except Exception:  # noqa: BLE001 -- bookkeeping never touches the run
            pass

    def _end_watch(self) -> None:
        """Once this close's outputs are swept and queued, and sent where this process sends them itself: killed before
        that, a job whose log helper died with it has only the watcher to say so."""
        capture = self._capture
        is_sending = getattr(capture, "is_record_kept", False) and not getattr(capture, "is_left_to_outbox", False)
        if capture is not None and not is_sending:
            self._deregister_with_machine_agent()

    def _deregister_with_machine_agent(self) -> None:
        """The run closed itself, so its absence needs no explaining. Off this thread within its bound: an entry a
        home that stopped answering skipped stays, and the watcher may note this process gone once it exits."""
        try:
            from probe.sdk.delivery.sink import get_state_folder, run_on_home

            queue_dir = str(getattr(getattr(self._client, "journal", None), "dir", "") or "") or None
            run_on_home(lambda: _remove_watch_entry(self.id, queue_dir), False, get_state_folder())
        except Exception:  # noqa: BLE001
            pass
