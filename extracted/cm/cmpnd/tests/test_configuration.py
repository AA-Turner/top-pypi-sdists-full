"""Tests for configuration management."""

import os
from unittest import mock

import pytest

import cmpnd
from cmpnd.configuration import Config, configure, get_config, require_config


class TestConfig:
    """Tests for Config dataclass."""

    def test_config_defaults(self):
        """Test default configuration values."""
        config = Config(api_key="test_key")
        assert config.api_key == "test_key"
        assert config.endpoint == "https://platform.cmpnd.ai"
        assert config.project_tags is None
        assert config.batch_size == 100
        assert config.flush_interval_seconds == 5.0
        assert config.capture_inputs is True
        assert config.capture_outputs is True
        # CMP-257: emit an in_progress start for every root trace by default.
        assert config.stream_trace_starts is True

    def test_config_custom_values(self):
        """Test custom configuration values."""
        config = Config(
            api_key="custom_key",
            endpoint="http://localhost:8000",
            project_tags=["my-project"],
            batch_size=50,
            flush_interval_seconds=2.0,
        )
        assert config.api_key == "custom_key"
        assert config.endpoint == "http://localhost:8000"
        assert config.project_tags == ["my-project"]
        assert config.batch_size == 50
        assert config.flush_interval_seconds == 2.0


class TestConfigure:
    """Tests for configure() function."""

    def teardown_method(self):
        """Reset config after each test."""
        import cmpnd.configuration

        cmpnd.configuration._config = None

    def test_configure_with_api_key(self):
        """Test configuration with explicit API key."""
        config = configure(api_key="ct_test123")
        assert config.api_key == "ct_test123"
        assert get_config() is config

    def test_configure_stream_trace_starts_opt_out(self):
        """CMP-257: stream_trace_starts is settable through configure() (default
        True); False opts out of the in_progress start."""
        assert configure(api_key="ct_test").stream_trace_starts is True
        assert configure(api_key="ct_test", stream_trace_starts=False).stream_trace_starts is False

    def test_configure_with_endpoint(self):
        """Test configuration with custom endpoint."""
        config = configure(
            api_key="ct_test123",
            endpoint="http://localhost:8000",
        )
        assert config.endpoint == "http://localhost:8000"

    def test_configure_with_project_tags_string(self):
        """Test configuration with a single project tag string."""
        config = configure(
            api_key="ct_test123",
            project_tags="my-app",
        )
        assert config.project_tags == ["my-app"]

    def test_configure_with_project_tags_list(self):
        """Test configuration with a list of project tags."""
        config = configure(
            api_key="ct_test123",
            project_tags=["dspy-docs", "react-test"],
        )
        assert config.project_tags == ["dspy-docs", "react-test"]

    def test_configure_with_deprecated_project_kwarg(self):
        """Test that the deprecated project= kwarg still works."""
        with pytest.warns(DeprecationWarning, match="project_tags"):
            config = configure(api_key="ct_test123", project="my-app")
        assert config.project_tags == ["my-app"]

    def test_configure_rejects_both_project_and_project_tags(self):
        """Test that passing both project and project_tags raises."""
        with pytest.raises(ValueError, match="not both"):
            configure(api_key="ct_test123", project="a", project_tags="b")

    def test_configure_from_env_var(self):
        """Test configuration from environment variable."""
        with mock.patch.dict(os.environ, {"CMPND_API_KEY": "ct_from_env"}):
            config = configure()
            assert config.api_key == "ct_from_env"

    def test_configure_endpoint_from_env_var(self):
        """Test endpoint from environment variable."""
        with mock.patch.dict(
            os.environ,
            {
                "CMPND_API_KEY": "ct_test",
                "CMPND_ENDPOINT": "http://custom:9000",
            },
        ):
            config = configure()
            assert config.endpoint == "http://custom:9000"

    def test_configure_missing_api_key_raises(self):
        """Test that missing API key raises ValueError."""
        with mock.patch.dict(os.environ, {}, clear=True):
            # Clear any existing CMPND_API_KEY
            os.environ.pop("CMPND_API_KEY", None)
            with pytest.raises(ValueError, match="API key required"):
                configure()

    def test_configure_with_default_tags(self):
        """Test configuration with default tags."""
        config = configure(
            api_key="ct_test123",
            default_tags={"env": "test", "version": "1.0"},
        )
        assert config.default_tags == {"env": "test", "version": "1.0"}


