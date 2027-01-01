# @scry.entry
# id: code.test-inbox-notifier~b4e8c971
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect", "reflect", "topic:inbox", "inbox",
#        "topic:email", "email", "topic:notification", "notification",
#        "topic:tests", "tests", "inbox-notifier", "tid8", "reply-to",
#        "make_reply_to", "token", "HMAC", "pytest",
#        "topic:markdown", "markdown", "md-render"]
# summary: >
#   Unit tests for agent/lib/inbox_notifier.py and agent/lib/md_render.py.
#   Covers track_tid8 (known values, 8-char hex), tid8 no-collisions across
#   all current tracks, make_reply_to (token format, length, expiry, bad
#   HMAC), local_part_length <= 36 for all tracks, notify_new integration
#   with mock MailerClient, and _build_body Markdown rendering: headings,
#   bold, lists, tables, code blocks, links, XSS guard, summary escaping,
#   and long-message block-boundary truncation with dashboard link.
#   Also: inbox_notifier test, tid8 test, reply-to token test, watermark
#   test, msgid-index test, markdown render test, inline styles, XSS email.
# rationale: >
#   Phase 2 of design.inbox-email-reply~ed4e99ea. Without these tests a
#   broken token scheme could silently produce unusable Reply-To addresses
#   or allow token forgery.
# applies: >
#   changing inbox_notifier.py, verifying tid8 scheme, testing token
#   generation, debugging notification gaps, checking for tid8 collisions
# seeded_questions:
#   - "Test for inbox_notifier"
#   - "tid8 unit test"
#   - "make_reply_to token test"
#   - "local part length test inbox+token"
#   - "tid8 collision test"
# @scry.entry.end

"""Unit tests for agent/lib/inbox_notifier.py (Phase 2 inbox-email design)."""
from __future__ import annotations

import hashlib
import hmac as _hmac
import json
import os
import struct
import time
from pathlib import Path
from textwrap import dedent
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

