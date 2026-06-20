"""
TC BOM Validator
================
Scans a Teamcenter BOM export (CSV) for duplicate or conflicting line items
before release — catching errors that otherwise surface as production
handoff delays or revision mismatches.

Designed to run against a BOM report exported from Teamcenter (via Report
Builder or a SOA query), not as a live ITK service — keeping it simple to
run by any admin without a full ITK build environment.

Usage:
    python bom_validator.py sample_bom.csv

Author: Syed Khair
"""

import csv
import sys
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class BOMIssue:
    item_id: str
    revision: str
    issue_type: str
    detail: str


def load_bom(filepath: str) -> list[dict]:
    """Load a BOM export CSV. Expected columns:
    item_id, revision, find_number, quantity, parent_id
    """
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def find_duplicate_find_numbers(rows: list[dict]) -> list[BOMIssue]:
    """Flag duplicate find numbers under the same parent — a common cause
    of BOM ambiguity during release."""
    issues = []
    seen = defaultdict(list)

    for row in rows:
        key = (row["parent_id"], row["find_number"])
        seen[key].append(row)

    for (parent_id, find_number), entries in seen.items():
        if len(entries) > 1:
            item_ids = ", ".join(e["item_id"] for e in entries)
            issues.append(
                BOMIssue(
                    item_id=item_ids,
                    revision="-",
                    issue_type="DUPLICATE_FIND_NUMBER",
                    detail=f"Find number {find_number} under parent {parent_id} "
                           f"used by {len(entries)} items: {item_ids}",
                )
            )
    return issues


def find_revision_conflicts(rows: list[dict]) -> list[BOMIssue]:
    """Flag the same item_id appearing with more than one revision in the
    same BOM — usually a sign a release didn't pick up the latest rev."""
    issues = []
    revisions_by_item = defaultdict(set)

    for row in rows:
        revisions_by_item[row["item_id"]].add(row["revision"])

    for item_id, revs in revisions_by_item.items():
        if len(revs) > 1:
            issues.append(
                BOMIssue(
                    item_id=item_id,
                    revision=", ".join(sorted(revs)),
                    issue_type="REVISION_CONFLICT",
                    detail=f"Item {item_id} appears with multiple revisions: "
                           f"{', '.join(sorted(revs))}",
                )
            )
    return issues


def find_missing_quantities(rows: list[dict]) -> list[BOMIssue]:
    """Flag line items with zero, blank, or negative quantity."""
    issues = []
    for row in rows:
        try:
            qty = float(row.get("quantity", "0") or "0")
        except ValueError:
            qty = -1

        if qty <= 0:
            issues.append(
                BOMIssue(
                    item_id=row["item_id"],
                    revision=row.get("revision", "-"),
                    issue_type="INVALID_QUANTITY",
                    detail=f"Item {row['item_id']} has invalid quantity: "
                           f"'{row.get('quantity')}'",
                )
            )
    return issues


def run_validation(filepath: str) -> list[BOMIssue]:
    rows = load_bom(filepath)
    issues = []
    issues.extend(find_duplicate_find_numbers(rows))
    issues.extend(find_revision_conflicts(rows))
    issues.extend(find_missing_quantities(rows))
    return issues


def print_report(issues: list[BOMIssue]) -> None:
    if not issues:
        print("✅ No issues found. BOM is clean.")
        return

    print(f"⚠️  {len(issues)} issue(s) found:\n")
    for issue in issues:
        print(f"[{issue.issue_type}] {issue.detail}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python bom_validator.py <bom_export.csv>")
        sys.exit(1)

    found_issues = run_validation(sys.argv[1])
    print_report(found_issues)
