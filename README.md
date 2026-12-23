# GridPulse AI: Unified Storm & Municipal Intelligence
*(Featuring the **CivicSync** Citizen App)*

**Closed-Loop Structured Intelligence for Electric-Grid Storm Outages & Municipal 311 Infrastructure**

**GridPulse AI** pairs an operator-facing municipal & grid intelligence command center with the resident-facing **CivicSync Citizen App** across **Electricity**, **Road Maintenance**, **Traffic Infrastructure**, and **Water Services** in a single, explainable six-stage lifecycle:

```text
1. DETECT  ──▶  2. ANALYZE  ──▶  3. PREDICT  ──▶  4. INFORM  ──▶  5. VERIFY  ──▶  6. LEARN
```

Residents report once in plain language—online, queued offline during storms, by voice/photo, via 1-tap neighbor confirmation, or over 1-bar 2G/SMS—while operators manage regional St. Louis City & West County crew dispatch, explainable AI triage, quality-gated alerts, citizen-verified ticket closure, and continuous feedback theme analysis from one shared platform.

> **Demonstration & Safety Notice:** GridPulse AI (featuring the CivicSync Citizen App) is a local prototype built for the Presidential SI Challenge. It does **not** contact 911, Ameren Missouri, the City of St. Louis Citizens' Service Bureau, or any live utility dispatcher. All real-world benchmarks use public historical St. Louis 311 records; live reports and crew rosters use fictional/simulated data stored locally in `GridPulse.sqlite3`.

---

## Quickstart

### 1. Install Dependencies
Requires **Python 3.10+** (on Windows, use `py` if `python` points to the Microsoft Store alias):

```powershell
py -m pip install -r requirements.txt
```

### 2. Seed the Connected St. Louis & West County Demo Scenario
Populates 10 regional crew depots (`E1`–`W2`), 6 active prioritized incident clusters (storm downed power line, hospital-corridor water main break, deduplicated school-zone pothole pair, dark corridor signal, reopened failed repair, and a category-conflict human-review case), and 15 verified historical reports with citizen feedback:

```powershell
py seed_demo.py
```

*(You can also reset this scenario anytime in 1 click using the **`⚡ Storm Demo`** button in the mobile header or **`Load Sample Storm Surge Demo`** in the Streamlit sidebar.)*

### 3. Run Both Applications
Open two terminals in this folder so both servers share `GridPulse.sqlite3` (or set `GRIDPULSE_MOBILE_DB`):

**Terminal 1 — CivicSync Citizen App & GridPulse FastAPI Backend (`http://127.0.0.1:8000`):**
```powershell
py -m uvicorn mobile_api:app --host 127.0.0.1 --port 8000
```

**Terminal 2 — GridPulse AI Operations & Intelligence Center (`http://localhost:8501`):**
```powershell
py -m streamlit run app.py
```

### 3a. Install and Test CivicSync on an Android Phone (USB)
The citizen app is an installable PWA; no APK or native app build is required. For a private phone test, keep the API bound to the computer only and use Android Debug Bridge (ADB) USB reverse forwarding:

1. Install Android Platform Tools, enable **Developer options → USB debugging** on the phone, connect it by USB, and approve the computer prompt.
2. In PowerShell, start the API with a separate throwaway test database:
  ```powershell
  $env:GRIDPULSE_MOBILE_DB = "$env:TEMP\civicsync-android-test.sqlite3"
  py -m uvicorn mobile_api:app --host 127.0.0.1 --port 8000
  ```
3. In a second PowerShell window, forward the port and confirm the phone is connected:
  ```powershell
  adb devices
  adb reverse tcp:8000 tcp:8000
  ```
4. Open **http://localhost:8000** in Chrome on the Android phone. Use the app’s **Install** button if Chrome offers it, or Chrome’s menu → **Install app** / **Add to Home screen**, then launch CivicSync from its new home-screen icon.
5. Test a made-up report, GPS/camera permission prompts, live tracking, and the Offline → Online queue. Keep the USB cable attached and the API terminal running during the session.

This setup intentionally does not expose the unauthenticated demo API to the Wi-Fi network or internet. Do not use real addresses, names, photos, or other personal information. For multiple devices away from USB, use a protected staging environment with authentication and HTTPS—not a public tunnel to this demo server.

### 3b. Build the Android APK
The APK wraps the existing citizen interface in a Capacitor Android WebView; the FastAPI backend remains on the computer. Building requires **Android Studio / Android SDK Platform 35 + Build Tools**, **JDK 21**, and **Node.js 22+**. Install Android Studio and accept the Android SDK licenses through its setup wizard, then from the repository root:

```powershell
npm install
npm run android:build
```

The debug APK is written to `android\app\build\outputs\apk\debug\app-debug.apk`. To install over USB, start the disposable-database API as shown above, then run:

```powershell
adb devices
adb reverse tcp:8000 tcp:8000
adb install -r android\app\build\outputs\apk\debug\app-debug.apk
```

The phone can then launch **CivicSync** from its app drawer. The APK’s debug configuration calls the computer at `127.0.0.1:8000` through ADB reverse forwarding. Cleartext/mixed-content access is allowed only in the debug APK and restricted to localhost; do not make a release build from this test configuration or publish the unauthenticated API.

### 4. Run Tests & Reproducible Benchmarks
```powershell
py -m unittest -v          # 120 automated unit & integration tests
py run_checks.py           # Runs all tests, evaluations, 170-report journey sim & headless UI check
```
Add `--pdf` to `run_checks.py` to rebuild `proposal/CivicSync_AI_Proposal.pdf` (verifying the 11-page / 30 MB competition limit) and `--zip` to package a clean submission archive via `make_submission_zip.py`.

---

## Six-Stage SI Architecture

### 1. DETECT — Multimodal, Storm-Resilient Citizen Intake (`mobile/`, `mobile_api.py`, `safety.py`)
- **Effortless Multimodal Input:** Supports plain-language typing, hands-free **Web Speech API voice dictation** (`🎙️ Speak`), client-compressed **hazard photo attachments** (`📷 Photo` + 1-click sample storm snapshot), optional service tiles (`Auto-AI`, `Power`, `Roads`, `Signals`, `Water`), and local **St. Louis / West County intersection typeahead** (`GET /api/landmarks`).
- **Offline Reverse-Geocoding (`GET /api/geocode`):** Resolves browser GPS coordinates (and desktop demo fallbacks) to real regional street intersections (such as *Baxter Rd & Clayton Rd, Chesterfield*) rather than storing literal `"My current location"` placeholders, ensuring every report plots accurately on operator maps.
- **1-Tap Neighbor Confirmation (`POST /api/reports/{id}/confirm`):** Displays active nearby outages at the top of the citizen screen so neighbors can tap **`🙋 I'm affected (+1)`** with zero typing, immediately updating household impact estimates and dispatch priority.
- **Storm Offline Outbox & 2G/SMS Fallback:**
  - Clicking **`Online` ↔ `Offline · Queued`** simulates storm cell-tower loss: reports and photos cache locally in `localStorage`, run client-side 911 hazard checks offline, and auto-sync upon reconnection.
  - **`POST /api/sms`** ingests `<problem> @ <location>` text messages for low-bandwidth 1-bar 2G networks and returns a `≤160`-character triage and crew-ETA reply.
- **Real-Time 911 Hazard Intercept (`safety.py`):** Deterministic, explainable rules check keystrokes *before* submission (`POST /api/safety`) for downed/sparking lines, gas odors, fire/smoke, injuries, vehicle flooding, and sinkholes/collapses—respecting negations (`"no smoke"`, `"don't smell gas"`) and safe compounds (`"fire hydrant"`).

### 2. ANALYZE — Explainable NLP, Deduplication & Vulnerability Priority (`classifier.py`, `duplicates.py`, `impact.py`)
- **Explainable Text Classifier (`classifier.py`):** Trains in memory (~1 s) from `classifier_data.py` (689 seeded synthetic training examples across 12 incident types) using a `FeatureUnion` of **word 1–2 gram TF-IDF** (for human-readable token attributions) and **character `char_wb` 3–5 gram TF-IDF** (for panicked typos such as `"transfomer"` or `"electricty"`) fed into regularized **Logistic Regression**.
  - Outputs incident type, service department, calibrated confidence, top supporting words, and top-3 alternatives.
  - **Human-Review Guardrail:** Reports below `45%` confidence—or where the model confidently disagrees with a citizen-selected service tile—are routed to human review and **hold automatic crew dispatch** so the wrong truck is never rolled.
- **Multi-Signal Duplicate Detection (`duplicates.py`):** Scores open reports within 30 days using `0.45 × place + 0.35 × wording + 0.20 × type`, combining GPS haversine distance (`1.0` within 60 m, `0.0` beyond 300 m) or normalized street/ordinal parsing (`"Birch St & 9th"` = `"Birch Street and 9th Street"`) with character n-gram cosine similarity. Untyped reports must also pass `UNTYPED_MIN_WORDING = 0.50` to prevent cross-service false links. Duplicates are presented with evidence and never merged silently.
- **Spatial Incident Grouping & Vulnerability Scoring (`impact.py`):**
  - Groups related open reports (600 m / 12 h window for area outages; 150 m / 30 d window for point defects) via union-find.
  - Computes an explainable **0–100 Priority Score** (`Critical ≥ 75`, `High ≥ 55`, `Medium ≥ 35`, `Low < 35`): base type severity + **`+30` emergency wording** + **`+15` Critical Infrastructure Proximity** (within 450–500 m of regional hospitals/dialysis centers, school zones, or senior cooling centers) + up to `+25` for multi-report volume + up to `+20` for estimated affected households (`reports / 0.50`) + up to `+10` for hours open.

