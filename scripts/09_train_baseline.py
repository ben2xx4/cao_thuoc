from __future__ import annotations

import argparse

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.baseline import train_baseline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="dataset")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--model", default="mobilenetv3_small_100")
    parser.add_argument("--reports", default="reports")
    args = parser.parse_args()
    train_baseline(args.data, args.reports, epochs=args.epochs, model_name=args.model)


if __name__ == "__main__":
    main()
