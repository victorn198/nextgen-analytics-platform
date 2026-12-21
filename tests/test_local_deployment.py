"""Guard the Compose host boundary without starting Docker or reading an .env."""

from pathlib import Path

import pytest
import yaml


COMPOSE = Path(__file__).resolve().parents[1] / "docker-compose.yml"


@pytest.mark.parametrize("host_port", ["5432", "55432"])
def test_postgres_is_reachable_only_on_ipv4_loopback(host_port: str) -> None:
    # Interpret only the port placeholder under test, not other environment values.
    source = COMPOSE.read_text(encoding="utf-8").replace("${POSTGRES_PORT:-5432}", host_port)
    service = yaml.safe_load(source)["services"]["postgres"]
    assert service.get("network_mode") != "host"
    assert len(service["ports"]) == 1
    binding = service["ports"][0]
    if isinstance(binding, str):
        assert binding in {f"127.0.0.1:{host_port}:5432", f"127.0.0.1:{host_port}:5432/tcp"}
    else:  # Compose's equivalent long form.
        assert binding.get("host_ip") == "127.0.0.1"
        assert str(binding["published"]) == host_port
        assert int(binding["target"]) == 5432
        assert binding.get("protocol", "tcp") == "tcp"
