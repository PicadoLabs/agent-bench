from unittest.mock import MagicMock

import pytest
from app.config.settings import Settings
from app.sandbox.docker_sandbox import DockerSandbox
from docker.errors import NotFound
from pydantic import ValidationError


@pytest.fixture(autouse=True)
def clear_docker_resource_environment(monkeypatch):
    monkeypatch.delenv("DOCKER_MEMORY_LIMIT", raising=False)
    monkeypatch.delenv("DOCKER_CPU_QUOTA", raising=False)


def _run_sandbox(tmp_path, monkeypatch, *, memory=None, cpu=None):
    monkeypatch.chdir(tmp_path)
    if memory is not None:
        monkeypatch.setenv("DOCKER_MEMORY_LIMIT", memory)
    if cpu is not None:
        monkeypatch.setenv("DOCKER_CPU_QUOTA", cpu)

    sandbox = DockerSandbox(
        workspace_path=str(tmp_path / "workspace"),
        run_id="RUN_1",
    )
    client = MagicMock()
    client.containers.get.side_effect = NotFound("missing")
    client.containers.run.return_value = MagicMock()
    sandbox.client = client
    sandbox._sync_start()
    return sandbox, client


def test_docker_resource_limits_have_defaults():
    settings = Settings(_env_file=None)

    assert settings.docker_memory_limit == "2g"
    assert settings.docker_cpu_quota == 1.0


def test_docker_resource_limits_read_environment(monkeypatch):
    monkeypatch.setenv("DOCKER_MEMORY_LIMIT", "512m")
    monkeypatch.setenv("DOCKER_CPU_QUOTA", "0.5")

    settings = Settings(_env_file=None)

    assert settings.docker_memory_limit == "512m"
    assert settings.docker_cpu_quota == 0.5


@pytest.mark.parametrize("value", ["0", "-0.5", "nan", "inf", "not-a-number"])
def test_invalid_docker_cpu_quota_is_rejected(monkeypatch, value):
    monkeypatch.setenv("DOCKER_CPU_QUOTA", value)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_docker_sandbox_uses_default_limits(tmp_path, monkeypatch):
    _sandbox, client = _run_sandbox(tmp_path, monkeypatch)

    args, kwargs = client.containers.run.call_args
    assert args == ("python:3.11-slim",)
    assert kwargs["mem_limit"] == "2g"
    assert kwargs["nano_cpus"] == 1_000_000_000
    assert "cpu_quota" not in kwargs


def test_docker_sandbox_uses_configured_limits(tmp_path, monkeypatch):
    _sandbox, client = _run_sandbox(
        tmp_path,
        monkeypatch,
        memory="512m",
        cpu="0.5",
    )

    _, kwargs = client.containers.run.call_args
    assert kwargs["mem_limit"] == "512m"
    assert kwargs["nano_cpus"] == 500_000_000
    assert "cpu_quota" not in kwargs


def test_docker_sandbox_container_options_are_unchanged(tmp_path, monkeypatch):
    sandbox, client = _run_sandbox(tmp_path, monkeypatch)

    args, kwargs = client.containers.run.call_args
    assert args == (sandbox.image,)
    assert kwargs["command"] == "tail -f /dev/null"
    assert kwargs["name"] == "agentbench-run-run-1"
    assert kwargs["detach"] is True
    assert kwargs["working_dir"] == "/workspace"
    assert kwargs["volumes"] == {
        str(sandbox.root_path): {"bind": "/workspace", "mode": "rw"}
    }
    assert kwargs["network_disabled"] is True
    assert kwargs["remove"] is False


def test_invalid_docker_cpu_quota_prevents_container_creation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DOCKER_CPU_QUOTA", "0")

    with pytest.raises(ValidationError):
        DockerSandbox(
            workspace_path=str(tmp_path / "workspace"),
            run_id="RUN_1",
        )
