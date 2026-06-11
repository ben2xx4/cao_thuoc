from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import timm
import torch
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms


def train_baseline(data_dir: str | Path, reports_dir: str | Path, epochs: int = 5, model_name: str = "mobilenetv3_small_100") -> dict[str, object]:
    data_root = Path(data_dir)
    report_root = Path(reports_dir)
    report_root.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    transform = transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
        ]
    )
    train_dataset = datasets.ImageFolder(data_root / "train", transform=transform)
    val_dataset = datasets.ImageFolder(data_root / "val", transform=transform)
    test_dataset = datasets.ImageFolder(data_root / "test", transform=transform)

    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False)
    test_loader = DataLoader(test_dataset, batch_size=16, shuffle=False)

    model = timm.create_model(model_name, pretrained=True, num_classes=len(train_dataset.classes)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    criterion = nn.CrossEntropyLoss()

    for _ in range(epochs):
        model.train()
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()

    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []
    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device)
            logits = model(images)
            preds = logits.argmax(dim=1).cpu().tolist()
            y_pred.extend(preds)
            y_true.extend(labels.tolist())

    macro_f1 = f1_score(y_true, y_pred, average="macro")
    report = classification_report(y_true, y_pred, target_names=test_dataset.classes, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred)

    plt.figure(figsize=(10, 10))
    plt.imshow(cm, cmap="Blues")
    plt.title("Confusion Matrix")
    plt.colorbar()
    plt.tight_layout()
    plt.savefig(report_root / "confusion_matrix.png")
    plt.close()

    metrics = {
        "macro_f1": macro_f1,
        "classification_report": report,
        "num_classes": len(train_dataset.classes),
        "epochs": epochs,
        "model_name": model_name,
    }
    (report_root / "baseline_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics
