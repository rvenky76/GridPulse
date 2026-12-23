# GridPulse AI: Unified Storm & Municipal Intelligence
*(Featuring the CivicSync Citizen App — Presidential SI Challenge Finalist Playbook)*

This guide maps **GridPulse AI** (and its companion **CivicSync Citizen App**) directly to the **Presidential SI Challenge (Track 2 / Grades 9–12)** judging rubrics (Standard Track & Trailblazer Track), anticipates regional/national judge Q&A pushback, and provides a ready-to-record **4-minute demonstration video script**.

---

## 1. Unified Platform Branding: GridPulse AI + CivicSync Citizen App

Use one cohesive title across your PDF Title Page, video intro slide, and portal submission—**`GridPulse AI: Unified Storm & Municipal Intelligence (featuring the CivicSync Citizen App)`**—and introduce the system with this framing:

> **"GridPulse AI unifies emergency electric-grid outage response with everyday municipal 311 infrastructure in one explainable 6-stage loop (`DETECT → ANALYZE → PREDICT → INFORM → VERIFY → LEARN`), connecting our CivicSync Citizen App directly to the GridPulse AI Operations Center. Because private electric-utility outage logs are closed, we validated our predictive timing engine on 135,709 real St. Louis 311 infrastructure requests (2024–2025) and stress-tested multi-incident electrical storm clustering in a reproducible 800-household regional grid simulator."**

---

## 2. Official 100-Point Rubric Alignment (Standard & Trailblazer Tracks)

