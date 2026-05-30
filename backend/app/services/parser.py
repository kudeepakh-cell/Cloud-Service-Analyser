import yaml
from typing import Any, Dict


def parse_docker_compose(content: str) -> Dict[str, Any]:
    """Parse docker-compose YAML and return a normalised structure."""
    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML: {exc}")

    if not isinstance(data, dict):
        raise ValueError("docker-compose content must be a YAML mapping")

    # Both v2/v3 (with 'services' key) and the rare v1 flat format are supported
    top_level_non_service_keys = {"version", "networks", "volumes", "configs", "secrets", "x-"}
    services_raw = data.get("services")

    if services_raw is None:
        # v1 style: services are at the top level, mixed with metadata keys
        services_raw = {
            k: v
            for k, v in data.items()
            if not any(k.startswith(skip) for skip in top_level_non_service_keys)
        }

    if not services_raw or not isinstance(services_raw, dict):
        raise ValueError("No services found in docker-compose file")

    return {
        "version": str(data.get("version", "unknown")),
        "services": services_raw,
        "networks": data.get("networks", {}),
        "volumes": data.get("volumes", {}),
    }
