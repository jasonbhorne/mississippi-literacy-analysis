"""
Cohort survival analysis: detecting Mississippi's 3rd grade retention via CCD enrollment data.

For each (state, year, grade), pull total enrollment and compute:
  CSR(g, t) = enrollment(g+1, t+1) / enrollment(g, t)

If retention happens, CSR(3 -> 4) drops below 1.0 in years following LBPA enforcement.
CSR(4 -> 5) serves as a placebo (no retention policy on 4th grade).

Source: Urban Institute Education Data Portal (CCD).
"""

import urllib.request
import json
import time
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

OUT_DIR = Path.home() / "Documents" / "Blog" / "mississippi-analysis"
OUT_DIR.mkdir(parents=True, exist_ok=True)
CACHE = OUT_DIR / "ccd_cache.csv"

STATES = {
    28: "Mississippi",   # LBPA retention starting 2014-15
    12: "Florida",       # Test-based retention since 2002
    47: "Tennessee",     # TLSA retention starting 2023-24
    25: "Massachusetts", # No test-based retention
    51: "Virginia",      # No test-based retention
    37: "North Carolina",# Read to Achieve started 2014 but largely unenforced
    21: "Kentucky",      # No test-based retention
    1:  "Alabama",       # Literacy Act retention starting 2024
}

YEARS = list(range(2010, 2023))   # API may have 2009-2022 coverage
GRADES = [2, 3, 4, 5]


def fetch(fips: int, year: int, grade: int) -> int:
    """Pull total enrollment for a state x year x grade. Returns -1 on missing."""
    url = (
        f"https://educationdata.urban.org/api/v1/schools/ccd/enrollment/"
        f"{year}/grade-{grade}/?fips={fips}"
    )
    for attempt in range(3):
        try:
            req = urllib.request.Request(url)
            resp = urllib.request.urlopen(req, timeout=180)
            data = json.loads(resp.read())
            results = data.get("results", [])
            # Aggregate over all schools, race=99 sex=99 (totals)
            total = sum(
                r["enrollment"] for r in results
                if r.get("enrollment") and r["enrollment"] > 0
            )
            return total
        except Exception as e:
            if attempt == 2:
                print(f"  Failed {fips}/{year}/G{grade}: {e}")
                return -1
            time.sleep(5 * (attempt + 1))


def build_dataset() -> pd.DataFrame:
    if CACHE.exists():
        print(f"Loading cached data from {CACHE}")
        return pd.read_csv(CACHE)
    from concurrent.futures import ThreadPoolExecutor, as_completed
    tasks = [
        (fips, name, year, grade)
        for fips, name in STATES.items()
        for year in YEARS
        for grade in GRADES
    ]
    rows = []
    done = [0]
    total_calls = len(tasks)

    def worker(args):
        fips, name, year, grade = args
        enroll = fetch(fips, year, grade)
        done[0] += 1
        print(f"[{done[0]}/{total_calls}] {name} {year} G{grade}: {enroll:,}")
        return {"fips": fips, "state": name, "year": year, "grade": grade, "enrollment": enroll}

    with ThreadPoolExecutor(max_workers=12) as ex:
        futures = [ex.submit(worker, t) for t in tasks]
        for f in as_completed(futures):
            rows.append(f.result())
    df = pd.DataFrame(rows).sort_values(["state", "year", "grade"])
    df.to_csv(CACHE, index=False)
    print(f"\nSaved cache: {CACHE}")
    return df


def compute_csr(df: pd.DataFrame) -> pd.DataFrame:
    """Cohort survival ratio: enrollment(g+1, t+1) / enrollment(g, t)."""
    df = df[df["enrollment"] > 0].copy()
    pairs = []
    for state in df["state"].unique():
        sd = df[df["state"] == state]
        for grade in [2, 3, 4]:
            for year in sorted(sd["year"].unique()):
                a = sd[(sd["grade"] == grade) & (sd["year"] == year)]
                b = sd[(sd["grade"] == grade + 1) & (sd["year"] == year + 1)]
                if len(a) and len(b):
                    pairs.append({
                        "state": state,
                        "from_grade": grade,
                        "to_grade": grade + 1,
                        "cohort_year": year,
                        "csr": float(b["enrollment"].iloc[0]) / float(a["enrollment"].iloc[0]),
                    })
    return pd.DataFrame(pairs)


