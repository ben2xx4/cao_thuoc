from __future__ import annotations

from _bootstrap import bootstrap_root

bootstrap_root()

from src.dataset_builder.crawl_pipeline import crawl_main


if __name__ == "__main__":
    crawl_main()
