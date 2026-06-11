from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.quality import run_quality_filter
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--copy-accepted", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "filter_quality")
    output_df = run_quality_filter(config, copy_accepted=args.copy_accepted)
    logger.info("Quality filter completed for %s rows.", len(output_df))


if __name__ == "__main__":
    main()
