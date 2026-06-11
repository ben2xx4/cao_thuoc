from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.label_map import build_and_save_label_map
from src.dataset_builder.utils import configure_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--labels", default=None)
    parser.add_argument("--source-urls", default=None)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "validate_label_map")
    label_map_df, validation_df = build_and_save_label_map(
        config,
        seed_path=config.root_dir / args.labels if args.labels else None,
        source_urls_path=config.root_dir / args.source_urls if args.source_urls else None,
    )
    logger.info("Saved label_map with %s rows and %s validation findings.", len(label_map_df), len(validation_df))


if __name__ == "__main__":
    main()
