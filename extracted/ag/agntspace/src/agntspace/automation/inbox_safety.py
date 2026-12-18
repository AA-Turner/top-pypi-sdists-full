"""Owner grants and reversible scheduler operations. Caller holds the machine policy lock."""

from __future__ import annotations

import os
import secrets
import time
from pathlib import Path
from typing import TYPE_CHECKING

from agntspace.automation import file_inboxes as queue
from agntspace.automation import inbox_authority as authority
from agntspace.automation.inbox_authority import require, same_item, stamp
from agntspace.automation.inbox_journal import Journal
from agntspace.automation.inbox_references import reference_guard, reference_index, reference_scope

if TYPE_CHECKING:
    from agntspace.automation.inbox_setup import ManagedInboxes

INTERRUPTED = ("filing", "reversing")
OPEN = (*INTERRUPTED, "undo_pending")
TTL = 15 * 60
ACTIONS = ("confirm", "revoke", "undo", "cancel_undo", "reconcile", "finish")
ERRORS = (ValueError, TypeError, KeyError, OSError, AttributeError, RecursionError)


class GuardUnavailable(Exception):
    """The local operator must review the source, authority or receipt."""


def _safe_name(name):
    require(
        isinstance(name, str)
        and name.isprintable()
        and Path(name).name == name
        and not any(x in name for x in ("/", "\\", ":"))
        and name not in ("", ".", "..")
    )


def _label(channel, rule):
    if rule.cloud_inbox:
        return rule.cloud_inbox.title() + " / !Inbox"
    return channel.name.title() + " / " + rule.target.relative_to(channel.root).as_posix()


def _pending(state):
    return [m for m in state["moves"] if m["state"] in OPEN]


def _authority(channels):
    return queue._fingerprint(
        (channels, authority.folders(channels), authority.connections(channels))
    )


def review_binding(home, channels):
    """Only a review of this exact registration can authorize enabling it."""
    try:
        return (_authority(channels), reference_scope(home))
    except ERRORS:
        return None


def _baseline(owner, channels, activation, *, initialize=False):
    for channel in channels:
        if channel.name == "downloads" and channel.rules:
            queue._directory(channel.inbox)
            if initialize:
                queue._existing_downloads(
                    owner.path,
                    channel,
                    list(channel.inbox.iterdir()),
                    initialize=True,
                    activation=activation,
                )
            seen = queue._existing_downloads(
                owner.path, channel, [], initialize=False, activation=activation
            )
            require(seen is not None)
            return seen
    return set()