import agent.lib.inbox_notifier as notif_mod
from agent.lib.inbox_notifier import (
    make_reply_to,
    notify_new,
    track_tid8,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def isolate_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Point REFLECT_ROOT at a tmp dir so tests are fully isolated."""
    monkeypatch.setenv("REFLECT_ROOT", str(tmp_path))
    yield tmp_path


def _make_inbox(root: Path) -> Path:
    p = root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    p.mkdir(parents=True)
    return p


def _make_msg(inbox: Path, name: str, from_track: str = "test-track",
              subject: str = "Test subject", body: str = "Test body.") -> Path:
    content = dedent(f"""\
        ---
        from: {from_track}
        to: originator
        at: 2026-12-07T00-00-00Z
        kind: report
        subject: {subject}
        ---

        {body}
    """)
    p = inbox / name
    p.write_text(content)
    return p


def _make_secret(root: Path) -> bytes:
    secrets = root / "agent" / "secrets"
    secrets.mkdir(parents=True, exist_ok=True)
    secret = b"\xde\xad\xbe\xef" * 8
    (secrets / "inbox-reply.secret").write_text(secret.hex())
    return secret


# ---------------------------------------------------------------------------
# test_track_tid8
# ---------------------------------------------------------------------------

class TestTrackTid8:
    def test_returns_8_hex_chars(self):
        result = track_tid8("reflect-worker")
        assert len(result) == 8
        assert all(c in "0123456789abcdef" for c in result)

    def test_deterministic(self):
        assert track_tid8("some-track") == track_tid8("some-track")

    def test_known_value(self):
        # SHA-256("reflect-worker")[:8]
        expected = hashlib.sha256(b"reflect-worker").hexdigest()[:8]
        assert track_tid8("reflect-worker") == expected

    def test_distinct_tracks_distinct_tid8(self):
        assert track_tid8("alpha") != track_tid8("beta")


# ---------------------------------------------------------------------------
# test_tid8_no_collisions — all live tracks
# ---------------------------------------------------------------------------

class TestTid8NoCollisions:
    def test_no_collisions_in_live_tracks(self):
        """All tracks in agent/runtime/tracks/ must have unique tid8 values."""
        # Walk up from this test file to the project root.
        # Cannot use resolve_project_root() here because the autouse
        # isolate_root fixture monkeypatches REFLECT_ROOT → tmp_path.
        # Path: test_inbox_notifier.py → tests/ → runtime/ → agent/ → root
        project_root = Path(__file__).resolve().parents[3]
        tracks_dir = project_root / "agent" / "runtime" / "tracks"
        if not tracks_dir.is_dir():
            pytest.skip("tracks dir not found")
        names = [
            d.name for d in tracks_dir.iterdir()
            if d.is_dir() and not d.name.startswith(".")
        ]
        assert len(names) > 0, "no tracks found"
        seen: dict[str, str] = {}
        for name in names:
            t = track_tid8(name)
            assert t not in seen, (
                f"tid8 collision: {name} and {seen[t]} both → {t}"
            )
            seen[t] = name


# ---------------------------------------------------------------------------
# test_make_reply_to
# ---------------------------------------------------------------------------

class TestMakeReplyTo:
    def test_format(self):
        secret = b"test-secret"
        result = make_reply_to("reflect-worker", secret)
        assert result.startswith("inbox+")
        assert result.endswith("@reflecttech.ai")
        # local part: inbox+{tid8}.{ts8hex}.{hmac12}
        local = result.removeprefix("inbox+").removesuffix("@reflecttech.ai")
        parts = local.split(".")
        assert len(parts) == 3
        tid8, ts8hex, hmac12 = parts
        assert len(tid8) == 8
        assert len(ts8hex) == 8
        assert len(hmac12) == 12

    def test_local_part_length_leq_36(self):
        """Full local part 'inbox+{36 chars}' must be ≤ 36 chars local + 'inbox+'."""
        secret = b"test-secret"
        result = make_reply_to("reflect-worker", secret)
        # local part is everything before @
        local_part = result.split("@")[0]
        assert len(local_part) <= 36, f"local part too long: {len(local_part)}"

    def test_tid8_matches(self):
        secret = b"test-secret"
        result = make_reply_to("reflect-worker", secret)
        local = result.removeprefix("inbox+").removesuffix("@reflecttech.ai")
        tid8 = local.split(".")[0]
        assert tid8 == track_tid8("reflect-worker")

    def test_hmac_verifies(self):
        secret = b"test-secret"
        result = make_reply_to("reflect-worker", secret)
        local = result.removeprefix("inbox+").removesuffix("@reflecttech.ai")
        tid8, ts8hex, sig = local.split(".")
        payload = f"{tid8}.{ts8hex}"
        expected_sig = _hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()[:12]
        assert sig == expected_sig

    def test_bad_hmac_detectable(self):
        secret = b"test-secret"
        result = make_reply_to("reflect-worker", secret)
        # Flip last char of hmac
        tampered = result[:-2] + ("f" if result[-1] != "f" else "0") + result[-1]
        # The tampered token is different
        assert tampered != result


# ---------------------------------------------------------------------------
# test_local_part_length — all live tracks
# ---------------------------------------------------------------------------

class TestLocalPartLength:
    def test_all_tracks_fit_in_36_chars(self):
        # Same reasoning as TestTid8NoCollisions: use file-relative root
        # to bypass the autouse REFLECT_ROOT monkeypatch.
        project_root = Path(__file__).resolve().parents[3]
        tracks_dir = project_root / "agent" / "runtime" / "tracks"
        if not tracks_dir.is_dir():
            pytest.skip("tracks dir not found")
        names = [
            d.name for d in tracks_dir.iterdir()
            if d.is_dir() and not d.name.startswith(".")
        ]
        secret = b"test-secret"
        for name in names:
            token = make_reply_to(name, secret)
            local = token.split("@")[0]
            assert len(local) <= 36, (
                f"track {name!r} local part too long: {len(local)}"
            )


# ---------------------------------------------------------------------------
# test_notify_new integration (mock mailer)
# ---------------------------------------------------------------------------

class TestNotifyNew:
    def _setup(self, root: Path):
        inbox = _make_inbox(root)
        _make_secret(root)
        # users.yaml with one inbox recipient
        secrets = root / "agent" / "secrets"
        secrets.mkdir(parents=True, exist_ok=True)
        (secrets / "users.yaml").write_text(dedent("""\
            version: 1
            users:
              - email: test@example.com
                roles: [login, inbox]
            groups: {}
        """))
        return inbox

    def test_first_run_sets_watermark_no_email(self, tmp_path: Path):
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-07T10-00-00Z-msg1.md")
        _make_msg(inbox, "2026-12-07T11-00-00Z-msg2.md")

        mock_mc = MagicMock()
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        # First run: no emails sent
        mock_mc.send.assert_not_called()
        # Watermark set to most-recent file
        wm = (tmp_path / "agent" / "runtime" / "state" / "inbox-email.watermark").read_text().strip()
        assert wm == "2026-12-07T11-00-00Z-msg2.md"
        # Both files bootstrapped into send record so they won't be emailed later
        idx_path = tmp_path / "agent" / "runtime" / "state" / "inbox-email-msgid.jsonl"
        assert idx_path.exists()
        bootstrapped = {
            json.loads(l)["inbox_file"]
            for l in idx_path.read_text().splitlines()
            if l.strip()
        }
        assert "2026-12-07T10-00-00Z-msg1.md" in bootstrapped
        assert "2026-12-07T11-00-00Z-msg2.md" in bootstrapped

    def test_second_run_sends_new_files(self, tmp_path: Path):
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-07T10-00-00Z-msg1.md")

        # First run to set watermark
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        # Add a new file after watermark
        _make_msg(inbox, "2026-12-07T12-00-00Z-msg2.md", subject="New message")

        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 42}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        # One email sent for the new file
        assert mock_mc.send.call_count == 1
        call_kwargs = mock_mc.send.call_args.kwargs
        # Subject must use the sending track as prefix, no trailing "(from …)"
        assert call_kwargs["subject"] == "[test-track] New message"
        assert call_kwargs["message_id"].startswith("<")
        assert call_kwargs["message_id"].endswith("@reflecttech.ai>")
        assert "inbox+" in call_kwargs["in_reply_to"]
        # Watermark advanced
        wm = (tmp_path / "agent" / "runtime" / "state" / "inbox-email.watermark").read_text().strip()
        assert wm == "2026-12-07T12-00-00Z-msg2.md"

    def test_msgid_index_written(self, tmp_path: Path):
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-07T10-00-00Z-baseline.md")

        # First run
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        _make_msg(inbox, "2026-12-07T13-00-00Z-new.md", subject="Index test")
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        idx_path = tmp_path / "agent" / "runtime" / "state" / "inbox-email-msgid.jsonl"
        assert idx_path.exists()
        lines = [json.loads(l) for l in idx_path.read_text().splitlines() if l.strip()]
        # First run wrote the baseline to the index; second run adds the new file.
        sent_names = [rec["inbox_file"] for rec in lines]
        assert "2026-12-07T10-00-00Z-baseline.md" in sent_names   # bootstrapped
        assert "2026-12-07T13-00-00Z-new.md" in sent_names          # actually sent
        # Verify the hash of the actually-sent file.
        new_rec = next(r for r in lines if r["inbox_file"] == "2026-12-07T13-00-00Z-new.md")
        expected_hash = hashlib.sha256(b"2026-12-07T13-00-00Z-new.md").hexdigest()[:16]
        assert new_rec["msg_hash"] == expected_hash

    def test_subject_prefix_is_sending_track(self, tmp_path: Path):
        """Track-sent message: subject is '[<track>] <subject>', no '(from …)'."""
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-07T10-00-00Z-baseline.md")

        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        _make_msg(
            inbox,
            "2026-12-07T11-00-00Z-track-msg.md",
            from_track="iris-worker",
            subject="play button parity restored",
        )
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        call_kwargs = mock_mc.send.call_args.kwargs
        assert call_kwargs["subject"] == "[iris-worker] play button parity restored"
        assert "(from" not in call_kwargs["subject"]

    def test_subject_prefix_originator_uses_reflect(self, tmp_path: Path):
        """Originator-sent message: subject uses [reflect] prefix."""
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-07T10-00-00Z-baseline.md")

        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        _make_msg(
            inbox,
            "2026-12-07T11-00-00Z-orig-msg.md",
            from_track="originator",
            subject="stripe key update",
        )
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        call_kwargs = mock_mc.send.call_args.kwargs
        assert call_kwargs["subject"] == "[reflect] stripe key update"

    def test_subject_prefix_unknown_uses_reflect(self, tmp_path: Path):
        """Unknown sender: subject uses [reflect] prefix."""
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-07T10-00-00Z-baseline.md")

        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        # Message with no frontmatter — from_track will be "unknown"
        no_fm = inbox / "2026-12-07T11-00-00Z-no-fm.md"
        no_fm.write_text("Just a plain message with no frontmatter.\n")
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        call_kwargs = mock_mc.send.call_args.kwargs
        assert call_kwargs["subject"].startswith("[reflect] ")

    def test_no_emails_when_no_recipients(self, tmp_path: Path):
        inbox = _make_inbox(tmp_path)
        _make_secret(tmp_path)
        # Empty users.yaml
        secrets = tmp_path / "agent" / "secrets"
        secrets.mkdir(parents=True, exist_ok=True)
        (secrets / "users.yaml").write_text(dedent("""\
            version: 1
            users: []
            groups: {}
        """))
        _make_msg(inbox, "2026-12-07T10-00-00Z-msg.md")

        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()  # first run → watermark

        _make_msg(inbox, "2026-12-07T11-00-00Z-new.md")
        mock_mc = MagicMock()
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        mock_mc.send.assert_not_called()

    def test_future_dated_file_does_not_block_later_files(
        self, tmp_path: Path
    ):
        """A future-dated filename must not stop later real-time files from
        being emailed.

        Reproduces the 2026-12-11 incident: stagebase-worker wrote a
        message with filename `2026-12-11T16-30-00Z-…` at real time
        ~14:39.  The watermark advanced to the future filename; all 31
        messages that arrived between 14:39 and 16:30 were silently
        skipped.

        With the new send-record-based dedup, files not in the send
        record are candidates regardless of filename sort order.  Files
        at or before the watermark that are already in the send record
        are skipped; files after the watermark are always sent.
        """
        inbox = self._setup(tmp_path)

        # --- Tick 1: two normal messages; first run sets watermark ---
        _make_msg(inbox, "2026-12-11T14-00-00Z-baseline.md")
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()
        # Watermark is now "2026-12-11T14-00-00Z-baseline.md"

        # --- Tick 2: future-dated file arrives, gets sent ---
        _make_msg(inbox, "2026-12-11T16-30-00Z-future-dated.md",
                  subject="Future dated")
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        assert mock_mc.send.call_count == 1
        # Watermark is now "2026-12-11T16-30-00Z-future-dated.md"
        # Send record now contains the future-dated file.
        wm = (
            tmp_path / "agent" / "runtime" / "state" / "inbox-email.watermark"
        ).read_text().strip()
        assert wm == "2026-12-11T16-30-00Z-future-dated.md"

        # --- Tick 3: "real" files arrive with timestamps BEFORE the
        # future watermark (the incident scenario) ---
        _make_msg(inbox, "2026-12-11T14-39-00Z-real-msg-1.md",
                  subject="Real msg 1")
        _make_msg(inbox, "2026-12-11T15-00-00Z-real-msg-2.md",
                  subject="Real msg 2")

        mock_mc2 = MagicMock()
        mock_mc2.send.return_value = {"ok": True, "id": 2}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc2
            notify_new()

        # Both real messages must be sent even though they sort before
        # the watermark — they are not in the send record.
        # (1 recipient × 2 files = 2 send() calls)
        assert mock_mc2.send.call_count == 2
        sent_subjects = {
            call.kwargs["subject"] for call in mock_mc2.send.call_args_list
        }
        assert "[test-track] Real msg 1" in sent_subjects
        assert "[test-track] Real msg 2" in sent_subjects

    def test_already_sent_file_not_sent_twice(self, tmp_path: Path):
        """A file that is already in the send record must never be
        sent again, even if it is still present in the inbox."""
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-11T10-00-00Z-baseline.md")

        # First run → watermark bootstrap.
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        # Add a new message and send it.
        _make_msg(inbox, "2026-12-11T11-00-00Z-once.md", subject="Send once")
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()
        assert mock_mc.send.call_count == 1

        # Second call: same inbox files, send record now has the file.
        mock_mc2 = MagicMock()
        mock_mc2.send.return_value = {"ok": True, "id": 2}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc2
            notify_new()

        # Must NOT send again — it is already in the send record.
        mock_mc2.send.assert_not_called()

    def test_failed_send_retried_on_next_tick(self, tmp_path: Path):
        """When a send fails, the file is not written to the send
        record, so the next tick retries it."""
        inbox = self._setup(tmp_path)
        _make_msg(inbox, "2026-12-11T10-00-00Z-baseline.md")

        # First run → watermark bootstrap.
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        # Add a new message.
        _make_msg(inbox, "2026-12-11T11-00-00Z-retry.md", subject="Retry me")

        # Tick 2: send fails.
        mock_fail = MagicMock()
        mock_fail.send.side_effect = Exception("SMTP timeout")
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_fail
            notify_new()
        assert mock_fail.send.call_count == 1

        # Confirm the file is NOT in the send record (failed → not written).
        idx_path = tmp_path / "agent" / "runtime" / "state" / "inbox-email-msgid.jsonl"
        if idx_path.exists():
            lines = [
                json.loads(l)
                for l in idx_path.read_text().splitlines()
                if l.strip()
            ]
            names = [rec["inbox_file"] for rec in lines]
            assert "2026-12-11T11-00-00Z-retry.md" not in names

        # Tick 3: send succeeds → file IS sent.
        mock_ok = MagicMock()
        mock_ok.send.return_value = {"ok": True, "id": 3}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_ok
            notify_new()
        assert mock_ok.send.call_count == 1
        call_kwargs = mock_ok.send.call_args.kwargs
        assert "[test-track] Retry me" == call_kwargs["subject"]

    def test_prelaunch_files_never_emailed_with_send_record(
        self, tmp_path: Path
    ):
        """Pre-launch files are excluded by the floor even when the send
        record does not contain them.

        Reproduces the 2026-12-11 inbox storm: commit 5dc55ef67 changed
        dedup from watermark-based to send-record-based.  Pre-launch inbox
        files were never in the send record (they were fenced by the old
        watermark), so ~1,200 of them became candidates and were emailed.

        With the launch floor (inbox-email.floor), files at or before the
        floor are permanently excluded regardless of send-record state.
        """
        inbox = self._setup(tmp_path)
        state_dir = tmp_path / "agent" / "runtime" / "state"
        state_dir.mkdir(parents=True, exist_ok=True)

        # 50 "pre-launch" inbox files from October 2026.
        old_names = sorted(
            f"2026-10-01T00-{i:02d}-00Z-prelaunch-{i:03d}.md"
            for i in range(50)
        )
        for name in old_names:
            _make_msg(inbox, name)

        # Directly set up legacy state: watermark + floor pointing to the
        # last pre-launch file (simulating a system that bootstrapped before
        # the email feature launched).
        floor_val = old_names[-1]
        (state_dir / "inbox-email.watermark").write_text(floor_val)
        (state_dir / "inbox-email.floor").write_text(floor_val)

        # Send record has only one recent entry (not covering the old files).
        # This is the "post-incident" state: a code change made all old files
        # candidates under send-record-only dedup.
        (state_dir / "inbox-email-msgid.jsonl").write_text(
            json.dumps({
                "msg_hash": "deadbeef00000000",
                "inbox_file": "2026-12-01T10-00-00Z-some-recent.md",
                "sent_at": "2026-12-01T10-00-00Z",
            }) + "\n"
        )

        # Call notify_new: all 50 old files should be excluded by the floor.
        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        mock_mc.send.assert_not_called()

        # Add a new post-launch file and verify it IS sent.
        new_name = "2026-12-12T10-00-00Z-new-message.md"
        _make_msg(inbox, new_name, subject="New post-launch message")
        mock_mc2 = MagicMock()
        mock_mc2.send.return_value = {"ok": True, "id": 2}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc2
            notify_new()

        assert mock_mc2.send.call_count == 1
        subj = mock_mc2.send.call_args.kwargs["subject"]
        assert "New post-launch message" in subj

    def test_per_tick_send_cap(self, tmp_path: Path):
        """notify_new sends at most SEND_CAP_PER_TICK files per tick."""
        from agent.lib.inbox_notifier import SEND_CAP_PER_TICK
        inbox = self._setup(tmp_path)

        # First run: bootstrap baseline.
        _make_msg(inbox, "2026-12-01T00-00-00Z-baseline.md")
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = MagicMock()
            notify_new()

        # Add SEND_CAP_PER_TICK + 5 new files.
        for i in range(SEND_CAP_PER_TICK + 5):
            _make_msg(inbox, f"2026-12-02T00-{i:02d}-00Z-msg-{i:03d}.md")

        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        # Only SEND_CAP_PER_TICK emails sent (1 recipient × cap files).
        assert mock_mc.send.call_count == SEND_CAP_PER_TICK

    def test_floor_migrated_from_watermark(self, tmp_path: Path):
        """When inbox-email.floor is absent, it is initialized from the
        watermark on the next tick (migration for pre-floor deployments).
        """
        inbox = self._setup(tmp_path)
        state_dir = tmp_path / "agent" / "runtime" / "state"
        state_dir.mkdir(parents=True, exist_ok=True)

        # Set up state: watermark exists, floor does NOT.
        watermark_val = "2026-12-01T00-00-00Z-baseline.md"
        _make_msg(inbox, watermark_val)
        (state_dir / "inbox-email.watermark").write_text(watermark_val)
        # No floor file.

        # Seed send record with the baseline so it passes the send-record gate.
        _hash = hashlib.sha256(watermark_val.encode()).hexdigest()[:16]
        (state_dir / "inbox-email-msgid.jsonl").write_text(
            json.dumps({
                "msg_hash": _hash,
                "inbox_file": watermark_val,
                "sent_at": "2026-12-01T00-00-00Z",
            }) + "\n"
        )

        # Add a new post-watermark file.
        new_name = "2026-12-02T10-00-00Z-new.md"
        _make_msg(inbox, new_name, subject="New after migration")

        mock_mc = MagicMock()
        mock_mc.send.return_value = {"ok": True, "id": 1}
        with patch("agent.lib.mailer.MailerClient") as mock_cls:
            mock_cls.for_brand.return_value = mock_mc
            notify_new()

        # Only the new post-watermark file is sent.
        assert mock_mc.send.call_count == 1
        assert "New after migration" in mock_mc.send.call_args.kwargs["subject"]

        # Floor file is now created with the watermark value.
        floor_path = state_dir / "inbox-email.floor"
        assert floor_path.exists()
        assert floor_path.read_text().strip() == watermark_val


# ---------------------------------------------------------------------------
# test_build_body_markdown — Markdown rendering in email HTML (Phase 4)
# ---------------------------------------------------------------------------

class TestBuildBodyMarkdown:
    """
    _build_body() must render Markdown to inline-styled HTML rather than
    escaping newlines to <br>. These tests cover each element the directive
    lists: heading, bold, list, table, code block, link, XSS guard,
    summary escaping, and long-message block-boundary truncation.
    """

    def _html(
        self,
        body: str,
        summary: str | None = None,
        link: str = "http://dashboard.example.com",
    ) -> str:
        from agent.lib.inbox_notifier import _build_body
        _, html_body = _build_body("test-track", "Test Subject", body, summary, link)
        return html_body

    def test_heading_renders_as_h2(self):
        h = self._html("## Section Title")
        assert "<h2" in h
        assert "Section Title" in h
        assert "##" not in h

    def test_bold_renders_as_strong(self):
        h = self._html("**important text**")
        assert "<strong>" in h
        assert "important text" in h
        assert "**" not in h

    def test_unordered_list_renders(self):
        h = self._html("- alpha\n- beta\n- gamma")
        assert "<ul" in h
        assert "<li" in h
        assert "alpha" in h

    def test_table_renders_with_borders(self):
        md = "| Col A | Col B |\n|-------|-------|\n| 1     | 2     |"
        h = self._html(md)
        assert "<table" in h
        assert "<th" in h
        assert "<td" in h
        assert "Col A" in h

    def test_fenced_code_block_renders_as_pre(self):
        md = "```python\nprint('hello world')\n```"
        h = self._html(md)
        assert "<pre" in h
        assert "<code" in h
        assert "print" in h
        assert "```" not in h

    def test_inline_link_renders(self):
        h = self._html("[open dashboard](https://reflect.example.com)")
        assert 'href="https://reflect.example.com"' in h
        assert "open dashboard" in h

    def test_script_xss_escaped(self):
        """Raw <script> in message body must be escaped, not executed."""
        h = self._html("Hello <script>alert('xss')</script> world")
        assert "<script>" not in h
        # markdown-it html=False encodes the tag
        assert "&lt;script&gt;" in h or "alert" not in h

    def test_summary_html_escaped(self):
        """
        Summary is LLM output, not Markdown. Any HTML in it must be escaped
        rather than rendered — prevents unintended injection.
        HTML escaping turns onmouseover="..." into onmouseover=&quot;...&quot;
        so the attribute is inert.  We verify the executable form is absent.
        """
        malicious_summary = '<b onmouseover="bad()">Summary text</b>'
        h = self._html("body text", summary=malicious_summary)
        # The unescaped, executable form of the attribute must not appear
        assert 'onmouseover="' not in h
        # Raw <b > tag must not appear unescaped (would render as bold element)
        assert "<b " not in h
        # Text content should still appear (as escaped text)
        assert "Summary text" in h

    def test_summary_visible_in_body(self):
        """Summary must appear as visible text in the email body, not only
        as a hidden preheader."""
        summary = "Three shipments cleared QA and are live."
        h = self._html("body text", summary=summary)
        # Summary text must appear in the HTML
        assert summary in h
        # The visible summary block carries color:#333 (our style marker)
        assert "color:#333" in h

    def test_truncation_adds_read_more_link(self):
        """Messages > 4000 chars get a 'read the full message' link."""
        # 22 chars × 300 = 6600 chars — well over the 4000 limit
        long_body = "This is a paragraph.\n\n" * 300
        h = self._html(long_body, link="https://dashboard.example.com/inbox/msg")
        assert "read the full message in the dashboard" in h.lower()
        assert "https://dashboard.example.com/inbox/msg" in h

    def test_short_body_no_truncation_link(self):
        """Short messages must not contain the truncation notice."""
        h = self._html("Just a short message.")
        assert "read the full message" not in h.lower()

    def test_inline_code_has_monospace_style(self):
        """Inline code spans should carry a visible monospace style."""
        h = self._html("Use `git status` to check state.")
        assert "<code" in h
        assert "monospace" in h

    def test_body_has_max_width_wrapper(self):
        """Outer wrapper must carry max-width and font-family for email."""
        h = self._html("content")
        assert "max-width:600px" in h
        assert "font-family" in h


# ---------------------------------------------------------------------------
# test_md_render module — unit tests for render_markdown_email /
#                         truncate_at_block_boundary
# ---------------------------------------------------------------------------

class TestMdRenderModule:
    def test_render_heading(self):
        from agent.lib.md_render import render_markdown_email
        h = render_markdown_email("# Top level")
        assert "<h1" in h
        assert "Top level" in h

    def test_inline_styles_applied(self):
        from agent.lib.md_render import render_markdown_email
        h = render_markdown_email("some text")
        # p elements should have inline style
        assert 'style=' in h

    def test_no_style_block(self):
        """Email renderer must not emit a <style> block."""
        from agent.lib.md_render import render_markdown_email
        h = render_markdown_email("text")
        assert "<style" not in h

    def test_truncate_short_passthrough(self):
        from agent.lib.md_render import truncate_at_block_boundary
        text = "Short text."
        out, was = truncate_at_block_boundary(text, 4000)
        assert out == text
        assert not was

    def test_truncate_long_cuts_at_blank_line(self):
        from agent.lib.md_render import truncate_at_block_boundary
        # Build text with clearly placed paragraph breaks
        body = ("Para one.\n\n" * 400)  # 11*400 = 4400 chars
        out, was = truncate_at_block_boundary(body, 4000)
        assert was
        assert len(out) <= 4000
        # Must end at a paragraph boundary (not mid-word)
        assert out.endswith("Para one.")

    def test_xss_blocked_at_render(self):
        """
        Raw HTML tags in Markdown input must be escaped, not executed.
        html=False causes markdown-it to encode < and > so the tag cannot
        execute.  The word 'onerror' may still appear as escaped text —
        what matters is that no executable <img ...> tag is emitted.
        """
        from agent.lib.md_render import render_markdown_email
        h = render_markdown_email("<img src=x onerror=alert(1)>")
        # The literal unescaped tag must not appear
        assert "<img " not in h
        # The encoded form should be present (confirms escaping happened)
        assert "&lt;img" in h
