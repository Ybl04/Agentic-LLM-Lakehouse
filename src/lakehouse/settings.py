"""Load non-secret project settings with explicit environment overrides."""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    chutes_dataset: str
    alibaba_archive_base_url: str
    freeinference_history_url: str
    freeinference_history_hours: int
    freeinference_poll_minutes: int


def load_settings(config_path: str | Path | None = None) -> Settings:
    """Read defaults and apply documented overrides. Run from the repo root."""
    path = Path(config_path or os.getenv("LAKEHOUSE_CONFIG_PATH", "config/defaults.toml"))
    with path.open("rb") as stream:
        config = tomllib.load(stream)

    sources = config["sources"]
    freeinference = sources["freeinference"]
    poll_minutes = int(os.getenv("FREEINFERENCE_POLL_MINUTES", str(freeinference["poll_minutes"])))
    if poll_minutes <= 0:
        raise ValueError("FREEINFERENCE_POLL_MINUTES must be positive")

    return Settings(
        data_dir=Path(os.getenv("LAKEHOUSE_DATA_DIR", config["storage"]["root"])),
        chutes_dataset=sources["chutes"]["dataset"],
        alibaba_archive_base_url=sources["alibaba"]["archive_base_url"],
        freeinference_history_url=os.getenv(
            "FREEINFERENCE_HISTORY_URL", freeinference["history_url"]
        ),
        freeinference_history_hours=freeinference["history_hours"],
        freeinference_poll_minutes=poll_minutes,
    )
