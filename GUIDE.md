# Med Finder: the complete guide (A to Z)

This guide is for someone who has never seen this project. It explains what Med Finder
does, what it is built with, where every key is used, where the data came from, how
search and the "cheaper alternatives" list work, every page, how it is tested, and how
it was put online. Part 2 is a step-by-step setup to run it on your own computer.

Facts here were checked against the code on `main` (commit `d77040f`, 1 December 2026).
Anything that could not be checked is marked **(not verified)**.

**Contents**

1. [What Med Finder is](#1-what-med-finder-is)
2. [Run it on your computer (step by step)](#2-run-it-on-your-computer-step-by-step)
3. [Getting the medicine database](#3-getting-the-medicine-database)
4. [The technology stack](#4-the-technology-stack)
5. [API keys, secrets and settings](#5-api-keys-secrets-and-settings)
6. [Every page in the app](#6-every-page-in-the-app)
7. [How search and alternatives work](#7-how-search-and-alternatives-work)
8. [Where the data came from](#8-where-the-data-came-from)
9. [Tests and accuracy checks](#9-tests-and-accuracy-checks)
10. [How it was deployed, start to end](#10-how-it-was-deployed-start-to-end)
11. [Project layout](#11-project-layout)
12. [Troubleshooting](#12-troubleshooting)
13. [Glossary](#13-glossary)

---

## 1. What Med Finder is

Med Finder is a website about medicines sold in India. You type a medicine name (for
example "Dolo 650") and it shows:

- the product, its recorded ingredients, strength, form and price;
- other products with the **same recorded active ingredients, strength, dosage form and
  release type**, cheapest first, with honest labels on how current each price is;
- a prescription scanner, a scans page (X-ray, MRI, written reports), a disease and
  symptom guide, and a question-answer assistant.

What it is **not**: it is not medical advice, it does not decide that two medicines can be
swapped, and it does not sell anything. Every page tells the user to confirm with a doctor
or pharmacist.

It is a Flask (Python) web server that reads a SQLite database file. Locally it runs at
http://127.0.0.1:5000. A public copy runs at https://medfinder-6yjv.onrender.com.

The rules the code must never break (composition decides matching, no saving without two
current prices, restricted medicines get no alternatives, no invented content, secrets only
from the environment) are listed in [CLAUDE.md](CLAUDE.md) under "Non-negotiable rules".
The dated history of every change is in [AGENTS.md](AGENTS.md).

---

## 2. Run it on your computer (step by step)

**The whole install in order (details for each step below):**

1. Install **Python 3.12** and **Git** (and Tesseract only if you will not use a Gemini key). → 2.1
2. Clone the repository: `git clone https://github.com/RudraPatil04/Med_finder.git`, then `cd Med_finder`. → 2.2
3. Create the virtual environment: `py -3.12 -m venv venv` (Windows) or `python3.12 -m venv venv` (Mac/Linux). → 2.3
4. Install the packages: `venv\Scripts\python.exe -m pip install -r requirements.txt` (Mac/Linux: `venv/bin/python ...`). → 2.3
5. Put the database at `database/medfinder.db` (get it from the owner, see section 3). → 2.4
6. Optional: put the lung model files in `models/` (from the owner). → section 3
7. Optional: set `GEMINI_API_KEY`, then open a **new** terminal. → 2.5
8. Start the app: `venv\Scripts\python.exe -m backend.app`. → 2.6
9. Open http://127.0.0.1:5000 and search `Dolo 650`. → 2.7
10. Run the tests, then the two evals. → section 9

### 2.1 Install these first

| Tool | Version | Why | Where |
|---|---|---|---|
| Python | **3.12** (not 3.13) | runs the app | https://www.python.org/downloads/ (Windows: tick "Add python.exe to PATH") |
| Git | any recent | to clone the code | https://git-scm.com/downloads |
| Tesseract OCR | 5.x, optional | offline text reading for the prescription scanner when Gemini is not available | see below |

Why 3.12: `requirements.txt` pins `PyMuPDF==1.24.10`, which has no ready-made package for
Python 3.13, so `pip install` tries to build it from source and fails. This was tested on
1 Dec 2026: install failed on 3.13, worked on 3.12.

Tesseract (skip it if you will use a Gemini key):

- Windows: `winget install --id UB-Mannheim.TesseractOCR -e` (installs to
  `C:\Program Files\Tesseract-OCR\`, which the app finds by itself)
- Mac: `brew install tesseract`
- Ubuntu/Debian: `sudo apt install tesseract-ocr`

### 2.2 Clone the code

```bash
git clone https://github.com/RudraPatil04/Med_finder.git
cd Med_finder
```

The repository is public, so no GitHub login is needed to clone it.

### 2.3 Create a virtual environment and install packages

A virtual environment ("venv") is a private folder of Python packages for this project only.

**Windows (PowerShell or Command Prompt):**

```bat
py -3.12 -m venv venv
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Mac / Linux:**

```bash
python3.12 -m venv venv
venv/bin/python -m pip install --upgrade pip
venv/bin/python -m pip install -r requirements.txt
```

You do not need to "activate" the venv if you always call `venv\Scripts\python.exe`
(Windows) or `venv/bin/python` (Mac/Linux) as shown in this guide.

### 2.4 Put the database in place

Without the database the pages open but every search fails. Get `medfinder.db` as
described in [section 3](#3-getting-the-medicine-database) and put it here:

```
Med_finder/database/medfinder.db      (about 234 MB)
```

### 2.5 (Optional) Set a Gemini key

Only needed for the AI parts (prescription reading, X-ray/MRI/report checks, AI assistant
answers). How to get one free: [section 5.1](#51-gemini_api_key-the-only-key-you-are-likely-to-need).

**Windows, permanent for your user:**

```bat
setx GEMINI_API_KEY "paste-your-key-here"
```

`setx` only affects terminals opened **after** it runs. Close the terminal and open a new
one before starting the app. (This caught the owner out once.)

**Mac / Linux, for the current terminal:**

```bash
export GEMINI_API_KEY="paste-your-key-here"
```

(Add that line to `~/.zshrc` or `~/.bashrc` to keep it.)

**A second key for when the first one's free quota runs out** (optional). Make it in a
**different Google Cloud project** (AI Studio, "Get API key", "Create API key in new
project"): keys in the same project share one quota, so a second key there does not help.

```bat
setx GEMINI_API_KEY_2 "paste-the-second-key-here"
```

Again, open a **new** terminal afterwards. On Mac / Linux use `export GEMINI_API_KEY_2=...`.
More keys go in `GEMINI_API_KEY_3` up to `GEMINI_API_KEY_9`, or as a comma-separated list
in one variable (`"key-two,key-three"`). With no second key nothing changes.

Never put a key in a file inside this folder, never commit it, never paste it in an issue.

### 2.6 Start the app

```bat
venv\Scripts\python.exe -m backend.app        :: Windows
```

```bash
venv/bin/python -m backend.app                # Mac / Linux
```

Open **http://127.0.0.1:5000** in a browser. Stop the server with `Ctrl+C`.

`start.bat` (Windows) and `start.sh` (Mac/Linux) do the same thing and first check that the
database file exists.

Note: the server runs in Flask debug mode on `127.0.0.1` only, which is fine on your own
computer. Do not expose it to a network as it is (the cloud copy uses gunicorn instead,
see section 10).

### 2.7 Check it works

- http://127.0.0.1:5000/health should show `{"status": "Healthy", ...}`.
- Search for `Dolo 650` on the home page. You should see the product and a list of
  same-composition products with prices.

### 2.8 What was tested for this guide

On 1 December 2026, from a fresh clone on Linux with Python 3.12 and **without** the
database:

- `pip install -r requirements.txt` succeeded.
- 361 tests ran; **356 passed**. The 5 errors need data that is not in git: 4 in
  `test_disease_extras` need the database, and `test_clean` needs the original CSV.
- All pages (`/`, `/search`, `/medicine/1`, `/scanner`, `/scans`, `/disease`,
  `/assistant`, `/health`) returned 200.
- `/api/search`, `/api/search-suggestions` and `/api/cheapest` returned **500**
  (`no such table: medicines`), which is expected without the database.

Not tested for this guide: Windows and Mac installs (the owner runs it daily on Windows
with Python 3.12), and a run with the real database from a fresh clone. With the database
the owner's laptop reports 317+ tests passing and the eval targets in section 9.

---

## 3. Getting the medicine database

`database/medfinder.db` (about 234 MB) and the source CSV it was built from (about 110 MB)
are **not in git**: they are larger than GitHub allows, and `.gitignore` excludes `*.db`
and `datasets/*.csv`. There are three ways to get it.

### Option A: ask the owner to send the file (simplest)

The owner copies `D:\MED_FINDER\database\medfinder.db` to you (Google Drive, a pen drive,
WeTransfer). Put it at `Med_finder/database/medfinder.db`.

### Option B: download it from the private Hugging Face dataset

The owner keeps a copy in the **private** Hugging Face dataset `RudraPatil/medfinder-db`
(the cloud copy downloads it from there on every start). Because it is private, you can only
download it if the owner gives you access:

1. You make a free account at https://huggingface.co.
2. The owner adds you to the dataset (or to an organisation that owns it), or creates a
   **read** token and sends it to you privately. Do not share the owner's token in a chat
   that others can read; a token can be revoked at https://huggingface.co/settings/tokens.
3. Either download `medfinder.db` from the dataset's "Files and versions" tab in the
   browser while signed in, or from the project folder run:

   ```bash
   venv/bin/python -m pip install huggingface_hub
   # Mac/Linux: export HF_TOKEN="your-read-token"   Windows: set HF_TOKEN=your-read-token
   venv/bin/python -c "from huggingface_hub import hf_hub_download as d; d('RudraPatil/medfinder-db', 'medfinder.db', repo_type='dataset', local_dir='database')"
   ```

   (Windows: use `venv\Scripts\python.exe` instead of `venv/bin/python`.)

The copy on Hugging Face is the one uploaded on 1 Dec 2026; it may be older than the
owner's laptop copy. **(Not verified from here: this guide's test machine cannot reach
huggingface.co.)**

### Option C: just use the public website

If you only want to see the app, use https://medfinder-6yjv.onrender.com. It is on a free
plan, so the first visit after a quiet period can take 1 to 2 minutes (see section 10).

### Option D: rebuild from the raw dataset (not recommended)

`etl/build_database.py` builds the tables from
`datasets/India Medicines and Drug Info Dataset.csv` (the 110 MB CSV, also not in git).
After building you must run `etl/repair_ingredient_prefixes.py --apply`, re-import Jan
Aushadhi prices, and re-add listed brands. The result will not match the owner's database
exactly (prices fetched later, cached searches, added brands). Use options A to C instead.

### The trained lung model is also not in git

The X-ray page has an optional lung model (`models/lung_xrv.onnx` plus
`models/lung_xrv.json`, about 16 MB, trained by the owner in a separate folder `D:\ml_lung`).
`.gitignore` excludes `models/*.onnx` and `models/*.json`. Without these files the lung
check is simply off; the rest of the scans page works. To turn it on, get both files from
the owner and put them in `Med_finder/models/`. `onnxruntime` (in `requirements.txt`) runs it.

---

## 4. The technology stack

| Part | What it is | What it is used for here | Where in the code |
|---|---|---|---|
| Python 3.12 | programming language | everything on the server | all `.py` files |
| Flask 3.x | small Python web framework | serves the pages and the `/api/...` JSON endpoints | `backend/app.py`, `backend/routes/medicine_routes.py` |
| Jinja2 | HTML templates (comes with Flask) | the page layouts | `templates/*.html` |
| Plain JavaScript + CSS | no React, no build step | search box, results, scanner uploads, scans page | `static/js/app.js`, `static/js/scans.js`, `static/css/` |
| SQLite | a database in a single file | the medicine catalog, prices, caches | `database/medfinder.db`, opened by `backend/database.py` |
| pandas, numpy, openpyxl | data tools | building the database from the CSV (ETL) | `etl/` |
| rapidfuzz | fast fuzzy text matching | spelling tolerance when matching scanned prescription lines to medicine names | `backend/ocr_service.py` |
| requests, BeautifulSoup, lxml | web requests and HTML parsing | calling PharmEasy, DrugDB, RxNorm, Gemini; reading pages | `backend/services/` |
| Pillow | image library | cleaning up photos before reading text | `backend/ocr_service.py` |
| PyMuPDF | PDF library | reading uploaded PDF prescriptions and reports | `backend/ocr_service.py`, `backend/report_explainer.py` |
| Tesseract + pytesseract | free offline text reader (OCR) | last-resort reading of prescriptions when Gemini is not available | `backend/ocr_service.py` |
| Google Gemini (AI Studio) | Google's AI model, used over its web API | reading prescriptions, checking X-ray/MRI photos, explaining reports, optional assistant answers | `backend/ocr_service.py`, `scan_image.py`, `report_explainer.py`, `prescription_reader.py`, `ai_assistant.py` |
| ONNX Runtime | runs a trained machine-learning model | the optional lung model on the X-ray page | `backend/lung_model.py` |
| python-pptx | PowerPoint files | `generate_presentation.py` (project slides), not used by the website | root |
| gunicorn | production web server | serves the app in the cloud copy | `deploy/start_cloud.sh` (on the deploy branch, see section 10) |
| Docker | packages the app with its system tools | the cloud image (Python 3.12 + Tesseract) | `Dockerfile` (deploy branch) |
| Hugging Face dataset | file storage | private home of the 234 MB database for the cloud copy | `deploy/fetch_database.py` (deploy branch) |
| Render | web hosting | runs the public copy | Render dashboard |
| GitHub Actions | scheduled jobs on GitHub | pings the public site every 10 minutes so it does not sleep | `.github/workflows/keep-awake.yml` (deploy branch) |

Outside services the app talks to (all optional; the app still works without them):

| Service | Used for | File |
|---|---|---|
| Google Gemini API (`generativelanguage.googleapis.com`) | AI reading and explaining | `backend/ocr_service.py` and the files above |
| PharmEasy (`pharmeasy.in`) | live prices and missing products; no key; rate-limits after about 800 lookups | `backend/services/pharmeasy_service.py`, `live_price_refresh.py` |
| DrugDB (`drugdb.in`) | catalog lookup when a name is not in the local database | `backend/services/drug_catalog_service.py`, `india_medicine_api.py` |
| RxNorm (`rxnav.nlm.nih.gov`, US National Library of Medicine) | last fallback for unknown names (names only, never treated as a verified composition) | `backend/services/external_api_service.py` |
| DrugSetu (`api.drugsetu.com`) | background filling of missing composition/pack/MRP; trial key used up | `backend/services/drugsetu_service.py`, `enrichment_worker.py` |
| 1mg image server (`onemg.gumlet.io`) | product photos, loaded by the visitor's browser | `backend/services/image_lookup.py` |
| Google Cloud Vision | second OCR option; **not used** (needs a prepayment) | `backend/ocr_service.py` |
| MedlinePlus (US National Library of Medicine) | source of the disease guide text (paraphrased, stored in `backend/data/medlineplus_conditions.json`) | `etl/import_medlineplus_topics.py` |

---

## 5. API keys, secrets and settings

All keys and settings are **environment variables**. None is stored in the code or in git.
Only names are listed here, never values.

### 5.1 `GEMINI_API_KEY`: the only key you are likely to need

- **What**: a free Google AI Studio key.
- **How to get it**: sign in at https://aistudio.google.com with a Google account, open
  "Get API key", create a key. The free tier has a daily limit; no card is needed.
- **Where it is used**:
  - `backend/ocr_service.py`: reading prescriptions on `/scanner` (order: Gemini, then
    Google Vision if its key is set, then Tesseract).
  - `backend/scan_image.py` + `backend/report_explainer.py`: the X-ray, MRI and report
    boxes on `/scans` (also reads a prescription uploaded there, via
    `backend/prescription_reader.py`).
  - `backend/ai_assistant.py`: AI answers on `/assistant`, only if
    `MEDFINDER_AI_ASSISTANT=1` is also set.
- **Without it**: the scanner uses Tesseract (weaker, printed text only); the scans page
  says "AI is off on this computer" and cannot check photos, but a typed or pasted report
  and the written guide still work; the assistant gives its rule-based answers. Search,
  alternatives, prices and the disease guide do not need it.
- **Extra keys**: `GEMINI_API_KEY_2` up to `GEMINI_API_KEY_9`; each may also hold a
  comma-separated list. When Google answers 429 / "RESOURCE_EXHAUSTED" on every model for
  one key, the same request is retried with the next key, and the used-up key rests for an
  hour (`ocr_service.py`, `GEMINI_KEY_VARIABLES`, `_gemini_keys`). This covers every Gemini
  caller: the prescription scanner, the X-ray/MRI/report boxes on `/scans`, and the
  assistant. Only when every key fails does the existing fallback take over (Vision, then
  Tesseract for prescriptions; the "AI busy / not available" message on `/scans`; rule-based
  answers in the assistant). A rejected key (400/401/403) also hands over to the next one.
  Logs name keys only by variable (for example `GEMINI_API_KEY_2`), never the key itself.
  Each key must come from its own Google Cloud project (see 2.5).
- **Model choice** (optional): `GEMINI_MODEL`, `GEMINI_REPORT_MODEL`,
  `GEMINI_ASSISTANT_MODEL`. Defaults are `gemini-flash-latest`, `gemini-3.5-flash` and
  `gemini-flash-lite-latest`, tried in turn when one is unavailable.

### 5.2 Other keys (you can ignore these)

| Variable | Used in | What happens without it |
|---|---|---|
| `GOOGLE_VISION_API_KEY` | `backend/ocr_service.py` | Vision is skipped (the owner decided not to use it: Google Cloud wanted a Rs 1,000 prepayment) |
| `DRUGDB_API_KEY` | `backend/services/drug_catalog_service.py`, `india_medicine_api.py` | DrugDB is called without a key, or skipped |
| `DRUGSETU_API_KEY` | `backend/services/drugsetu_service.py` | background enrichment is off (the 100-request trial is used up) |

### 5.3 On/off switches (no secrets)

| Variable | Default | Effect |
|---|---|---|
| `MEDFINDER_LIVE_PRICES` | on (`1`) | `0` stops fetching live PharmEasy prices when a medicine page opens (`backend/services/live_price_refresh.py`) |
| `MEDFINDER_PRICE_ENRICHMENT` | on | `0` stops saving a PharmEasy price for a product that has none (`price_enrichment_service.py`) |
| `MEDFINDER_SCAN_LIVE_CATALOG` | on | `0` stops online lookups for scanned names not in the local catalog (`ocr_service.py`) |
| `MEDFINDER_AI_ASSISTANT` | **off** | `1` lets the assistant use Gemini (needs `GEMINI_API_KEY`) |
| `MEDFINDER_AI_REPORTS` | on | `0` turns off Gemini on the scans page |
| `MEDFINDER_LUNG_MODEL` | uses `models/lung_xrv.onnx` if present | path to another `.onnx` file, or `0` to turn the lung model off |
| `TESSERACT_CMD` | auto-detect | full path to `tesseract` if it is not found by itself |

### 5.4 Cloud-only settings (Render)

Set in the Render dashboard, under the service's "Environment". Read by files on the
deploy branch (section 10).

| Variable | Secret? | Used for |
|---|---|---|
| `HF_TOKEN` | **yes** | read token for the private Hugging Face dataset; `deploy/fetch_database.py` |
| `MEDFINDER_DB_REPO` | no | `RudraPatil/medfinder-db` |
| `MEDFINDER_DB_FILE` | no | file name in the dataset (default `medfinder.db`) |
| `GEMINI_API_KEY` | **yes** | same as 5.1 |
| `GEMINI_API_KEY_2` | **yes** | optional second key (own Google Cloud project), used when the first key's quota runs out; add it with "Add Environment Variable", save, and let Render redeploy |
| `MEDFINDER_LIVE_PRICES` | no | set to `0` in the Dockerfile: PharmEasy often blocks cloud servers |
| `PORT` | no | set by Render; gunicorn listens on it |
| `MEDFINDER_THREADS` | no | gunicorn threads (default 8) |

GitHub (repository Settings, Secrets and variables, Actions, **Variables**):
`MEDFINDER_PUBLIC_URL` optionally overrides the URL the keep-awake job pings.

---

## 6. Every page in the app

| Address | Page | What it does | Needs |
|---|---|---|---|
| `/` | Home | search box with suggestions as you type, popular medicines | database |
| `/search?q=...` | Search results | matching products, best match first | database |
| `/medicine/<id>` | Medicine detail | product facts, price and its date, same-composition products cheapest first, "Buy on 1mg" (a name + strength search on 1mg), a Google Maps "pharmacies near me" button, common uses of the ingredients | database; live prices from PharmEasy (optional) |
| `/scanner` (also `/scan`) | Prescription scanner | upload a photo or PDF; reads the medicine lines, matches each to the catalog, asks you to confirm, flags lines it could not match instead of guessing; uploads are deleted after reading | database; Gemini key or Tesseract |
| `/scans` (also `/mri`, `/scan-reports`) | Scans and reports | three boxes: **X-ray** (Gemini looks for a possible fracture or lung problem and shows a sourced condition card; optional lung model for chest X-rays), **MRI** (same idea: disc, ligament, brain findings), **Scan report** (paste or upload a written radiology report, or a prescription, and get it explained in plain words). Always says it is not a diagnosis. Also has a written guide to X-ray, CT, MRI and ultrasound | Gemini key for photo checks; lung model optional |
| `/disease` (also `/disease-guidance`) | Disease and symptom guide | type a symptom or condition (typos tolerated), get a plain explanation from MedlinePlus, when to see a doctor, urgent-care warnings (for example heart attack signs), and over-the-counter products from the catalog where that is appropriate | `backend/data/medlineplus_conditions.json` (in git); database for products |
| `/assistant` | Assistant | ask about a medicine; answers come only from the catalog; never doses, never "same medicine" | database; Gemini optional |
| `/health` | Health check | returns `{"status": "Healthy"}`; used by Render and the keep-awake job | nothing |

The JSON endpoints behind these pages are all under `/api/` in
`backend/routes/medicine_routes.py` (for example `/api/search`, `/api/substitutes/<id>`,
`/api/ocr`, `/api/scan-report`, `/api/disease`, `/api/assistant`).

---

## 7. How search and alternatives work

### Search, in plain words

1. The query is cleaned (lower case, spacing, words like "tablet" and units separated).
2. The local database is searched by product name and brand, by a pre-normalised search
   column (`search_norm`, with an index), and by single-ingredient composition (so
   "paracetamol 650" finds paracetamol 650 mg products).
3. `backend/services/search_ranking.py` orders the results (exact brand first, then
   strength and form agreement) and corrects spelling from a vocabulary built at start-up.
4. Only if nothing is found locally does it ask DrugDB, then PharmEasy, then RxNorm, and
   save what it finds (`backend/services/medicine_service.py`, cached in `api_search_cache`).

### Alternatives, in plain words

Two products are listed together **only** when their recorded active ingredients and
ingredient strengths are the same, and their product strength, dosage form (tablet,
syrup...) and release type (normal vs extended release) agree. Similar names never count.
This lives in `backend/recommendation_service.py`.

Some medicines get **no alternatives at all** on purpose (`restricted_reason()` in
`backend/medicine_data.py`): narrow-therapeutic-index drugs such as warfarin,
levothyroxine and lithium, injections, inhalers, and modified-release products.

### Prices and savings, in plain words

- Prices are compared per unit (per tablet, per ml), using the pack size.
- A **saving** ("Save X%") is shown only when **both** prices were checked within the last
  30 days (`PRICE_MAX_AGE_DAYS = 30` in `backend/services/medicine_service.py`).
- Otherwise the price is labelled "Catalog price (unverified)". Where the owner approved
  it, an **estimated** saving from catalog prices is shown with a dashed "Est. save X%"
  badge, never mixed with verified savings.
- Jan Aushadhi (government generic store) prices are shown as reference prices when the
  composition matches.
- The app never says two products are interchangeable: it always says to confirm with a
  doctor or pharmacist.

---

## 8. Where the data came from

| Data | Source | How it got in | Size |
|---|---|---|---|
| Medicine catalog | "India Medicines and Drug Info Dataset" CSV (public dataset; exact download source **not verified**) | `run_etl.py` = `etl/load_dataset.py` → `clean_dataset.py` → `extract_fields.py` → `build_database.py` | about 348,000 products, 453,000 ingredient rows |
| Ingredient fixes | manufacturer names stuck inside ingredient names | `etl/repair_ingredient_prefixes.py --apply` (applied: 6,118 products fixed) | |
| Missing compositions | DrugSetu and the CSV | `etl/backfill_compositions.py` (resumable) | about 78% of products have a complete composition |
| Jan Aushadhi prices | PMBJP product list (janaushadhi.gov.in) | `etl/import_jan_aushadhi.py --pdf <file> --edition ... --edition-date ...`; current import dated 16 Nov 2026 | about 1,700 list prices |
| Live listing prices | PharmEasy | on demand when a page opens, or `etl/refresh_listing_prices.py` for a few medicines | |
| Missing well-known brands | PharmEasy | `etl/check_coverage.py` finds names search misses (`--misses`), `--add --apply` saves them (backs up first); `etl/add_listed_brands.py` adds a fixed list | |
| Placeholder prices | Rs 1 prices in the CSV | `etl/clear_placeholder_prices.py --apply` so the UI says "Price not available" | |
| Product photos | 1mg | `etl/prefill_images.py --apply` for popular medicines; the image URL is stored, the picture loads from 1mg | |
| Disease guide | MedlinePlus health topics XML (public domain) | `etl/import_medlineplus_topics.py` → `backend/data/medlineplus_conditions.json` (in git) | |

Database tables (all in `database/medfinder.db`): `medicines` (one row per product),
`medicine_ingredients` (one row per ingredient), `reference_prices` (Jan Aushadhi),
`api_search_cache` (cached lookups), `backfill_state` (backfill progress).

Every ETL script that changes data has a dry run by default and needs `--apply`. **Back up
the database file before running any of them.** `etl/build_database.py` deletes and
rebuilds the main tables.

---

## 9. Tests and accuracy checks

### Unit tests (no internet, no keys needed)

```bat
venv\Scripts\python.exe -m unittest discover -p "test_*.py"
```

(Mac/Linux: `venv/bin/python -m unittest discover -p "test_*.py"`.)

There are 361 tests in the `test_*.py` files at the repository root. Expect `test_clean` to
error (it needs the original CSV); 4 tests in `test_disease_extras` also need the database.

### Accuracy evals (need the real database)

```bat
venv\Scripts\python.exe -m eval.search_eval all
venv\Scripts\python.exe -m eval.alternatives_eval
```

| Eval | What it measures | Target (last measured 1 Dec 2026) |
|---|---|---|
| `eval.search_eval all` | does the right product come first for 72 known queries, plus 51 held-out queries | **97.2%** top-1 and **96.1%** held-out |
| `eval.alternatives_eval` | of the alternatives shown, how many truly have the same composition (precision), and how many of the real ones are found (recall), on 59 medicines | **100%** precision, **99.6%** recall |

Run both after any change to search or matching; a drop below these numbers means the
change broke something. Neither eval writes to the database or calls the internet.

---

## 10. How it was deployed, start to end

### 10.1 The owner's laptop (main copy)

- Code at `D:\MED_FINDER` on Windows, Python 3.12 venv in `venv\`.
- Started with `venv\Scripts\python.exe -m backend.app` → http://127.0.0.1:5000.
- `GEMINI_API_KEY` is a Windows user variable (so open a new terminal after changing it).
- **Port 5001** is the owner's second, laptop-only copy: a separate folder
  `D:\MED_FINDER_scans` used to try the new scans page without touching the demo copy on
  5000. It is started by a `start-scans.bat` that is **not in git**, and both copies share
  the same database file. You do not need it: on your computer, one copy on port 5000
  is all there is. (Details from project notes; **not verified** from the repository.)

### 10.2 The public copy (Render + Hugging Face)

The deploy files are on branch `claude/project-thread-wk24ga`, in **pull request #6**, which
was still open on 1 Dec 2026. Once it is merged they will be on `main` with their own guide
at `deploy/README.md`. The steps that were taken:

1. **Database storage.** Hugging Face Docker Spaces turned out to need a paid plan, so
   Hugging Face is used only to store the database: a **private dataset**
   `RudraPatil/medfinder-db` holding `medfinder.db`, plus a **read** token.
2. **Container.** `Dockerfile` (repo root on that branch): Python 3.12 slim, installs
   Tesseract, `requirements.txt` and `deploy/requirements-cloud.txt` (gunicorn,
   huggingface_hub), sets `MEDFINDER_LIVE_PRICES=0`, runs `deploy/start_cloud.sh`.
3. **Start-up.** `start_cloud.sh` runs `deploy/fetch_database.py` (downloads the database
   from the private dataset using `HF_TOKEN` and `MEDFINDER_DB_REPO`; stops with a clear
   error if it cannot), then starts `gunicorn wsgi:app` with 1 worker and 8 threads.
   One worker keeps all SQLite writes in one process. `wsgi.py` is the production entry point.
4. **Render.** Signed in with GitHub at https://dashboard.render.com → New → Web Service →
   `RudraPatil04/Med_finder`, branch `claude/project-thread-wk24ga`, language Docker,
   region Singapore, plan **Free**. Environment variables from section 5.4. Health check
   path `/health`. Live at **https://medfinder-6yjv.onrender.com**.
5. **Updates.** Code: push to the branch, then "Manual Deploy" in Render. Data: upload a new
   `medfinder.db` to the dataset, then "Restart service".
6. **Keep-awake.** `.github/workflows/keep-awake.yml` requests `/health` and one search
   every 10 minutes. GitHub only runs scheduled jobs from the default branch, so it starts
   working once PR #6 is merged into `main`. GitHub can delay these runs.

### 10.3 Free plan limits

- The free plan **sleeps after 15 minutes** with no visitors. Waking takes 1 to 2 minutes
  because the 234 MB database is downloaded again; the first search after waking was
  measured at 74 s, later ones 2 to 4 s. The paid Starter plan ($7/month) does not sleep
  (about 0.6 s per search).
- The disk resets on every restart: searches and prices saved by visitors are lost, and the
  laptop database is never touched.
- The Gemini free quota is shared by every visitor.
- Live PharmEasy prices are off in the cloud; stored prices and their dates are used.
- The lung model is not in the cloud copy (not in git).
- Product photos load from 1mg and may be blank.

### 10.4 Demo-day checklist

1. 30 minutes before: on the laptop, open a **new** terminal, start the app, search one
   medicine (PharmEasy has blocked the laptop before; if prices are slow, start with
   `set MEDFINDER_LIVE_PRICES=0`).
2. 15 minutes before: open https://medfinder-6yjv.onrender.com and search once to wake it.
3. If the public site fails: Render dashboard → the service → "Logs" shows why; "Manual
   Deploy" or "Restart service" fixes most stuck states (2 to 5 minutes).
4. If all else fails, use the laptop copy at http://127.0.0.1:5000.
5. Avoid Ciplox/Cifran in a demo: those rows are wrongly recorded as ofloxacin in the source data.

---

## 11. Project layout

```
Med_finder/
├── backend/
│   ├── app.py                  the web app: page routes, /health (start here)
│   ├── routes/medicine_routes.py   every /api/... endpoint
│   ├── services/               search, ranking, prices, PharmEasy/DrugDB/RxNorm clients, caches
│   ├── recommendation_service.py   same-composition alternatives and price labels
│   ├── medicine_data.py        parsing compositions, restricted medicines
│   ├── ocr_service.py          prescription reading (Gemini → Vision → Tesseract)
│   ├── scan_image.py, scan_guide.py, scan_conditions.py, report_explainer.py,
│   │   prescription_reader.py, lung_model.py    the /scans page
│   ├── disease_service.py, medlineplus_guides.py, emergency.py, data/   the disease guide
│   ├── assistant_service.py, ai_assistant.py   the assistant
│   ├── config.py, database.py  paths and the SQLite connection
├── templates/                  HTML pages (Jinja2)
├── static/                     JavaScript, CSS, icons
├── etl/                        scripts that build and repair the database
├── eval/                       search and alternatives accuracy checks
├── database/                   PUT medfinder.db HERE (234 MB, not in git)
├── datasets/                   source CSV/PDF go here (not in git; only needed to rebuild)
├── models/                     PUT lung_xrv.onnx + lung_xrv.json HERE (optional, not in git)
├── uploads/, reports/          temporary files the app writes (not in git)
├── venv/                       your virtual environment, made in step 3 (not in git)
├── deploy/                     cloud deploy files: fetch_database.py, start_cloud.sh,
│                               requirements-cloud.txt, README.md (arrive with PR #6)
├── Dockerfile, wsgi.py, .github/workflows/keep-awake.yml   also from PR #6 (cloud only)
├── test_*.py                   unit tests
├── requirements.txt            Python packages
├── start.bat / start.sh        start scripts
├── CLAUDE.md                   current state and rules (for AI coding sessions and humans)
├── AGENTS.md                   dated changelog with measurements
└── app.py (root)               OLD first version: do not run or extend; use backend/app.py
```

---

## 12. Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `pip install` fails on **PyMuPDF** | Python 3.13 or newer | install Python 3.12 and recreate the venv (`py -3.12 -m venv venv`) |
| `ModuleNotFoundError: No module named 'flask'` (or rapidfuzz...) | packages went into another Python | run with `venv\Scripts\python.exe`, not plain `python`; re-run the install step |
| Searches return an error, page shows nothing; log says `no such table: medicines` | no database, or an **empty** `database/medfinder.db` | put the real 234 MB file in `database/`. Starting the app or tests without it creates an empty 0-byte `medfinder.db`: replace it |
| "AI is off on this computer" on /scans, or the scanner says Gemini was skipped | `GEMINI_API_KEY` not visible to this terminal | set it (section 2.5), then open a **new** terminal and start again |
| Scanner gives poor results without a key | Tesseract reads printed text only, not handwriting | use a Gemini key |
| "Tesseract OCR is not installed on the server" | Tesseract not installed or not found | install it (section 2.1) or set `TESSERACT_CMD` to its full path |
| Gemini errors 429 / "quota" | free daily limit used up | wait (resets daily), or add `GEMINI_API_KEY_2` from another Google project (section 2.5; on Render, section 5.4). The log then shows "switching to GEMINI_API_KEY_2" |
| Medicine pages slow, prices not updating | PharmEasy rate-limits (HTTP 405) after about 800 lookups | start with `MEDFINDER_LIVE_PRICES=0`; stored prices are used |
| "Address already in use" / port 5000 busy | another copy is running (on Mac, AirPlay Receiver uses port 5000) | stop the other copy, or turn off AirPlay Receiver in System Settings |
| Public site takes 1 to 2 minutes | Render free plan was asleep | wait; open it 15 minutes before you need it |
| X-ray page has no lung result | lung model files not in `models/` | get them from the owner (section 3) |
| Product photos are blank | they load from 1mg's servers | nothing to fix; prices and data still work |

---

## 13. Glossary

- **Active ingredient / composition**: the chemical that does the work (for example
  paracetamol 650 mg). Composition is the list of active ingredients with strengths.
- **Brand / generic**: a brand name (Dolo 650) vs the ingredient name (paracetamol). Many
  brands can share one composition at different prices.
- **Dosage form**: tablet, capsule, syrup, cream, injection...
- **Release type**: normal vs modified release (SR, ER, CR: the drug is released slowly).
  Different release types are never compared.
- **Narrow therapeutic index (NTI)**: medicines where a small difference in dose matters
  (warfarin, levothyroxine, lithium); the app shows no alternatives for them.
- **Jan Aushadhi / PMBJP**: the Government of India's generic medicine scheme and its stores;
  its list prices are used as reference prices.
- **MRP**: Maximum Retail Price printed on Indian medicine packs.
- **Verified saving**: a saving computed from two prices both checked in the last 30 days.
- **Estimated saving**: a difference of catalog prices that are older; labelled as an estimate.
- **OCR**: Optical Character Recognition, reading text from an image.
- **Gemini / AI Studio**: Google's AI model and the website that gives free API keys for it.
- **ONNX**: a file format for trained machine-learning models; ONNX Runtime runs them.
- **SQLite**: a database stored in one file, no server needed.
- **ETL**: Extract, Transform, Load: scripts that turn the raw CSV into the database.
- **venv**: a Python virtual environment, a private set of packages for one project.
- **Environment variable**: a named setting given to a program by the operating system,
  used here for keys so they never sit in the code.
- **Eval**: an accuracy check against a fixed list of known answers.
- **Top-1**: the right answer is the first result.
- **Precision / recall**: of what was shown, how much was right / of what exists, how much was shown.
- **Gunicorn**: a production web server for Python apps.
- **Docker**: a way to package an app with everything it needs to run anywhere.
- **Render**: the hosting service running the public copy.
- **Hugging Face dataset**: a file store on huggingface.co, used privately for the database.
- **Keep-awake**: a scheduled GitHub job that visits the site so the free plan does not sleep.
- **Health check**: the `/health` address a host calls to see if the app is up.
- **Pull request (PR)**: a proposed change on GitHub, merged into `main` when approved.
