# BISINDO Fingerspelling Reader

A web demo that reads the 26-letter BISINDO (Indonesian Sign Language) fingerspelling alphabet from a camera, shows its top three guesses with their confidence, and types a letter once the sign is held for 0.9 seconds. Hand tracking and the model run on the device, so no video leaves the browser. The demo page is in Indonesian.

I measured it on people the model never saw in training, not on a random split.

## How it works

MediaPipe finds 21 points on each hand. From them come 368 features: joint angles, distances between fingertips, and where one hand sits relative to the other. A small ensemble (a neural network and logistic regression) picks the letter, averaged over the last 8 frames so the guess does not flicker.

## Results

Trained on 5,880 images and tested on two signers kept out of training: the best model reaches 74% and 78%, and the lighter one that runs in the browser 69% and 75%. A random split would have claimed 82 to 89% by memorizing people. Running the hand detector on overlapping tiles cut images with no hand found from 22.5% to 3.4%. Hardest letters: X, where crossed fingers hide each other, and J and R, which really need motion.

Limits: tested on two signers only, so these numbers say little about other people, lighting or cameras. Fingerspelling is not the language; it is where learners start and how names are spelled.

## Run the demo

```bash
python3 -m http.server 8000 --directory web
# open http://localhost:8000 (the camera works on localhost and on https)
```

## Deploy on Vercel

Import the repository as a static site. `vercel.json` sets no build command and `web` as the output directory. If the page comes up as a 404, set Root Directory to `web` in the project settings instead.

## Retrain

`scripts/` holds the full path, in Python 3.12 with `requirements.txt`:

| Script | Does |
|---|---|
| `ekstrak_landmark.py`, `ekstrak_landmark_petak.py` | hand landmarks from the dataset images (the second runs the detector on overlapping tiles) |
| `fitur.py`, `latih.py` | features and training |
| `validasi.py` | leave-one-cluster-out validation on the training data only |
| `ekspor_web.py` | turns the scikit-learn model into `web/model.json` |
| `cek_fitur_js.py`, `cek_model_js.py` | check that the JavaScript features and model give the same numbers as Python |
| `uji_rekaman.py` | scores the model on a CSV from the demo's "record test data" mode |

`hasil/` has the per-experiment results as CSV.

## Data and credits

BISINDO DATASET by Arya Raden and Muhammad Asshafi (Universitas Negeri Malang), CC BY 4.0. The images are not included here; download them from the source and put them in `data/`.

Hand tracking: MediaPipe Hand Landmarker (`web/hand_landmarker.task`).
