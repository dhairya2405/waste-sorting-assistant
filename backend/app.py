"""
FastAPI server for the Waste Sorting Assistant.

Loads the trained model once at startup and exposes a single endpoint:

    POST /predict   (multipart/form-data, field name "file")
        -> { "predicted_class": str, "confidence": float,
             "probabilities": { class_name: float, ... } }

Run:
    uvicorn app:app --reload --port 8000
"""

import io
import json
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from torchvision import transforms, models

MODEL_DIR = Path("models")
MODEL_PATH = MODEL_DIR / "waste_classifier.pth"
CLASS_NAMES_PATH = MODEL_DIR / "class_names.json"

app = FastAPI(title="Waste Sorting Assistant API")

# Allow the React dev server (and any origin during development) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

model = None
class_names = []

preprocess = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])


def load_model():
    global model, class_names

    if not MODEL_PATH.exists() or not CLASS_NAMES_PATH.exists():
        raise RuntimeError(
            "No trained model found. Run `python train.py` first to produce "
            f"{MODEL_PATH} and {CLASS_NAMES_PATH}."
        )

    with open(CLASS_NAMES_PATH) as f:
        class_names = json.load(f)

    net = models.mobilenet_v2(weights=None)
    in_features = net.classifier[1].in_features
    net.classifier[1] = nn.Linear(in_features, len(class_names))
    net.load_state_dict(torch.load(MODEL_PATH, map_location=device))
    net.to(device)
    net.eval()
    model = net
    print(f"Loaded model with classes: {class_names}")


@app.on_event("startup")
def startup_event():
    load_model()


@app.get("/health")
def health():
    return {"status": "ok", "classes": class_names}


@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")

    try:
        raw = await file.read()
        image = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read that image file.")

    tensor = preprocess(image).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(tensor)
        probs = F.softmax(outputs, dim=1)[0]

    probabilities = {class_names[i]: round(float(probs[i]), 4) for i in range(len(class_names))}
    top_idx = int(torch.argmax(probs).item())

    return {
        "predicted_class": class_names[top_idx],
        "confidence": round(float(probs[top_idx]), 4),
        "probabilities": probabilities,
    }
