# Waste Sorting Assistant

Upload a photo of an item and get it classified into one of six streams:
cardboard, glass, metal, paper, plastic, or general waste.

- **Backend**: Python (FastAPI) + PyTorch, transfer learning on MobileNetV2.
- **Frontend**: React (Vite), image upload only — no camera capture.

Your dataset (`TrashType_Image_Dataset`, 6 classes, ~2,527 images) is already
placed at `backend/dataset/`.

## 1. Train the model

```bash
cd backend
python -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python train.py --data_dir dataset --epochs 15
```

This fine-tunes MobileNetV2 (pretrained on ImageNet) on your dataset. It
first trains only the classifier head, then unfreezes the backbone at
epoch 5 (`--unfreeze_after`) for a lower-LR fine-tune pass. The best
checkpoint (by validation accuracy) is saved to:

- `backend/models/waste_classifier.pth`
- `backend/models/class_names.json`

On a laptop CPU, 15 epochs on ~2,500 images takes roughly 20-40 minutes;
a GPU will be much faster. If you just want to sanity-check the pipeline,
try `--epochs 3` first.

**Note:** if you're offline or a firewall blocks `download.pytorch.org`,
the script falls back to random-initialized weights automatically — it'll
still run, just needs many more epochs to get accurate. On a normal
internet connection, pretrained weights download automatically and you'll
see good accuracy (~85%+) within a handful of epochs.

## 2. Run the API

```bash
cd backend
uvicorn app:app --reload --port 8000
```

Check it's alive: `curl http://localhost:8000/health`

`POST /predict` accepts a multipart form with a `file` field (an image) and
returns the predicted class, confidence, and full probability breakdown.

## 3. Run the frontend

```bash
cd frontend
npm install
cp .env.example .env   # points at http://localhost:8000 by default
npm run dev
```

Open the printed local URL. Drop or browse for an image — no camera capture,
upload only, as requested.

## Project layout

```
backend/
  dataset/            your training images, one folder per class
  train.py            training script
  app.py              FastAPI inference server
  models/             trained weights + class names land here after training
  requirements.txt
frontend/
  src/
    App.jsx            upload flow + scan animation + results
    categories.js       per-class labels, colors, disposal notes
    components/
      UploadZone.jsx    drag-and-drop / click-to-browse intake
      ResultPanel.jsx    sorting-ticket result with confidence breakdown
```

## Notes

- To add or rename classes, just change the subfolder names under
  `backend/dataset/` and re-run `train.py` — everything else (API,
  frontend legend, colors) reads class names dynamically from
  `class_names.json`, except the color/label/disposal-note lookup in
  `frontend/src/categories.js`, which you'll want to extend if you add
  classes beyond the original six.
- CORS is wide open (`allow_origins=["*"]`) in `app.py` for local dev —
  tighten this before deploying anywhere public.
