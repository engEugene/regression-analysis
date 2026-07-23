"""Merge the three real-data sources into one county-level dataset.

Sources (all real, publicly published documents — NO synthetic data):

1. IBP Kenya - County Budget Transparency Survey (CBTS) 2023 (published May 2024,
   scores refer to FY 2022/23 budget documents)
   https://internationalbudget.org/publications/kenyas-county-budget-transparency-survey-2023/
   -> data/raw/cbts_scores.csv  (transparency, comprehensiveness, public participation)

2. Office of the Controller of Budget (OCOB) - County Governments Budget
   Implementation Review Report, FY 2023/24 (annual, published Sept 2024), Table 2.3
   https://cob.go.ke/download/county-governments-budget-implementation-review-report-for-the-financial-year-2023-24/
   -> data/raw/cob_absorption.csv  (budget absorption rates, expenditure)

3. KNBS - 2019 Kenya Population and Housing Census, Vol. IV (Table 2.33, 2.35)
   and Vol. II (Tables 2.2, 2.2a)
   https://www.knbs.or.ke/
   -> data/raw/knbs_ict.csv  (internet use, mobile ownership, rural population)

COB absorption is available for THREE fiscal years (annual CBIRRs):
  FY 2021/22 (Table 2:4, https://cob.go.ke/?wpdmdl=15682)
  FY 2022/23 (Table 2.4, https://cob.go.ke/?wpdmdl=15957)
  FY 2023/24 (Table 2.3, https://cob.go.ke/?wpdmdl=16104)

Outputs:
  data/kenya_governance_dataset.csv   (47 rows = 47 counties, latest year, cross-sectional)
  data/kenya_governance_panel.csv     (141 rows = 47 counties x 3 fiscal years, panel)

Panel note: IBP transparency metrics (CBTS 2023) and KNBS census metrics are
time-invariant county characteristics in this dataset; only the COB budget
implementation outcomes vary by fiscal year. This is a deliberate, disclosed
methodological choice — every value remains real, published data.
"""

from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]  
RAW = BASE / "data" / "raw"
OUT = BASE / "data" / "kenya_governance_dataset.csv"

CANONICAL_COUNTIES = [
    "Baringo", "Bomet", "Bungoma", "Busia", "Elgeyo-Marakwet", "Embu",
    "Garissa", "Homa Bay", "Isiolo", "Kajiado", "Kakamega", "Kericho",
    "Kiambu", "Kilifi", "Kirinyaga", "Kisii", "Kisumu", "Kitui", "Kwale",
    "Laikipia", "Lamu", "Machakos", "Makueni", "Mandera", "Marsabit",
    "Meru", "Migori", "Mombasa", "Murang'a", "Nairobi", "Nakuru", "Nandi",
    "Narok", "Nyamira", "Nyandarua", "Nyeri", "Samburu", "Siaya",
    "Taita-Taveta", "Tana River", "Tharaka-Nithi", "Trans Nzoia", "Turkana",
    "Uasin Gishu", "Vihiga", "Wajir", "West Pokot",
]


def load_source(name: str, path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = set(CANONICAL_COUNTIES) - set(df["county"])
    extra = set(df["county"]) - set(CANONICAL_COUNTIES)
    assert not missing, f"{name}: missing counties {missing}"
    assert not extra, f"{name}: unexpected counties {extra}"
    assert df["county"].is_unique, f"{name}: duplicate county rows"
    print(f"[OK] {name}: {len(df)} counties validated")
    return df


FISCAL_YEARS = {
    "2021/22": RAW / "cob_absorption_fy2021_22.csv",
    "2022/23": RAW / "cob_absorption_fy2022_23.csv",
    "2023/24": RAW / "cob_absorption.csv",
}

PANEL_OUT = BASE / "data" / "kenya_governance_panel.csv"

COUNTY_FEATURES = [
    "county",
    # IBP - transparency & participation metrics (time-invariant county characteristics)
    "transparency_score", "comprehensiveness_score",
    "public_participation_score", "budget_docs_published",
    # KNBS - access-barrier metrics (time-invariant county characteristics)
    "internet_use_pct", "mobile_own_pct", "rural_pop_pct",
]

COB_OUTCOMES = [
    "rec_absorption_pct", "dev_absorption_pct",
    "overall_absorption_pct", "total_expenditure_kshs_m",
]


def main() -> None:
    ibp = load_source("IBP CBTS 2023", RAW / "cbts_scores.csv")
    knbs = load_source("KNBS 2019 Census", RAW / "knbs_ict.csv")

    county_chars = ibp.rename(columns={
        "comprehensiveness": "comprehensiveness_score",
        "public_participation": "public_participation_score",
        "docs_available": "budget_docs_published",
    }).merge(
        knbs[["county", "internet_use_pct", "mobile_own_pct", "rural_pop_pct"]],
        on="county",
    )[COUNTY_FEATURES]

    # Stack the three fiscal years of COB outcomes into a panel
    yearly_frames = []
    for fy, path in FISCAL_YEARS.items():
        cob = load_source(f"COB CBIRR FY {fy}", path)[["county"] + COB_OUTCOMES]
        cob.insert(1, "fiscal_year", fy)
        yearly_frames.append(cob)

    panel = (
        pd.concat(yearly_frames, ignore_index=True)
        .merge(county_chars, on="county")
        [["county", "fiscal_year"] + COUNTY_FEATURES[1:] + COB_OUTCOMES]
        .sort_values(["county", "fiscal_year"])
        .reset_index(drop=True)
    )
    assert len(panel) == 47 * len(FISCAL_YEARS) and panel.notna().all().all()
    panel.to_csv(PANEL_OUT, index=False)
    print(f"\nPanel dataset -> {PANEL_OUT}  ({panel.shape[0]} rows x {panel.shape[1]} cols)")

    # Cross-sectional view (latest fiscal year) kept for convenience
    merged = panel[panel["fiscal_year"] == "2023/24"].drop(columns=["fiscal_year"])
    merged.to_csv(OUT, index=False)
    print(f"Cross-section -> {OUT}  ({merged.shape[0]} rows x {merged.shape[1]} cols)\n")
    print(panel.head(9).to_string(index=False))
    print("\nPanel summary by fiscal year (target = dev_absorption_pct):")
    print(panel.groupby("fiscal_year")["dev_absorption_pct"].describe().round(2).to_string())


if __name__ == "__main__":
    main()
