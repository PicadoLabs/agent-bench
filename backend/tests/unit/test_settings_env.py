from app.config.settings import Settings


def test_settings_read_from_uppercase_env_vars(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openai")
    monkeypatch.setenv("DOCKER_CPU_QUOTA", "2.5")
    monkeypatch.setenv("PORT", "9000")
    monkeypatch.setenv("DEBUG", "true")

    settings = Settings(_env_file=None)

    assert settings.model_provider == "openai"
    assert settings.docker_cpu_quota == 2.5
    assert settings.port == 9000
    assert settings.debug is True


def test_settings_defaults_without_env(monkeypatch):
    monkeypatch.delenv("MODEL_PROVIDER", raising=False)
    settings = Settings(_env_file=None)
    assert settings.model_provider == "ollama"
