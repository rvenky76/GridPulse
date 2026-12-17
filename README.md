# CivicSync — Milestone 1

A Streamlit prototype for the first two stages of the CivicSync framework:

**Detect → Correlate → Predict → Communicate → Learn**

This milestone implements only Detect + Correlate using transparent Python rules and synthetic data.

## Run locally

1. Install Python 3.10 or newer.
2. Unzip the project.
3. Open a terminal in the `CivicSync_Milestone1` folder.
4. Create and activate a virtual environment (recommended).
5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the dashboard:

   ```bash
   streamlit run app.py
   ```

## What is included

- 800 synthetic customer accounts by default.
- Synthetic outage and non-outage reports with ground-truth labels.
- Keyword-based outage detection baseline.
- Geographic + time-window correlation using connected components.
- Interactive map and incident summary.
- Pairwise precision, recall, and F1 metrics.

## Important limitations

- No utility systems or real customer information are connected.
- Coordinates are synthetic and illustrative.
- The correlation logic is a baseline, not a validated grid-aware outage model.
- Ground-truth labels are used only to evaluate the synthetic experiment.
- No restoration-time or crew-arrival predictions are implemented in Milestone 1.

## Next milestone

Add a transparent impact-estimation module and simulated crew availability/arrival data. Keep crew arrival separate from power restoration.
