from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.crawl_targets import build_crawl_targets
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    args = parser.parse_args()

    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "build_crawl_targets")
    targets_df, csv_path, enrichment_path, plan_path, strategy_path = build_crawl_targets(config)
    logger.info(
        "Built crawl targets for %s classes. CSV: %s | Enrichment: %s | Plan: %s | Strategy: %s",
        len(targets_df),
        csv_path,
        enrichment_path,
        plan_path,
        strategy_path,
    )


if __name__ == "__main__":
    main()
