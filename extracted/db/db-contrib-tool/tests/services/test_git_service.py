"""Unit tests for git_service.py."""

from unittest.mock import MagicMock

import pytest

import db_contrib_tool.services.git_service as under_test
from db_contrib_tool.clients.git_client import GitClient, GitResult


@pytest.fixture()
def git_client():
    git_client = MagicMock(spec_set=GitClient)
    return git_client


@pytest.fixture()
def git_service(git_client):
    git_service = under_test.GitService(git_client)
    return git_service


class TestGetCommitFromTag:
    def test_get_commit_from_tag_found_commit(
        self, git_service: under_test.GitService, git_client: GitClient
    ):
        commit_hash = "abc123"
        git_client.rev_list.return_value = GitResult(return_code=0, output=commit_hash, error="")
        result = git_service.get_commit_from_tag("tag")
        assert result == commit_hash

    def test_get_commit_from_tag_raises_value_error_when_tag_not_found(
        self, git_service: under_test.GitService, git_client: GitClient
    ):
        # A non-zero return code must raise ValueError so that callers can catch it and fall back
        # to other discovery paths (e.g. the Downloads release feed). Regression test: a bare
        # `raise` here previously produced a RuntimeError that escaped the caller's handler.
        git_client.rev_list.return_value = GitResult(
            return_code=128, output="", error="fatal: ambiguous argument 'rtag'"
        )
        with pytest.raises(ValueError):
            git_service.get_commit_from_tag("rtag")
