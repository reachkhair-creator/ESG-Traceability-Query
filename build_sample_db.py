"""
Builds a sample SQLite database (materials.db) with mock material
declarations, mimicking a Teamcenter material properties export, so
esg_query.py can be run and demonstrated without live PLM access.

Usage:
    python build_sample_db.py
"""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS material_declarations (
    item_id TEXT NOT NULL,
    item_name TEXT NOT NULL,
    substance TEXT NOT NULL,
    declared_ppm REAL NOT NULL
);
"""

SAMPLE_DATA = [
    ("COMP-2001", "Copper Tube Fitting", "Lead (Pb)", 850),
    ("COMP-2001", "Copper Tube Fitting", "Cadmium (Cd)", 50),
    ("COMP-2002", "Aluminum Fin Stock", "Lead (Pb)", 1200),  # over threshold
    ("COMP-2003", "Steel Bracket", "Hexavalent Chromium (Cr6+)", 950),
    ("COMP-2004", "Solder Joint Assembly", "Lead (Pb)", 1500),  # over threshold
    ("COMP-2004", "Solder Joint Assembly", "Mercury (Hg)", 200),
    ("COMP-2005", "PCB Control Module", "Cadmium (Cd)", 120),  # over threshold
]


def build_database(db_path: str = "materials.db") -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(SCHEMA)
    cur.execute("DELETE FROM material_declarations")
    cur.executemany(
        "INSERT INTO material_declarations VALUES (?, ?, ?, ?)", SAMPLE_DATA
    )
    conn.commit()
    conn.close()
    print(f"Sample database created at {db_path}")


if __name__ == "__main__":
    build_database()
