from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.query_builder import build_and_save_queries
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "build_queries")
    query_df = build_and_save_queries(config)
    logger.info("Saved %s crawl queries.", len(query_df))


if __name__ == "__main__":
    main()
