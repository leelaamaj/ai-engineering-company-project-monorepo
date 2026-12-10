"""Example CSV cleanup. Run with Python and pandas installed."""

import argparse
import csv
import sys

import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", nargs="?", default="data.csv")
    args = parser.parse_args()
    try:
        with open(args.csv_path, encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next((row for row in reader if row), [])
            columns = [name.strip().lower().replace(" ", "_") for name in header]
            if not columns or not all(columns) or len(set(columns)) != len(columns):
                print("Error: Use nonempty, unique column names in the CSV.", file=sys.stderr)
                return 1
            if any(len(row) != len(header) for row in reader if row):
                print("Error: Every CSV row must have the same number of fields as the header.", file=sys.stderr)
                return 1
            stream.seek(0)
            data = pd.read_csv(stream, names=columns, header=0, on_bad_lines="error")
    except (OSError, UnicodeError, csv.Error, pd.errors.EmptyDataError, pd.errors.ParserError):
        print("Error: Could not read the CSV. Check that the file exists and contains valid CSV.", file=sys.stderr)
        return 1

    if data.empty:
        print("Error: The CSV needs at least one data row.", file=sys.stderr)
        return 1

    print("Input shape:", data.shape)
    data = data.dropna(axis=1, how="all")
    if not len(data.columns):
        print("Error: Include data in at least one column.", file=sys.stderr)
        return 1

    before = len(data)
    data = data.drop_duplicates()
    print("Cleaned shape:", data.shape)
    print("Duplicate rows removed:", before - len(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
