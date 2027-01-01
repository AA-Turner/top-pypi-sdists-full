import time

import pytest
from cosmosforge import config
from cosmosforge.server.storage import state, usage


def test_account_override_changes_only_quota():
    state.write(config.SERVER_ROOT / 'storage-policy.json',
                {'quota_bytes': 150 * usage.GiB, 'warning_bytes': 120 * usage.GiB})
    before = usage.policy()
    state.write(config.USERS_DIR / 'linxinjie/storage-quota.json',
                {'quota_bytes': 300 * usage.GiB, 'warning_bytes': 999})
    assert usage.policy('linxinjie') == {**before, 'quota_bytes': 300 * usage.GiB}
    assert usage.policy('alice') == before
    assert usage.policy() == before


def test_reservation_and_summary_use_account_quota(monkeypatch):
    state.write(config.SERVER_ROOT / 'storage-policy.json',
                {'quota_bytes': 150 * usage.GiB, 'free_reserve_bytes': 0})
    state.write(config.USERS_DIR / 'linxinjie/storage-quota.json',
                {'quota_bytes': 300 * usage.GiB})
    monkeypatch.setattr(usage, 'reservations', lambda owner: {})
    monkeypatch.setattr(usage, 'measure', lambda owner: {
        'charged_bytes': 200 * usage.GiB, 'stale': False, 'measured_at': time.time()})
    for owner in ['linxinjie', 'alice']:
        state.write(state.record('usage', owner), {'charged_bytes': 200 * usage.GiB, 'stale': False, 'measured_at': time.time()})
    assert usage.summary('linxinjie')['available_bytes'] == 100 * usage.GiB
    assert not usage.summary('linxinjie')['over_quota']
    assert usage.summary('alice')['over_quota']
    assert usage.reserve('linxinjie', 'upload-test', 4096) == 4096
    with pytest.raises(Exception) as error:
        usage.reserve('alice', 'upload-test', 4096)
    assert error.value.detail['code'] == 'storage_quota_exceeded'
