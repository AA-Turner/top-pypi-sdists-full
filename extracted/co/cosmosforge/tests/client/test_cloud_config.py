from cosmosforge.client import config


def test_load_config_reads_file_after_init(tmp_path, monkeypatch):
    path = tmp_path / "config.toml"
    path.write_text('host = "36.103.236.101"\nuser = "jiangdazhi"\nport = 18080\ntoken = "secret"\n')
    monkeypatch.setattr(config, "CONFIG_PATH", path)
    monkeypatch.delenv("COSMOSFORGE_PORT", raising=False)
    loaded = config.load_config()
    assert (loaded.host, loaded.user, loaded.port, loaded.token) == (
        "36.103.236.101", "jiangdazhi", 18080, "secret")
