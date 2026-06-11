from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.dedup import run_deduplication
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "deduplicate")
    output_df = run_deduplication(config)
    logger.info("Dedup completed for %s rows.", len(output_df))


if __name__ == "__main__":
    main()
