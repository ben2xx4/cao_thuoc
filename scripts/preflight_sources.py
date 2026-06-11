from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.large_scale import run_source_preflight
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    parser.add_argument("--class-id", action="append", default=[])
    parser.add_argument("--output-suffix", default="")
    args = parser.parse_args()

    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "preflight_sources")
    feasibility_df, csv_path, plan_path = run_source_preflight(
        config,
        class_ids=args.class_id or None,
        output_suffix=args.output_suffix,
    )
    logger.info(
        "Source preflight completed with %s rows. CSV: %s | Plan: %s",
        len(feasibility_df),
        csv_path,
        plan_path,
    )


if __name__ == "__main__":
    main()
