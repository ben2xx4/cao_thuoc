from __future__ import annotations

import argparse
from pathlib import Path

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.reports import generate_batch_crawl_report
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--class-id", action="append", required=True)
    parser.add_argument(
        "--snapshot",
        default="/private/tmp/batch_058_069_065_052_049_snapshot.json",
    )
    parser.add_argument(
        "--output-name",
        default="batch_058_069_065_052_049_crawl_report.md",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "generate_batch_crawl_report")
    summary_df, output_path = generate_batch_crawl_report(
        config=config,
        class_ids=args.class_id,
        snapshot_path=Path(args.snapshot),
        output_name=args.output_name,
    )
    logger.info("Batch crawl report completed for %s rows: %s", len(summary_df), output_path)


if __name__ == "__main__":
    main()
