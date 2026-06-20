"""
ESG Traceability Query
=======================
Extracts material compliance data (REACH/RoHS substance declarations) from
a Teamcenter-style material database export, and produces a compliance
summary report — supporting ESG disclosures and UAE Net Zero 2050
reporting requirements.

This works against a SQLite database built from a Teamcenter material
properties export (see schema.sql) rather than connecting live to
Teamcenter, so it can be run, tested, and demonstrated without a live
PLM environment.

Usage:
    python esg_query.py materials.db

Author: Syed Khair
"""

import sqlite3
import sys
from dataclasses import dataclass


@dataclass
class ComplianceRecord:
    item_id: str
    item_name: str
    substance: str
    declared_ppm: float
    threshold_ppm: float
    compliant: bool


# RoHS/REACH-style thresholds for restricted substances (ppm = parts per million).
# These mirror commonly used RoHS Annex II maximum concentration values.
SUBSTANCE_THRESHOLDS = {
    "Lead (Pb)": 1000,
    "Mercury (Hg)": 1000,
    "Cadmium (Cd)": 100,
    "Hexavalent Chromium (Cr6+)": 1000,
}


def fetch_material_declarations(db_path: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT item_id, item_name, substance, declared_ppm
        FROM material_declarations
        ORDER BY item_id, substance
        """
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def evaluate_compliance(rows: list[tuple]) -> list[ComplianceRecord]:
    records = []
    for item_id, item_name, substance, declared_ppm in rows:
        threshold = SUBSTANCE_THRESHOLDS.get(substance)
        if threshold is None:
            continue  # substance not tracked in this threshold set
        compliant = declared_ppm <= threshold
        records.append(
            ComplianceRecord(
                item_id=item_id,
                item_name=item_name,
                substance=substance,
                declared_ppm=declared_ppm,
                threshold_ppm=threshold,
                compliant=compliant,
            )
        )
    return records


def print_report(records: list[ComplianceRecord]) -> None:
    flagged = [r for r in records if not r.compliant]

    print(f"Checked {len(records)} substance declarations across material database.\n")

    if not flagged:
        print("✅ All declared substances within threshold.")
        return

    print(f"⚠️  {len(flagged)} non-compliant declaration(s):\n")
    for r in flagged:
        print(
            f"[{r.item_id}] {r.item_name} — {r.substance}: "
            f"{r.declared_ppm} ppm (limit {r.threshold_ppm} ppm)"
        )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python esg_query.py <materials.db>")
        sys.exit(1)

    declarations = fetch_material_declarations(sys.argv[1])
    results = evaluate_compliance(declarations)
    print_report(results)