class TestRequireConfig:
    """Tests for require_config() function."""

    def teardown_method(self):
        """Reset config after each test."""
        import cmpnd.configuration

        cmpnd.configuration._config = None

    def test_require_config_when_configured(self):
        """Test require_config returns config when configured."""
        configure(api_key="ct_test123")
        config = require_config()
        assert config.api_key == "ct_test123"

    def test_require_config_when_not_configured(self):
        """Test require_config raises when not configured."""
        with pytest.raises(RuntimeError, match="not configured"):
            require_config()


class TestProjectValidation:
    def teardown_method(self):
        """Reset config after each test."""
        import cmpnd.configuration

        cmpnd.configuration._config = None

    def test_default_is_none(self):
        cfg = cmpnd.configure(api_key="ct_test")
        assert cfg.project_tags is None

    def test_valid_string_accepted(self):
        cfg = cmpnd.configure(api_key="ct_test", project_tags="rag-v1")
        assert cfg.project_tags == ["rag-v1"]

    def test_list_accepted(self):
        cfg = cmpnd.configure(api_key="ct_test", project_tags=["rag-v1", "test"])
        assert cfg.project_tags == ["rag-v1", "test"]

    def test_duplicates_removed(self):
        cfg = cmpnd.configure(api_key="ct_test", project_tags=["a", "b", "a"])
        assert cfg.project_tags == ["a", "b"]

    def test_whitespace_stripped(self):
        cfg = cmpnd.configure(api_key="ct_test", project_tags="  rag-v1  ")
        assert cfg.project_tags == ["rag-v1"]

    def test_empty_after_strip_rejected(self):
        with pytest.raises(ValueError, match="tag"):
            cmpnd.configure(api_key="ct_test", project_tags="   ")

    def test_too_long_rejected(self):
        with pytest.raises(ValueError, match="64"):
            cmpnd.configure(api_key="ct_test", project_tags="x" * 65)

    def test_exactly_64_accepted(self):
        cfg = cmpnd.configure(api_key="ct_test", project_tags="x" * 64)
        assert cfg.project_tags == ["x" * 64]

    def test_newline_rejected(self):
        with pytest.raises(ValueError, match="control"):
            cmpnd.configure(api_key="ct_test", project_tags="bad\nname")

    def test_tab_rejected(self):
        with pytest.raises(ValueError, match="control"):
            cmpnd.configure(api_key="ct_test", project_tags="bad\tname")

    def test_null_byte_rejected(self):
        with pytest.raises(ValueError, match="control"):
            cmpnd.configure(api_key="ct_test", project_tags="bad\x00name")

    def test_spaces_and_unicode_allowed(self):
        cfg = cmpnd.configure(api_key="ct_test", project_tags="Test 1 ✨")
        assert cfg.project_tags == ["Test 1 ✨"]

    def test_non_string_rejected(self):
        with pytest.raises(ValueError):
            cmpnd.configure(api_key="ct_test", project_tags=42)

    def test_non_string_in_list_rejected(self):
        with pytest.raises(ValueError, match="each project tag"):
            cmpnd.configure(api_key="ct_test", project_tags=["ok", 42])

    def test_deprecated_project_kwarg_validates(self):
        with pytest.warns(DeprecationWarning):
            cfg = cmpnd.configure(api_key="ct_test", project="rag-v1")
        assert cfg.project_tags == ["rag-v1"]
