"""
Train a waste-sorting image classifier.

Expects a dataset laid out as:

    dataset/
        cardboard/*.jpg
        glass/*.jpg
        metal/*.jpg
        paper/*.jpg
        plastic/*.jpg
        trash/*.jpg

Uses transfer learning on MobileNetV2 (fast, small, good accuracy for a
project like this). Saves:
    models/waste_classifier.pth   -- trained weights
    models/class_names.json       -- ordered list of class names (index -> label)

Run:
    python train.py --data_dir dataset --epochs 15
"""

import argparse
import json
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms, models


def build_model(num_classes: int) -> nn.Module:
    """MobileNetV2 with a fresh classifier head for our classes."""
    try:
        weights = models.MobileNet_V2_Weights.IMAGENET1K_V1
        model = models.mobilenet_v2(weights=weights)
        print("Loaded ImageNet-pretrained MobileNetV2 weights.")
    except Exception as e:
        print(f"Could not download pretrained weights ({e}). "
              f"Falling back to random initialization — you'll want more epochs.")
        model = models.mobilenet_v2(weights=None)

    # Freeze the feature extractor, only train the classifier head first.
    for param in model.features.parameters():
        param.requires_grad = False

    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, num_classes)
    return model


def get_transforms():
    train_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(15),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return train_tf, eval_tf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", type=str, default="dataset")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--val_split", type=float, default=0.15)
    parser.add_argument("--unfreeze_after", type=int, default=5,
                         help="Epoch at which to unfreeze the backbone for fine-tuning.")
    parser.add_argument("--out_dir", type=str, default="models")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    train_tf, eval_tf = get_transforms()

    # Load once to get class names, then split into train/val with different transforms.
    full_dataset = datasets.ImageFolder(args.data_dir)
    class_names = full_dataset.classes
    print(f"Classes ({len(class_names)}): {class_names}")

    val_size = int(len(full_dataset) * args.val_split)
    train_size = len(full_dataset) - val_size
    train_subset, val_subset = random_split(
        full_dataset, [train_size, val_size],
        generator=torch.Generator().manual_seed(42),
    )
    train_subset.dataset = datasets.ImageFolder(args.data_dir, transform=train_tf)
    val_subset.dataset = datasets.ImageFolder(args.data_dir, transform=eval_tf)

    train_loader = DataLoader(train_subset, batch_size=args.batch_size, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_subset, batch_size=args.batch_size, shuffle=False, num_workers=2)

    model = build_model(len(class_names)).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(
        filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr
    )
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=2)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    best_val_acc = -1.0  # ensures the first epoch always saves a checkpoint

    for epoch in range(args.epochs):
        start = time.time()

        # Unfreeze the backbone partway through for fine-tuning.
        if epoch == args.unfreeze_after:
            print("Unfreezing backbone for fine-tuning...")
            for param in model.features.parameters():
                param.requires_grad = True
            optimizer = torch.optim.Adam(model.parameters(), lr=args.lr / 10)

        model.train()
        running_loss, running_correct, seen = 0.0, 0, 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * images.size(0)
            running_correct += (outputs.argmax(1) == labels).sum().item()
            seen += images.size(0)

        train_loss = running_loss / seen
        train_acc = running_correct / seen

        model.eval()
        val_correct, val_seen = 0, 0
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                val_correct += (outputs.argmax(1) == labels).sum().item()
                val_seen += images.size(0)
        val_acc = val_correct / val_seen
        scheduler.step(val_acc)

        elapsed = time.time() - start
        print(f"Epoch {epoch+1}/{args.epochs} | "
              f"train_loss={train_loss:.4f} train_acc={train_acc:.3f} | "
              f"val_acc={val_acc:.3f} | {elapsed:.1f}s")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save(model.state_dict(), out_dir / "waste_classifier.pth")
            print(f"  -> saved new best model (val_acc={val_acc:.3f})")

    with open(out_dir / "class_names.json", "w") as f:
        json.dump(class_names, f, indent=2)

    print(f"\nDone. Best val accuracy: {best_val_acc:.3f}")
    print(f"Model saved to {out_dir / 'waste_classifier.pth'}")
    print(f"Class names saved to {out_dir / 'class_names.json'}")


if __name__ == "__main__":
    main()