def _grant_token(active, seen):
    return queue._fingerprint((active["nonce"], seen, int(time.time() // TTL)))


def _nonce():
    return secrets.token_hex(32)


class Safety:
    """Construct only inside the shared lock. API actions never rename a document."""

    def __init__(self, owner: ManagedInboxes, *, create=False):
        self.owner = owner
        self.home = owner.path.parent
        self.store = Journal(self.home, create=create)
        self.state = self.store.load()
        self.active = self.state["active"]
        self.permits = self.state["permits"]
        self.moves = self.state["moves"]

    def commit(self):
        self.store.write(self.state)

    def unlocked(self):
        require(not _pending(self.state) and not any(m["state"] == "filed" for m in self.moves))

    def deactivate(self):
        self.unlocked()
        self.permits.clear()
        self.state["active"] = None
        self.commit()

    def enable(self, channels, version, reviewed):
        self.unlocked()
        proof = _authority(channels)
        refs = reference_scope(self.home)
        require(reviewed == (proof, refs))
        baseline = _baseline(self.owner, channels, version, initialize=True)
        require(reviewed == review_binding(self.home, channels))
        self.permits.clear()
        self.state["active"] = {
            "version": version,
            "authority": proof,
            "references": refs,
            "nonce": _nonce(),
            "baseline": queue._fingerprint(sorted(baseline)),
            "pause": None,
        }
        self.commit()

    def suspend(self, old_version, paused):
        if self.active and self.active["version"] == old_version:
            self.active["pause"] = paused
            self.active["nonce"] = _nonce()
            self.permits.clear()
            self.commit()

    def validate(self, channels, version, *, paused=False):
        active = self.active
        require(
            active
            and (
                active["pause"] == version
                if paused
                else active["pause"] is None and active["version"] == version
            )
        )
        require(active["authority"] == _authority(channels))
        if not paused:
            require(not self.owner.paused())
            existing = _baseline(self.owner, channels, version)
            require(active["baseline"] == queue._fingerprint(sorted(existing)))
            return existing
        require(not self.permits)
        return set()

    def _plan(self, observed, *, prepared=None):
        require(_pending(self.state) == ([] if prepared is None else [prepared]))
        automatic, channels, version = self.owner.policy()
        require(automatic and queue._fingerprint((channels, version)) == observed.policy)
        (ch,) = [c for c in channels if c.name == observed.channel]
        source, target = observed.source, observed.target
        _safe_name(source.name)
        require(source.parent == ch.inbox and source.name == target.name)
        (rule,) = queue._matches(ch, source)
        require(target.parent == rule.target and not os.path.lexists(target))
        require(
            self.active and reference_guard(self.home, source, target) == self.active["references"]
        )
        # A large link registry can take time to scan. Check the policy,
        # account and file again afterwards, including inside the rename lock.
        require(self.owner.policy() == (automatic, channels, version))
        existing = self.validate(channels, version)
        downloads = ch.name == "downloads"
        _, snap = queue._check_file(
            source, downloads=downloads, existing=existing if downloads else None
        )
        require(
            snap is not None
            and queue._observe(ch, source, target, snap, observed.policy, channels) == observed
        )
        return _label(ch, rule)

    def _permit(self, observed):
        key = queue._fingerprint(observed)
        permit = self.permits.get(key)
        if permit and 0 <= time.time() - permit["at"] < TTL:
            return permit
        return None

    def offers(self):
        scope, links = reference_index(self.home)
        require(scope == self.active["references"])

        def offer(observed):
            if not links.allows(observed.source, observed.target):
                return "held", None
            return self._offer(observed)

        return offer

    def _offer(self, observed):
        if _pending(self.state):
            return "recovery", None
        _safe_name(observed.source.name)
        if observed.channel != "downloads":
            return "ready", None
        grant = self._permit(observed)
        if grant:
            return "approved", grant["id"]
        return "confirmation", _grant_token(self.active, observed)

    def _download(self, token):
        automatic, channels, version = self.owner.policy()
        require(automatic)
        existing = self.validate(channels, version)
        (ch,) = [c for c in channels if c.name == "downloads"]
        for path in ch.inbox.iterdir():
            if queue._special(path):
                continue
            rules = queue._matches(ch, path)
            if len(rules) != 1:
                continue
            try:
                _, snap = queue._check_file(path, downloads=True, existing=existing)
                if snap is None:
                    continue
                target = rules[0].target / path.name
                observed = queue._observe(
                    ch, path, target, snap, queue._fingerprint((channels, version)), channels
                )
            except ERRORS:
                continue
            if secrets.compare_digest(_grant_token(self.active, observed), token):
                return observed
        raise ValueError("No current transfer offer")

    def _finish_token(self):
        require(self.active and self.active["pause"] and not _pending(self.state))
        tickets = [m["token"] for m in self.moves if m["state"] == "filed"]
        require(tickets)
        return queue._fingerprint((self.active["nonce"], self.active["pause"], tickets))

    def action(self, action, token):
        require(isinstance(token, str) and len(token) == 64 and token.isascii())
        if action == "finish":
            automatic, _, version = self.owner.policy()
            require(not automatic and self.active and self.active["pause"] == version)
            require(secrets.compare_digest(token, self._finish_token()))
            for m in self.moves:
                if m["state"] == "filed":
                    m["state"] = "kept"
                    m["token"] = _nonce()
        elif action == "confirm":
            observed = self._download(token)
            self._plan(observed)
            require(not self._permit(observed))
            before = stamp(observed.source)
            self._plan(observed)
            for k, permit in list(self.permits.items()):
                if not 0 <= time.time() - permit["at"] < TTL:
                    del self.permits[k]
            self.permits[queue._fingerprint(observed)] = {
                "id": _nonce(),
                "at": time.time(),
                "before": before,
            }
        elif action == "revoke":
            (key,) = [k for k, p in self.permits.items() if p["id"] == token]
            del self.permits[key]
            self.active["nonce"] = _nonce()
        else:
            (move,) = [m for m in self.moves if m["token"] == token]
            if action == "cancel_undo":
                require(move["state"] == "undo_pending")
                move["state"] = "filed"
            elif action == "undo":
                require(move["state"] == "filed" and not _pending(self.state))
                self._reverse_plan(move)
                move["state"] = "undo_pending"
                move["requested_ns"] = time.time_ns()
            elif action == "reconcile":
                require(move["state"] in INTERRUPTED)
                self._reconcile(move)
            else:
                raise ValueError("Unknown receipt action")
            move["token"] = _nonce()
        self.commit()

    def deliver(self, observed):
        if _pending(self.state):
            return "recovery"
        download = observed.channel == "downloads"
        permit = self._permit(observed)
        if download and not permit:
            return "confirmation"
        label = self._plan(observed)
        before = stamp(observed.source)
        if download:
            require(before == permit["before"])
            del self.permits[queue._fingerprint(observed)]
        parent = None
        for previous in reversed(self.moves):
            if previous["state"] == "filed" and previous["before"]["id"] == before["id"]:
                require(
                    previous["after"] == before
                    and previous["version"] == self.active["version"]
                    and previous["target"] == str(observed.source)
                )
                parent = previous["ticket"]
                break
        move = {
            "ticket": _nonce(),
            "token": _nonce(),
            "state": "filing",
            "started_ns": time.time_ns(),
            "channel": observed.channel,
            "name": observed.source.name,
            "destination": label,
            "version": self.active["version"],
            "authority": self.active["authority"],
            "references": self.active["references"],
            "source": str(observed.source),
            "target": str(observed.target),
            "before": before,
            "parent": parent,
            "approval": permit["id"] if download else None,
        }
        self.moves.append(move)
        self.commit()

        def verify():
            require(self.store.load() == self.state)
            require(not download or 0 <= time.time() - permit["at"] < TTL)
            self._plan(observed, prepared=move)
            require(
                not self.owner.paused() and (not download or 0 <= time.time() - permit["at"] < TTL)
            )

        authority.transfer(observed.source, observed.target, before, verify)
        self._complete(move, observed.source, observed.target, reverse=False)
        self.commit()
        return "filed"

    def _slots(self, move):
        automatic, channels, version = self.owner.policy()
        require(not automatic)
        self.validate(channels, version, paused=True)
        require(
            move["version"] == self.active["version"]
            and move["authority"] == self.active["authority"]
            and move["references"] == self.active["references"]
        )
        _safe_name(move["name"])
        (ch,) = [ch for ch in channels if ch.name == move["channel"]]
        source = ch.inbox / move["name"]
        (rule,) = queue._matches(ch, source)
        target = rule.target / source.name
        require(str(source) == move["source"] and str(target) == move["target"])
        require(reference_guard(self.home, source, target) == move["references"])
        require(self.owner.policy() == (automatic, channels, version))
        self.validate(channels, version, paused=True)
        return source, target

    def _reverse_plan(self, move, *, locked=False):
        source, target = self._slots(move)
        require(
            not any(
                m["parent"] == move["ticket"] and m["state"] not in ("cancelled", "reversed")
                for m in self.moves
            )
        )
        require(not os.path.lexists(source))
        if move["channel"] == "downloads":
            require(not any(os.path.lexists(str(source) + ext) for ext in queue._PARTIALS))
        require(queue._check_file(target)[0] == "ready")
        require(same_item(move["before"], move["after"]))
        if not locked:
            require(stamp(target) == move["after"])
        return source, target

    def _complete(self, move, source, target, *, reverse):
        present, absent = (source, target) if reverse else (target, source)
        require(not os.path.lexists(absent))
        current = stamp(present)
        require(same_item(move["before"], current))
        if reverse:
            move.update(state="reversed", restored=current, reversed_ns=time.time_ns())
            if move["parent"]:
                (parent,) = [m for m in self.moves if m["ticket"] == move["parent"]]
                require(parent["state"] == "filed" and parent["after"] == move["before"])
                parent["after"] = current
                parent["token"] = _nonce()
        else:
            move.update(state="filed", after=current, filed_ns=time.time_ns())

    def _reconcile(self, move):
        source, target = self._slots(move)
        reverse = move["state"] == "reversing"
        previous, following = (target, source) if reverse else (source, target)
        if os.path.lexists(previous):
            require(not os.path.lexists(following))
            require(stamp(previous) == move["after" if reverse else "before"])
            move["state"] = "filed" if reverse else "cancelled"
        else:
            self._complete(move, source, target, reverse=reverse)
        move["reconciled_ns"] = time.time_ns()

    def process_undo(self):
        pending = _pending(self.state)
        if not pending or pending[0]["state"] != "undo_pending" or self.owner.paused():
            return False
        (move,) = pending
        source, target = self._reverse_plan(move)
        move["state"] = "reversing"
        self.commit()

        def verify():
            require(not self.owner.paused() and self.store.load() == self.state)
            self._reverse_plan(move, locked=True)
            require(not self.owner.paused())

        authority.transfer(target, source, move["after"], verify)
        self._complete(move, source, target, reverse=True)
        self.commit()
        return True

    def display(self, version, automatic):
        pending = _pending(self.state)
        status = "ready" if automatic else "review"
        if pending:
            status = "pending" if pending[0]["state"] == "undo_pending" else "recovery"
        receipts = []
        parents = {m["parent"] for m in self.moves if m["state"] not in ("reversed", "cancelled")}
        for m in reversed(self.moves):
            if m["state"] in ("kept", "reversed", "cancelled") or m["ticket"] in parents:
                continue
            if not self.active or m["version"] != self.active["version"]:
                continue
            item = {k: m[k] for k in ("name", "destination", "channel", "token", "state")}
            if item["state"] in INTERRUPTED:
                item["state"] = "interrupted"
            receipts.append(item)
        response = {
            "version": version,
            "status": status,
            "receipt_total": len(receipts),
            "receipts": sorted(receipts, key=lambda r: r["state"] == "filed"),
        }
        if receipts and not pending and not automatic and self.active["pause"]:
            response["finish_token"] = self._finish_token()
        return response