| Rubric Criterion | Std Pts | Trailblazer Pts | How GridPulse Scores Top Marks |
| :--- | :---: | :---: | :--- |
| **Originality & Creativity** *(Std Tie-Breaker #1)* / **Research Supporting Novelty** *(TB Tie-Breaker #1)* | **10** | **15** | Combines learned NLP, deterministic life-safety rules, spatial vulnerability triage, and **citizen-verified ticket closure** across split jurisdictions (electric utility + city 311). Benchmarked on 135,709 real St. Louis 311 records (`csb.zip`). |
| **SI Solution** *(Tie-Breaker #2 in Both Tracks)* | **20** | **20** | Custom multi-stage pipeline (not an LLM wrapper): TF-IDF word + character n-gram Logistic Regression (`classifier.py`), multi-signal geospatial + n-gram deduplication (`duplicates.py`), critical-facility impact scoring & regional crew routing (`impact.py`), and dual-quantile empirical repair windows (`experience.py`). |
| **Research & Accuracy** / **Use & Validation of SI Concepts** | **25** *(15+10)* | **20** | Held-out test accuracy jumps from **14.2% (keyword baseline) → 91.7%** (97% routed precision), external St. Louis 311 wording jumps **20% → 60–73%**, duplicate recall jumps **21.4% → 100%** (93% precision in 170-report journey simulation), and real 2025 St. Louis 311 repair coverage jumps **11.1% → 77.7%** alongside tight **25th–75th percentile Typical Windows**. |
| **Objective / National Relevance** | **10** | **10** | Residents face 273 confusing St. Louis 311 categories plus separate electric utility portals, while U.S. households averaged ~11 hours without power in 2024 (EIA). Every U.S. municipality with Open311 / utility splits faces this exact fragmentation. |
| **Safety (Physical, Emotional & Data Security)** | **10** | **10** | Real-time keystroke 911 hazard detection (works **offline** too!), water-potability advisories, human-review routing below 45% confidence or on category conflict (blocking premature crew dispatch), Correlation Quality Gate suppressing unverified outage counts when clusters overlap, local-only storage, and optional GPS. |
| **Process & Learning** | **15** | **15** | 98+ automated unit tests (`run_checks.py`), documented failure analysis (how whole-system simulation exposed untyped duplicate false links and improved precision from 72% → 93%, and why heavy-tailed 311 closures required adding 25th–75th percentile Typical IQR windows). |
| **Video Quality** | **10** | **10** | Clean presentation mode (`.streamlit/config.toml` hides dev toolbar), connected West County + St. Louis City story, zero `NULL` JSON dumps, and live storm offline/SMS demonstration. |

---

## 3. Judge Q&A Pushback Defense Sheet

1. **"When power and cell towers go down in a storm, how do residents use a web app?"**
   - **Offline-First PWA Outbox (`mobile/app.js` + `sw.js`)**: Service worker caches the app shell locally. If signal drops, reports queue in `localStorage` (`⚡ Storm Offline` mode), run local client-side 911 hazard checks immediately, and auto-sync the second a weak signal returns.
   - **1-Bar 2G / SMS Fallback (`POST /api/sms`)**: Residents without mobile data can text `"Downed wire sparking @ Baxter Rd & Clayton Rd"` and receive a `<160`-character automated triage + crew ETA reply.
2. **"Why were 311 repair windows 1 hour to 82 days—is that useful to a resident?"**
   - Municipal 311 logs have heavy administrative tails (e.g., street repaving left open after a water main patch). We upgraded `Predict` to compute **both** the actionable **Typical Repair Window (25th–75th percentile IQR)**—e.g., *~2 hours to 4 days* for a water main break or *1.5 to 6 hours* for a water outage—**and** the **80% Worst-Case Planning Bound (10th–90th percentile)** for full statistical honesty.
3. **"Why not just use DBSCAN map pins or a ChatGPT wrapper?"**
   - Pure spatial pins merge unrelated hazards and ignore vulnerability. CivicSync fuses **character + word n-gram classification** (handling panicked typos like `"transfomer"` without paid cloud API latency or hallucination), **street-spelling normalization** (`"Birch St & 9th"` = `"Birch Street and 9th Street"`), and **Critical Infrastructure Proximity (+15 priority boost)** within 450–500 m of hospitals, dialysis corridors, schools, and senior cooling centers.

---

## 4. Timed 4-Minute Video Recording Script

Before recording:
1. Run `py seed_demo.py` to reset the clean connected St. Louis & West County scenario.
2. Confirm both servers are running:
   - Mobile Citizen App: `http://127.0.0.1:8000`
   - Operations Dashboard: `http://localhost:8501` (opens in clean minimal toolbar mode).

### `0:00 – 0:40` | The Hook & Community Problem
- **Visual**: Split screen — left: mobile app (`http://127.0.0.1:8000`), right: St. Louis 311 problem statistics from Proposal Page 3.
- **Narration**: *"When a storm knocks out power on Baxter Road or a water main bursts near a hospital, residents face a communication black hole: 273 confusing city 311 categories, a completely separate electric utility portal, and tickets closed before the issue is actually fixed. We built GridPulse—a closed-loop, six-stage Structured Intelligence platform unifying municipal and grid response."*

### `0:40 – 2:15` | Live Connected Stress-Test Demo
1. **Effortless Multimodal Triage & Life-Safety Guardrails (`0:40 – 1:10`)**:
   - Point out the **`📡 Active Nearby Incidents — 1-Tap Confirm`** strip at the top of the mobile screen: tap **`🙋 I'm affected (+1)`** on an active outage to show zero-typing household impact updating in 1 second!
   - Tap **New Report**, click **`+ Attach sample hazard photo`** (or **`🎙️ Speak`** / **`📷 Photo`**), and click **`📍 Use GPS`** (or type `"Bax"` to show instant St. Louis intersection autocomplete resolving to `Baxter Rd & Clayton Rd, Chesterfield`).
   - Show the **instant red 911 banner** before sending, then click **Submit Report**: highlight the **What To Do Right Now** resident safety card, **Confidence % meter + token chips**, and **Crew `E2` queue-aware ETA**.
2. **Clickable Offline Queue Toggle & 2G SMS Fallback (`1:10 – 1:35`)**:
   - Click the emerald **`Online`** pill in the top-right header to switch to amber **`Offline · Queued`**. Submit a report with zero internet—show local 911 hazard checking and device caching—then click **`Offline · Queued`** back to **`Online`** to watch instant auto-sync!
   - Note that clicking **`⚡ Storm Demo`** in either header/sidebar resets the entire connected scenario in 1 click.
3. **Regional Operator Triage, Critical Infrastructure & Deduplication (`1:35 – 2:15`)**:
   - Switch to the Operations Dashboard (`http://localhost:8501`).
   - Show the **Priority Queue & St. Louis + West County Map**: point out **`Critical`** priority on Baxter Rd (`E1`), the **`+15` Hospital Corridor boost** on Woods Mill Rd (`St. Luke's Hospital & Dialysis Corridor`, Crew `W1`), the deduplicated **`Birch St & 9th` / `Birch Street and 9th Street`** school-zone pothole pair, and the **Category-Conflict report** held safely for human review without rolling the wrong truck.

### `2:15 – 3:20` | Under the Hood & Real St. Louis 311 Benchmarks
- Scroll to **AI PERFORMANCE**:
  - Highlight **14.2% → 91.7%** classification accuracy (97% precision when auto-routed), **21.4% → 100%** duplicate recall (and how the 170-report journey simulator caught an untyped-link bug, raising precision from **72% → 93%**).
  - Point to the **2025 St. Louis 311 Repair Windows table**: show **11.1% → 77.7%** coverage on 19,500+ real city requests, and how pairing the **25th–75th percentile Typical IQR Window** with the **80% Worst-Case Bound** turns heavy-tailed municipal data into actionable resident ETAs.

### `3:20 – 4:00` | Safety Guardrails, Citizen Verification & Scale
- Scroll to **GRID STRESS-TEST**:
  - Show Seed 42 passing (`Correlation quality gate: Pass`, `100% outcome coverage`, `Grouping F1: 100%`, `Crew ETA MAE: 1.2 min`).
  - Switch the sidebar Scenario dropdown from `mixed` to **`high_noise_sparse`** (or `nearby`): show **`Fail (Guarded)`** immediately withholding unverified household counts and premature restoration alerts!
- Point to the **reopened `Follow-up` ticket** and **LEARN | Citizen feedback themes** table: residents—not work orders—confirm whether a repair worked, closing the loop safely for any Open311 city nationwide.
