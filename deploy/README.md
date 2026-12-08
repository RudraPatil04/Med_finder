# Putting Med Finder online (Render)

The laptop setup does not change. This runs a second copy of the site on Render, so it
works while the laptop is off. (Hugging Face Docker Spaces now need a paid PRO plan, so
Hugging Face is used only to store the database privately.)

## How it is built

- `Dockerfile` (repo root) installs `requirements.txt`, `deploy/requirements-cloud.txt`
  (gunicorn, huggingface_hub) and Tesseract, then runs `deploy/start_cloud.sh`.
- `start_cloud.sh` downloads `medfinder.db` from the **private** Hugging Face dataset
  (`deploy/fetch_database.py`), then serves `wsgi:app` with gunicorn: 1 worker,
  8 threads, on `$PORT`. Not the Flask dev server, no debug.
- Keys live only in Render's environment settings. Nothing secret is in git or the image.

## One-time setup

1. Hugging Face (free): private dataset `<hf-user>/medfinder-db` holding `medfinder.db`,
   plus a **Read** token from https://huggingface.co/settings/tokens.
2. Render: sign in with GitHub at https://dashboard.render.com, "New", "Web Service",
   pick `RudraPatil04/Med_finder`, branch with this Dockerfile, language **Docker**,
   region **Oregon** (not Singapore: Gemini rejects that location),
   instance **Starter** ($7/month, always on) or **Free** (sleeps after 15 min).
3. Environment variables on the service:
   - `HF_TOKEN` = the read token (secret)
   - `MEDFINDER_DB_REPO` = `<hf-user>/medfinder-db`
   - `GEMINI_API_KEY` = the AI Studio key (optional `GEMINI_API_KEY_2` ...)
4. Health check path: `/health`. Deploy. The site is `https://<service-name>.onrender.com`.

To update the code: push to the branch Render watches (auto-deploy) or "Manual Deploy".
To update data: upload a new `medfinder.db` to the dataset, then "Restart service".

Measured in this container with the real database (2026-12-01): 274 MB memory of 512 MB.
At 0.5 CPU (Starter) searches took ~0.6 s; at 0.1 CPU (Free) the first search took 74 s
and later ones 2 to 4 s.

## Live copy (moved to Oregon 2026-12-08)

- URL: https://medfinder-us.onrender.com (service `medfinder-us`, Render Free, **Oregon (US West)**,
  branch `claude/project-thread-wk24ga`). Database from private dataset `RudraPatil/medfinder-db`.
  Verified 2026-12-08: the scan report explainer gets a Gemini answer, search works.
- Pick a US or EU region. From Singapore, Google refused every Gemini call with
  "400 User location is not supported for the API use", so AI scans failed. Render cannot move a
  service between regions; a new service is needed. The old Singapore copy
  (https://medfinder-6yjv.onrender.com) is kept as a spare without working AI; delete it in
  Render (Settings, Delete Web Service) when it is no longer wanted.
- Two free services share the workspace's 750 free hours a month; only the pinged one stays awake.
- Keep-awake: `.github/workflows/keep-awake.yml` pings `/health` and one search every
  10 minutes once it is on the default branch (main). One always-on free service uses about 744 of Render's
  750 free hours a month. GitHub can delay scheduled runs, so still open the site
  10 minutes before a demo.

## Limits to know

- **Free plan sleeps after 15 minutes with no visitors**; waking takes 1 to 2 minutes
  (the 234 MB download runs again). Starter does not sleep. Open the site 15 minutes
  before the demo either way.
- **Disk resets on every restart.** Searches, cache entries and fetched prices written
  by visitors disappear on restart. That keeps the public copy from drifting, and it
  never touches the laptop database.
- **Gemini free quota is shared** by everyone who uses the public site (scanner,
  assistant, report explainer). When it runs out, the scanner falls back to Tesseract.
- **Live PharmEasy prices are off** (`MEDFINDER_LIVE_PRICES=0`): PharmEasy often
  blocks cloud IPs and each blocked call would add up to 6 s. Stored prices and their
  dates are used, so verified savings still follow the 30-day rule. Set the
  variable `MEDFINDER_LIVE_PRICES=1` to try it.
- **Product photos** load from 1mg's servers in the visitor's browser; they may be blank.
- **Lung model** (`models/lung_xrv.onnx` + `.json`) is not in git and not on the laptop
  under `D:\MED_FINDER\models`. Without it the X-ray lung check is off; the rest of the
  scans page works.
- **Upload size**: the app accepts up to 16 MB (`MAX_CONTENT_LENGTH`); the scans page
  asks for 10 MB or less.

## If it fails on demo day

1. Open the service in the Render dashboard; "Logs" says why (build error, missing
   `MEDFINDER_DB_REPO`, bad token).
2. "Manual Deploy" or "Restart service" fixes most stuck states (2 to 5 minutes).
3. Fall back to the laptop: `venv\Scripts\python.exe -m backend.app`, open
   http://127.0.0.1:5000.
