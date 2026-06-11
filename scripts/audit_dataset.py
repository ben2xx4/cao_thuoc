from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.config import load_config
from src.dataset_builder.reports import audit_dataset
from src.dataset_builder.utils import configure_logging


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/config.yaml")
    args = parser.parse_args()
    config = load_config(args.config)
    logger = configure_logging(config.path("logs"), "audit_dataset")
    audit_df, leakage_df = audit_dataset(config)
    logger.info("Audit completed with %s checks and %s leakage findings.", len(audit_df), len(leakage_df))


if __name__ == "__main__":
    main()