### 3. PREDICT — Regional Crew Routing, Dual 311 Repair Windows & Quality Gate (`impact.py`, `repair_history.py`, `experience.py`, `integration.py`)
- **Queue-Aware Regional Crew Dispatch (`impact.py`):** Assigns 10 simulated crews across **St. Louis City & West County depots** (*Chesterfield Substation, Town & Country Depot, Downtown Grid, Ballwin Yard, Maryland Heights Base, Midtown Operations, I-64/I-270 Hub, Grand Center Hub, Creve Coeur Plant, South City Plant*) in priority order using crew availability + 10 min dispatch + `1.3×` haversine road-winding distance at 30 km/h.
- **Dual-Quantile Real St. Louis 311 Repair Windows (`repair_history.py`, `experience.py`, `evaluate_predict.py`):**
  - Built from public City of St. Louis CSB (311) closure archives (`stl311.py`, `data/repair_history_311.json`, mapping 22 city problem codes across 10 municipal incident types; electricity falls back to synthetic history).
  - Surfaces **both** the actionable **25th–75th percentile Typical IQR Window** (e.g., *1.7 hr – 3.1 days* for water main breaks; *4.4 – 22.4 days* for potholes in 2025) **and** the **10th–90th percentile 80% Worst-Case Planning Bound** to handle heavy administrative closure tails honestly. Estimates are withheld whenever `< 20` historical samples exist.
- **800-Household Spatial Outage Simulator & Correlation Quality Gate (`integration.py`, `correlation.py`, `prediction.py`):**
  - Evaluates spatial outage clustering across 6 reproducible scenarios (`mixed`, `widespread`, `delayed`, `nearby`, `missing`, `high_noise_sparse`).
  - At the calibrated `350 m` radius, Seed 42 (`mixed`) passes the **Correlation Quality Gate** (`Detection Precision/Recall ≥ 95%`, `Grouping F1 ≥ 90%`, `Merge/Split ≤ 5%`) with **100% Grouping F1** and **1.2 min Crew ETA MAE**. Noisy or overlapping scenarios trigger `Fail (Guarded)`, automatically withholding numerical household counts, unverified ETAs, and premature restoration messages.

### 4. INFORM — Actionable Safety Guidance & Live Status (`mobile/app.js`, `communication.py`)
- Displays a 5-stage visual progress tracker (`Received → Assessed → Repair scheduled → In progress → Verified`), deduplicated audit logs, water-potability safety notices on all water updates, and dynamic **"What To Do Right Now"** resident safety cards (35-ft downed-wire clearance, blackout surge protection, boil-water precautions, Missouri 4-way stop rules for dark traffic signals).

### 5. VERIFY — Citizen-Confirmed Resolution (`mobile_api.py`)
- Operators cannot mark an incident `Verified` without explicit confirmation, and a work order is **never** permanently closed until the resident answers *"Did this repair actually solve the problem?"*.
- Answering **"No, still broken"** automatically reopens the ticket to **`Follow-up`** for priority re-dispatch; confirming **"Yes, fixed"** locks the completed lifecycle against accidental edits.

### 6. LEARN — Feedback Theme Mining & Holdout Calibration (`feedback_themes.py`, `learning.py`)
- **Citizen Feedback Themes (`feedback_themes.py`):** Groups verified resident comments and ratings into explainable operational themes (*slow or missing updates*, *not actually fixed*, *repeated or duplicate reports*, *wrong estimate*, *safety concern*, *water safety*, *positive*) with concrete operator recommendations—displayed without duplicate comment rows on the dashboard.
- **Offline Holdout Calibration (`learning.py`):** Fits reporting-rate and ETA-bias parameters on training seeds `100–109` and validates out-of-sample on holdout seeds `200–209`, requiring explicit operator approval before applying improved ETA offsets.

---

## Reproducible Quantitative Benchmarks

Every metric displayed in the **AI Performance** dashboard section and written proposal is produced by a standalone script in this repository:

