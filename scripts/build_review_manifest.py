from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.review import build_review_manifest
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--no-copy", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "build_review_manifest")
    review_df = build_review_manifest(config, copy_files=not args.no_copy)
    logger.info("Review manifest contains %s images.", len(review_df))


if __name__ == "__main__":
    main()
