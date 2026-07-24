"""
TEST 3 - Filter real estate sales by average price per square foot.

Reads sales-data.csv and writes filtered_sales.csv containing only the
properties that sold for LESS THAN the average price per square foot.

price per foot = price / sq__ft

Rows with sq__ft == 0 have no meaningful price/foot, so they are excluded
from both the average calculation and the output.

Uses only the Python standard library.
"""

import csv

INPUT_FILE = "sales-data.csv"
OUTPUT_FILE = "filtered_sales.csv"


def load_rows(path):
    """Read the CSV and return (fieldnames, list_of_rows)."""
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return reader.fieldnames, rows


def price_per_foot(row):
    """
    Return price / sq__ft for a row, or None if sq__ft is 0 (or invalid),
    since a price per foot cannot be computed in that case.
    """
    try:
        sqft = float(row["sq__ft"])
        price = float(row["price"])
    except (KeyError, ValueError):
        return None

    if sqft == 0:
        return None

    return price / sqft


def main():
    fieldnames, rows = load_rows(INPUT_FILE)

    # Compute the average price per foot across all rows that have a valid
    # (non-zero) square footage.
    ppf_values = [ppf for ppf in (price_per_foot(r) for r in rows) if ppf is not None]

    if not ppf_values:
        print("No rows with a valid price per foot; nothing to do.")
        return

    average_ppf = sum(ppf_values) / len(ppf_values)

    # Keep only properties sold for less than the average price per foot.
    filtered = [
        r for r in rows
        if (ppf := price_per_foot(r)) is not None and ppf < average_ppf
    ]

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(filtered)

    excluded = len(rows) - len(ppf_values)
    print(f"Total rows read:            {len(rows)}")
    print(f"Rows with valid price/foot: {len(ppf_values)}")
    print(f"Rows excluded (sq__ft = 0): {excluded}")
    print(f"Average price per foot:     {average_ppf:.4f}")
    print(f"Rows below average:         {len(filtered)}")
    print(f"Written to:                 {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
