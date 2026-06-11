# PROMPT 07 — Optional: train baseline nhanh để kiểm tra dataset

Prompt này là tùy chọn. Chỉ dùng sau khi dataset đã được chia `data/curated/train|val|test`.

Hãy tạo baseline training đơn giản để kiểm tra dataset có dùng được không.

Yêu cầu:

- Dùng PyTorch hoặc timm.
- Model nhẹ: MobileNetV3 hoặc EfficientNet-B0.
- Input size 224.
- Train 5–10 epochs để smoke test.
- Log accuracy, macro-F1, confusion matrix.
- Xuất `reports/baseline_metrics.json`, `reports/confusion_matrix.png`.

Không cần tối ưu SOTA. Mục tiêu là phát hiện dataset lỗi:

- class bị nhầm nhiều
- class quá ít ảnh
- ảnh sai nhãn
- data leakage nghi ngờ nếu accuracy quá cao bất thường

Lệnh đề xuất:

```bash
python scripts/09_train_baseline.py --data data/curated --epochs 10 --model mobilenet_v3_small
```
