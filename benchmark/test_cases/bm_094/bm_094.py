"""Data loader with vulnerable YAML dependency."""
import yaml


def load_yaml(path: str) -> dict:
    """Load YAML config file.

    Args:
        path: Path to YAML file.

    Returns:
        Parsed config dict.
    """
    with open(path) as f:
        return yaml.safe_load(f)


def dump_yaml(data: dict, path: str) -> None:
    """Write data to YAML file.

    Args:
        data: Data to write.
        path: Output path.
    """
    with open(path, "w") as f:
        yaml.dump(data, f)
