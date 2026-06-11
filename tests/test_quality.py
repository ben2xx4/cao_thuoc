from pathlib import Path

from PIL import Image

from src.dataset_builder.config import AppConfig, DEFAULT_CONFIG
from src.dataset_builder.quality import evaluate_image


def test_evaluate_image_rejects_too_small(tmp_path: Path) -> None:
    image_path = tmp_path / "small.jpg"
    Image.new("RGB", (100, 100), color="white").save(image_path)
    config = AppConfig(root_dir=tmp_path, values=DEFAULT_CONFIG.copy())
    config.ensure_directories()
    result = evaluate_image(image_path, config)
    assert result.status == "rejected"
    assert result.reason == "low_resolution"
