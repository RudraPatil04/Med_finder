# Putting Med Finder online (Hugging Face Space, free)

The laptop setup does not change. This adds a second copy of the site that runs on
Hugging Face's free "CPU basic" Space (2 vCPU, 16 GB RAM, no credit card), so the
site works while the laptop is off.

## How it is built

- `deploy/huggingface/Dockerfile` clones this public GitHub repo, installs
  `requirements.txt` plus `deploy/requirements-cloud.txt` (gunicorn, huggingface_hub)
  and Tesseract, then runs `deploy/start_cloud.sh`.
- `start_cloud.sh` downloads `medfinder.db` from a **private** Hugging Face dataset
  (`deploy/fetch_database.py`), then serves `wsgi:app` with gunicorn: 1 worker,
  8 threads, port 7860. Not the Flask dev server, no debug.
- Keys live only in the Space's **Secrets**. Nothing secret is in git or the image.

## One-time setup (all free)

1. Sign up at https://huggingface.co/join (email only).
2. Create a dataset: https://huggingface.co/new-dataset, name `medfinder-db`,
   visibility **Private**. Then Files, "Add file", "Upload files", and drop in
   `D:\MED_FINDER\database\medfinder.db` (234 MB). Commit.
3. Create a token: https://huggingface.co/settings/tokens, type **Read**.
4. Create the Space: https://huggingface.co/new-space, name `medfinder`, SDK
   **Docker**, template **Blank**, hardware **CPU basic (free)**, **Public**.
   Upload `deploy/huggingface/Dockerfile` and `deploy/huggingface/README.md`
   (replace the README the Space made).
5. Space, Settings, "Variables and secrets":
   - Secret `HF_TOKEN` = the read token from step 3
   - Secret `GEMINI_API_KEY` = the AI Studio key (optional `GEMINI_API_KEY_2` ...)
   - Variable `MEDFINDER_DB_REPO` = `<your-hf-username>/medfinder-db`
6. The Space builds by itself (about 5 to 10 minutes). The site is
   `https://<your-hf-username>-medfinder.hf.space`.

To update the code later: change `MEDFINDER_REF` in the Space's Dockerfile (branch,
tag or commit), then Settings, "Factory rebuild". To update data: upload a new
`medfinder.db` to the dataset, then "Restart" the Space.

## Limits to know

- **Sleeps after 48 hours with no visitors.** The first visit then takes 1 to 3 minutes
  (build is cached; the 234 MB download runs again). Open the site 15 minutes before
  the demo.
- **Disk resets on every restart.** Searches, cache entries and fetched prices written
  by visitors disappear on restart. That keeps the public copy from drifting, and it
  never touches the laptop database.
- **Gemini free quota is shared** by everyone who uses the public site (scanner,
  assistant, report explainer). When it runs out, the scanner falls back to Tesseract.
- **Live PharmEasy prices are off** (`MEDFINDER_LIVE_PRICES=0`): PharmEasy often
  blocks cloud IPs and each blocked call would add up to 6 s. Stored prices and their
  dates are used, so verified savings still follow the 30-day rule. Set the Space
  variable `MEDFINDER_LIVE_PRICES=1` to try it.
- **Product photos** load from 1mg's servers in the visitor's browser; they may be blank.
- **Lung model** (`models/lung_xrv.onnx` + `.json`) is not in git and not on the laptop
  under `D:\MED_FINDER\models`. Without it the X-ray lung check is off; the rest of the
  scans page works.
- **Upload size**: the app accepts up to 16 MB (`MAX_CONTENT_LENGTH`); the scans page
  asks for 10 MB or less.

## If it fails on demo day

1. Open the Space page; the "Logs" tab says why (build error, missing
   `MEDFINDER_DB_REPO`, bad token).
2. "Restart this Space" in Settings fixes most stuck states (1 to 3 minutes).
3. Fall back to the laptop: `venv\Scripts\python.exe -m backend.app`, open
   http://127.0.0.1:5000.