def plot(csr: pd.DataFrame):
    fig, axes = plt.subplots(2, 1, figsize=(10, 10), sharex=True)
    # Force X tick labels on both panels (sharex hides them on top by default)
    for ax in axes:
        ax.tick_params(axis="x", labelbottom=True)

    # Panel 1: 3rd -> 4th (where retention should show)
    ax = axes[0]
    for state in STATES.values():
        d = csr[(csr["state"] == state) & (csr["from_grade"] == 3)].sort_values("cohort_year")
        if len(d) == 0:
            continue
        is_ms = state == "Mississippi"
        ax.plot(
            d["cohort_year"], d["csr"],
            marker="o", linewidth=2.5 if is_ms else 1.2,
            color="#C00" if is_ms else None,
            alpha=1.0 if is_ms else 0.6,
            label=state,
        )
    ax.axvline(2013, color="gray", linestyle="--", alpha=0.5)
    ax.text(2013.1, ax.get_ylim()[0] + 0.02, "LBPA enforcement\nbegins (MS)",
            fontsize=8, color="gray")
    ax.axhline(1.0, color="black", linestyle=":", alpha=0.4)
    ax.set_ylabel("Cohort Survival Ratio (Grade 3 -> Grade 4)")
    ax.set_xlabel("Cohort Year (year of starting grade)")
    ax.set_title("3rd-to-4th Grade Cohort Survival Ratios by State")
    ax.legend(loc="lower left", fontsize=8, ncol=2)
    ax.grid(True, alpha=0.3)

    # Panel 2: 4th -> 5th placebo
    ax = axes[1]
    for state in STATES.values():
        d = csr[(csr["state"] == state) & (csr["from_grade"] == 4)].sort_values("cohort_year")
        if len(d) == 0:
            continue
        is_ms = state == "Mississippi"
        ax.plot(
            d["cohort_year"], d["csr"],
            marker="o", linewidth=2.5 if is_ms else 1.2,
            color="#C00" if is_ms else None,
            alpha=1.0 if is_ms else 0.6,
            label=state,
        )
    ax.axhline(1.0, color="black", linestyle=":", alpha=0.4)
    ax.set_ylabel("CSR (Grade 4 -> Grade 5)")
    ax.set_xlabel("Cohort Year (year of starting grade)")
    ax.set_title("Placebo: 4th-to-5th Grade Cohort Survival (no retention policy)")
    ax.legend(loc="lower left", fontsize=8, ncol=2)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    out_png = OUT_DIR / "cohort_survival.png"
    plt.savefig(out_png, dpi=150, bbox_inches="tight")
    print(f"Saved plot: {out_png}")

    # Also: the difference (MS retention signal)
    ms_3to4 = csr[(csr["state"] == "Mississippi") & (csr["from_grade"] == 3)].sort_values("cohort_year")
    ms_4to5 = csr[(csr["state"] == "Mississippi") & (csr["from_grade"] == 4)].sort_values("cohort_year")
    if len(ms_3to4) and len(ms_4to5):
        merged = ms_3to4.merge(
            ms_4to5, on="cohort_year", suffixes=("_3to4", "_4to5")
        )
        merged["retention_signal"] = merged["csr_4to5"] - merged["csr_3to4"]
        print("\nMississippi: 4->5 minus 3->4 (positive = retention signal at G3):")
        print(merged[["cohort_year", "csr_3to4", "csr_4to5", "retention_signal"]].to_string(index=False))


def summary_stats(csr: pd.DataFrame):
    """Pre/post LBPA averages for each state."""
    print("\n=== Pre/post LBPA cohort survival (3->4) ===")
    for state in STATES.values():
        d = csr[(csr["state"] == state) & (csr["from_grade"] == 3)]
        if len(d) == 0:
            continue
        pre = d[d["cohort_year"] < 2014]["csr"].mean()
        post = d[d["cohort_year"] >= 2014]["csr"].mean()
        delta = post - pre
        print(f"  {state:18s}  pre: {pre:.4f}  post: {post:.4f}  delta: {delta:+.4f}")


if __name__ == "__main__":
    print("Building dataset (this takes a few minutes due to API rate limits)...\n")
    df = build_dataset()
    print(f"\nDataset shape: {df.shape}")
    print(df.head())

    csr = compute_csr(df)
    print(f"\nCSR rows: {len(csr)}")

    summary_stats(csr)
    plot(csr)
