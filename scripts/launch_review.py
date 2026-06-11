from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "launch_review")
    app_path = (config.root_dir / "review_app" / "app.py").resolve()
    config_path = Path(args.config).resolve()
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app_path),
        "--",
        "--config",
        str(config_path),
    ]
    logger.info("Launching review app: %s", " ".join(command))
    try:
        subprocess.run(command, cwd=config.root_dir, check=True)
    except KeyboardInterrupt:
        logger.info("Review app stopped by user.")


if __name__ == "__main__":
    main()
