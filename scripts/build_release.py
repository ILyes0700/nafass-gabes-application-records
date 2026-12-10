"""Build the public data release from the read-only export and the frozen model-input snapshot.

Usage: python build_release.py <raw_export_dir> <snapshot_csv_gz> <release_dir>
"""
import hashlib
import sys
from pathlib import Path

import pandas as pd

raw, snapshot, rel = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
data = rel / "data"
data.mkdir(parents=True, exist_ok=True)
CUTOFF = "2026-10-01 20:00"  # last hour of the frozen snapshot used for training and testing

SYMPTOM_EN = {
    "Toux": "Cough", "Toux sèche": "Dry cough", "Dry Cough": "Dry cough",
    "Irritation des yeux": "Eye irritation", "Eye Irritation": "Eye irritation",
    "Maux de tête": "Headache", "Headache": "Headache",
    "Difficulté respiratoire": "Breathing difficulty",
    "Nausée": "Nausea", "Nausea": "Nausea",
    "Maux de gorge": "Sore throat", "Sore Throat": "Sore throat",
}

zones = pd.read_csv(raw / "zones.csv")
zones.to_csv(data / "zones.csv", index=False, lineterminator="\n")


def finish(df, time_col, name):
    df = df.sort_values([time_col, "zone_id"], kind="stable").reset_index(drop=True)
    df.insert(0, "record_no", range(1, len(df) + 1))
    df["in_model_snapshot"] = (df[time_col] <= CUTOFF).astype(int)
    df.to_csv(data / name, index=False, lineterminator="\n")
    return df


s = pd.read_csv(raw / "symptoms_raw.csv")
unknown = set(s.symptom_label) - set(SYMPTOM_EN)
assert not unknown, unknown
s.insert(3, "symptom_en", s.symptom_label.map(SYMPTOM_EN))
s = finish(s, "reported_hour", "symptom_reports.csv")
r = finish(pd.read_csv(raw / "reports_raw.csv"), "reported_hour", "citizen_reports.csv")
a = finish(pd.read_csv(raw / "alerts_raw.csv"), "created_hour", "alerts.csv")
p = pd.read_csv(raw / "profiles_by_zone_raw.csv")
p.to_csv(data / "vulnerability_profiles_by_zone.csv", index=False, lineterminator="\n")

snap = pd.read_csv(snapshot, usecols=["ts", "zone_id", "fuzzy_vulnerability", "fuzzy_symptom",
                                      "fuzzy_alerts_24h", "fuzzy_reports_24h"])
snap = snap.rename(columns={"ts": "hour_utc"})[["zone_id", "hour_utc", "fuzzy_vulnerability",
                                                 "fuzzy_symptom", "fuzzy_alerts_24h",
                                                 "fuzzy_reports_24h"]]
snap = snap.sort_values(["zone_id", "hour_utc"]).reset_index(drop=True)
snap.to_csv(data / "fuzzy_context_inputs_hourly.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}, lineterminator="\n")

# Privacy guard: no column of the release may hold identifiers or free text.
banned = {"id", "user_id", "citizen_id", "citizen_name", "full_name", "first_name", "last_name",
          "email", "phone", "notes", "description", "message", "image_path", "ip", "username"}
for f in data.iterdir():
    cols = set(pd.read_csv(f, nrows=0).columns)
    assert not cols & banned, (f.name, cols & banned)

lines = []
for f in sorted(data.iterdir()):
    lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  data/{f.name}")
(rel / "CHECKSUMS.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

print("symptoms", len(s), "in snapshot", int(s.in_model_snapshot.sum()))
print("reports", len(r), "in snapshot", int(r.in_model_snapshot.sum()))
print("alerts", len(a), "in snapshot", int(a.in_model_snapshot.sum()))
print("profiles", int(p.n_profiles.sum()), "before cutoff", int(p[p.before_cutoff == 1].n_profiles.sum()))
print("hourly rows", len(snap), snap.hour_utc.min(), snap.hour_utc.max())
for c in ["fuzzy_vulnerability", "fuzzy_symptom", "fuzzy_alerts_24h", "fuzzy_reports_24h"]:
    print(c, "non-zero hours", int((snap[c].fillna(0) != 0).sum()))
print("\n".join(lines))
