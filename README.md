# Mississippi Literacy Analysis

Cohort-flow analysis of Mississippi's Literacy-Based Promotion Act (LBPA, 2013) using NCES Common Core of Data enrollment by state and grade, 2010 through 2022.

Companion analysis to the blog post *"I Pulled the Mississippi Enrollment Data. The Retention Signal Is Real, but Smaller Than Advertised."* at jasonhorne.org.

## The question

Mississippi climbed from 49th to 9th on 4th-grade NAEP reading between 2013 and 2024. Skeptics argue the gain is partly a selection artifact: if you retain 8-10% of 3rd graders (the lowest readers) they are excluded from the 4th-grade NAEP cohort, mechanically raising the mean. Defenders argue the retention share is trivial. Who is right, and by how much?

## The method

If retention is real, it should show up in enrollment. The cohort survival ratio for each state-year pair is:

```
CSR(g, t) = enrollment(g+1, t+1) / enrollment(g, t)
```

In a stable population with no retention, CSR sits near 1.00. A retention regime at 3rd grade should pull CSR(3 → 4) below 1.0 without affecting placebo transitions like CSR(4 → 5).

## The finding

Mississippi's 3rd-to-4th cohort survival dropped from 0.985 pre-LBPA (2010-2013) to 0.961 post-LBPA (2014-2021), a net 2.4 percentage point decline. The 4th-to-5th placebo stayed flat. Control states without retention stayed flat. Florida (retention since 2002) sat at ~0.95 the whole decade.

A 2.4% truncation from the bottom of the score distribution implies a mechanical NAEP inflation of roughly 0.5 to 0.7 scale-score points per cycle, consistent with Spencer (2024)'s estimate that retention accounts for ~22% of Mississippi's gain.

MDE's reported 8-10% retention rate is roughly 3x the net cohort-flow effect because retained students re-test in summer, receive good-cause exemptions, or transfer.

## Files

- `cohort_bulge_analysis.py` — reproducible analysis script
- `ccd_cache.csv` — cached enrollment data (416 state-year-grade rows)
- `cohort_survival.png` — main chart (two panels: 3→4 and 4→5 placebo)

## Data source

[Urban Institute Education Data Portal](https://educationdata.urban.org/) (CCD enrollment endpoint)

## Running the analysis

```bash
python3 -m pip install pandas matplotlib
python3 cohort_bulge_analysis.py
```

First run pulls from the API (~5 minutes with 12 parallel workers). Subsequent runs use the cached CSV.
