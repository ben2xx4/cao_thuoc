from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.reports import generate_review_summary
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--class-id", action="append", default=[])
    parser.add_argument("--output-name", default="batch_028_049_review_summary.md")
    args = parser.parse_args()

    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "generate_review_summary")
    summary_df, output_path = generate_review_summary(
        config,
        class_ids=args.class_id or None,
        output_name=args.output_name,
    )
    logger.info("Review summary written to %s with %s class rows.", output_path, len(summary_df))


if __name__ == "__main__":
    main()