| Pipeline Stage | Benchmark & Dataset | Simpler Baseline | CivicSync AI | Script |
| :--- | :--- | :---: | :---: | :--- |
| **2 · Analyze** | Incident classification (120 held-out reports, 12 types; zero train overlap) | `14.2%` *(keyword rules)* | **`91.7%`** *(`97%` precision when auto-routed)* | `py evaluate_ai.py` |
| **2 · Analyze** | External formal wording (30 City of St. Louis 311 descriptions, 10 types) | `20.0%` *(keyword rules)* | **`60.0%`** *(`73.3%` top-1 without review gate)* | `py evaluate_ai.py` |
| **2 · Analyze** | Duplicate recall (28 held-out street/wording variation pairs) | `21.4%` *(exact address)* | **`100.0%`** *(`100%` precision on test pairs)* | `py evaluate_duplicates.py` |
| **2 · Analyze** | Duplicate precision in 170-report interleaved journey simulation | `72.0%` *(before untyped guard)* | **`93.0%`** *(`82%` recall)* | `py simulate_journeys.py` |
| **3 · Predict** | Out-of-sample 80% repair-window coverage on **19,527 real 2025 St. Louis 311 closures** (trained on 2024) | `11.1%` *(synthetic history)* | **`77.7%`** *(target ~`80%`, paired with 25–75% IQR)* | `py evaluate_predict.py` |
| **3 · Predict** | Spatial outage clustering on Seed 42 (`mixed`, 800 homes, 350 m radius) | `0.325` precision *(at 500 m)* | **`100.0%` F1** *(ETA MAE `1.2 min`, Gate: `Pass`)* | `py integration.py` |
| **1 & 5 · Safety / Verify** | Emergencies flagged & failed repairs reopened (80 incidents / 170 reports) | `0.0%` | **`100.0%`** *(all 32 failed repairs reopened)* | `py simulate_journeys.py` |

### Honest Scope & Limitations
- Hand-written classifier and duplicate test sets were authored for this prototype and do not establish accuracy on noisy production traffic; add external volunteer sentences to `data/volunteer_reports.csv` (from `data/volunteer_reports_TEMPLATE.csv`) and rerun `py evaluate_ai.py` for independent wording evaluation.
- In municipal 311 logs, administrative ticket closure does not always equal physical repair completion, and electric-utility outage durations remain synthetic because private utility outage logs are not in city open data.
- Regional crew coordinates, travel speeds, reporting rates (`50%`), and priority weights are transparent engineering assumptions rather than live CAD/AVL telemetry. Never expose this unauthenticated demo server to the public internet.

---

## Repository Map

| File / Folder | Purpose |
| :--- | :--- |
| `app.py`, `.streamlit/config.toml` | Streamlit **Operations & Intelligence Center** (priority queue, regional crew map, explainable AI inspector, 2G/SMS tester, 800-home grid stress-test, feedback themes, 311 benchmarks) |
| `mobile_api.py` | FastAPI backend serving the mobile PWA, SQLite persistence (`incidents` & `crews`), `/api/reports`, `/api/safety`, `/api/geocode`, `/api/landmarks`, `/api/sms`, `/api/reports/{id}/confirm`, `/api/queue`, `/api/crews`, and `/api/demo/reset` |
| `mobile/` | Installable offline-ready Citizen PWA (`index.html`, `style.css`, `app.js`, `sw.js`, `manifest.json`) |
| `classifier.py`, `classifier_data.py` | TF-IDF (word + character n-gram) + Logistic Regression classifier, token attribution, and train/test datasets |
| `safety.py` | Negation-aware rule-based life-safety emergency detector |
| `duplicates.py`, `duplicates_data.py` | GPS + normalized street-name + character n-gram duplicate detector and evaluation pairs |
| `impact.py` | Spatial incident grouping, 0–100 priority & critical-facility vulnerability scoring, and St. Louis + West County crew routing |
| `stl311.py`, `repair_history.py`, `data/` | St. Louis 311 category mapping, `repair_history_311.json` (2024 & 2025 closures), and 311 data builders |
| `feedback_themes.py` | Explainable citizen feedback theme extraction and operator action mapping |
| `integration.py`, `correlation.py`, `prediction.py`, `simulation.py`, `learning.py`, `communication.py`, `experience.py`, `services.py` | 800-household spatial outage simulator, Correlation Quality Gate, offline holdout calibration, and proactive vs. reactive communication engines |
| `seed_demo.py` | Seeds the connected 24-report St. Louis City & West County storm + municipal demo dataset |
| `evaluate_ai.py`, `evaluate_duplicates.py`, `evaluate_predict.py`, `simulate_journeys.py`, `run_checks.py` | Standalone quantitative evaluation scripts, 6-stage journey simulator, and one-command verification runner |
| `test_*.py` | 120 `unittest` regression tests covering every stage, guardrail, and API endpoint |
| `proposal/`, `docs/` | Competition proposal source (`proposal.html`, `build_pdf.py`), usability test kit, and `docs/PRESIDENTIAL_SI_CHALLENGE_GUIDE.md` |
