# Srikara Hospitals — KPI Dashboard (Streamlit)

An interactive Streamlit dashboard that pulls KPI data **live** from a Google Sheet
and visualizes every metric in the `Particulars` column (Today, MTD, Target,
Last Month, Projection), grouped by Department (OP, IP, Billing, ER, Radiology,
Lab, Pharmacy, OT, MS, Business).

## 1. Make the Google Sheet readable by the app

The app reads the sheet via its public CSV export link, so the sheet must be
shared as **"Anyone with the link → Viewer"**:

1. Open the sheet → click **Share** (top right).
2. Under "General access," choose **Anyone with the link**.
3. Make sure the role is **Viewer**.
4. Click **Done**.

No Google API key or service account is required for this method.

> If your data is on a tab other than the first one, open that tab in the
> browser, copy the number after `#gid=` in the URL, and paste it into the
> `GID` variable near the top of `app.py`.

## 2. Files in this project

| File              | Purpose                                      |
|-------------------|-----------------------------------------------|
| `app.py`          | Main Streamlit dashboard application          |
| `requirements.txt`| Python dependencies for Streamlit Cloud       |
| `README.md`       | This file                                     |

## 3. Run locally (optional)

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 4. Deploy on Streamlit Community Cloud

1. Push these files to a new GitHub repository (see below).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app**, select your repo/branch, and set **Main file path** to `app.py`.
4. Click **Deploy**.

The app will automatically pull fresh data from the Google Sheet on every load
(cached for 5 minutes), and you can also click "🔄 Refresh data" in the sidebar
to force an immediate update.

## 5. Pushing to GitHub from scratch

```bash
git init
git add .
git commit -m "Initial Srikara Hospitals dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

## 6. Dashboard features

- **KPI Scorecards** — every Particular as a metric card with MoM delta.
- **Achievement vs Target** — horizontal bar chart of MTD performance against target.
- **Department-wise breakdown** — totals by department for any selected metric.
- **Multi-period comparison** — pick one KPI to see Last Month → Today → MTD → Target → Projection.
- **Filterable data table** with CSV export.
- **Sidebar filters** for Department and individual KPIs.
