# NAFASS application records (Gabès, Tunisia)

De-identified records of the NAFASS air-quality application, released with the article
*Explainable multi-horizon air-quality forecasting in Gabès, Tunisia* (submitted to
*Applied Intelligence*). They are the records behind the four fuzzy-context inputs of the
forecasting models (vulnerability profiles, symptom reports, alerts and citizen reports).

## How the records were produced

The records were **generated during the development and testing of the NAFASS application**,
between 12 May and 2 October 2026. They are not observations of members of the public:

- **Scripted demonstration entries.** All entries of 12–13 May 2026 carry timestamps at exactly
  `hh:00:15`, and a second batch (8 demonstration accounts, 8 vulnerability profiles, 10 symptom
  reports, 18 citizen reports, 8 alerts) was inserted in a single second on 2 October 2026.
- **Entries made through the application interface** by test accounts during functional testing.
- **Alerts generated automatically** by the application (type `auto-severe`, and `school` alerts).

The frozen model-input snapshot ends on **2026-10-01 20:00 UTC**. Records after that hour were not
used by the models; the column `in_model_snapshot` marks which records fall inside it.

## Files

| File | Rows | Content |
|---|---|---|
| `data/fuzzy_context_inputs_hourly.csv.gz` | 96,468 | The four fuzzy-context inputs exactly as used by the models: zones Z1–Z4, hourly, 2024-01-01 00:00 to 2026-10-01 20:00 UTC |
| `data/symptom_reports.csv` | 31 | One row per symptom report |
| `data/citizen_reports.csv` | 33 | One row per citizen pollution report |
| `data/alerts.csv` | 22 | One row per alert |
| `data/vulnerability_profiles_by_zone.csv` | 5 | Vulnerability profiles, counted per zone (no row per person) |
| `data/zones.csv` | 7 | Zone identifiers and names |
| `CHECKSUMS.sha256` | – | SHA-256 of every data file |

### Columns

- `zone_id`: zone of the record (see `zones.csv`; Z1–Z4 of the article are zones 1–4).
- `reported_hour` / `created_hour` / `hour_utc`: time truncated to the hour.
- `symptom_label`: label as entered in the application (French or English); `symptom_en`: English label.
- `severity`: `mild`, `moderate`, `severe` (symptoms) or the alert severity.
- `category`: citizen-report category (`smoke`, `odor`, `dust`, `breathing`, `noise`, `other`).
- `alert_type`: alert type as stored by the application.
- `in_model_snapshot`: 1 if the record is on or before 2026-10-01 20:00, the last hour of the model snapshot.
- `before_cutoff` (profiles): 1 if the profile was last updated on or before 2026-10-01.
- `n_*` (profiles): number of profiles with each vulnerability flag.
- `fuzzy_vulnerability`, `fuzzy_symptom`, `fuzzy_alerts_24h`, `fuzzy_reports_24h`: hourly zone-level
  inputs computed by the application from the records above (0 when no record applies).

## De-identification

No user identifier, name, e-mail, phone number, free text (notes, descriptions, messages,
AI triage text), image, IP address or exact second is released. Times are truncated to the hour
and vulnerability profiles are released only as zone-level counts. `scripts/build_release.py`
checks that no such column is present.

## Reproduction

1. `scripts/export_records_readonly.php` reads the application database with `SELECT` statements
   only, inside a read-only transaction.
2. `scripts/build_release.py` builds the files in `data/` from that export and from the frozen
   snapshot, and writes `CHECKSUMS.sha256`.

## Licence

Data: Creative Commons Attribution 4.0 International (CC BY 4.0), see `LICENSE`.
