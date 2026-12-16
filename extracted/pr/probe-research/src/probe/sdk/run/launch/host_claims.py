"""HostClaimsMixin, Run's methods: claim this box for the open run: the run lock against
auto-update and the node-agent registration."""

from __future__ import annotations


def _global_rank() -> int | None:
    """This process's global rank when above 0, else None (fluent's reading)."""
    from ...fluent.attach import _nonzero_global_rank

    return _nonzero_global_rank()


#: Run locks a frozen home kept from being released: held until the process ends, so dropping the last reference
#: never closes their file on the closing thread (S6).
_unreleased_locks: list = []


def _remove_watch_entry(run_id: str) -> bool:
    """`registry.deregister`, imported where it runs: on the home's helper, never the closing thread (S6)."""
    from probe.sdk.run.watcher import registry

    return registry.deregister(run_id)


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

    def _register_with_node_agent(self) -> None:
        """Tell a watcher on this box which process owns this run.

        Fail-open and silent, and on by default (`PROBE_WATCHER=0` turns it
        off; then this costs one environment read). Nothing here may raise --
        this runs while a training job is starting.
        """
        try:
            from probe.sdk.run.watcher import registry, watcher as watch

            if not watch.enabled():
                return
            settings = getattr(self._client, "settings", None)
            registry.register(
                self.id,
                context=getattr(settings, "context", None),
                base_url=getattr(settings, "base_url", None),
                writer=self._writer_record(),
            )
            # Every owner tries; the lease makes all but one a no-op. No run
            # can know whether it is the first on this machine, and asking the
            # server would be a round trip in the run's start path.
            from probe.sdk.run.watcher import lease as spawn

            spawn.maybe_spawn()
        except Exception:  # noqa: BLE001 -- bookkeeping never touches the run
            pass

    def _deregister_with_node_agent(self) -> None:
        """The run closed itself, so its absence needs no explaining. Off this thread within its bound: an entry a
        home that stopped answering skipped stays, and the watcher may note this process gone once it exits."""
        try:
            from probe.sdk.delivery.sink import get_state_folder, run_on_home

            run_on_home(lambda: _remove_watch_entry(self.id), False, get_state_folder())
        except Exception:  # noqa: BLE001
            pass
