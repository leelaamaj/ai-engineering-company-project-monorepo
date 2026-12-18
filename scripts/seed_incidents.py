"""Load validated historical TrackFlow records. Run with the API worker stopped."""
import argparse
import csv
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'services' / 'api'))

from incident_manager import IncidentCreate, IncidentStore, incident_path
from packages.shared.incident_validation import FIELDS, ISSUES, CsvInputError, invalid_reasons

STATUS_MAP = {'OPEN': 'open', 'CLOSED': 'resolved', 'DISCARDED': 'discarded'}
CATEGORY_MAP = {'LOST_PARCEL': 'lost_parcel', 'DELAYED_DELIVERY': 'carrier_issue',
                'WRONG_ADDRESS': 'delivery_failure', 'RETURN_REQUEST': 'returns_issue', 'DAMAGE': 'carrier_issue'}
BRANCH_MAP = {'US': 'la_office', 'ES': 'zaragoza_office'}


def seed_csv(source: Path, store: IncidentStore) -> tuple[int, int, list[str]]:
    added = skipped = 0
    rejected = []
    seen = bytearray(1_000_000)
    with source.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        if tuple(next(reader, [])) != FIELDS:
            raise CsvInputError('The CSV header must match TrackFlow field names and order.')
        for row in reader:
            if not row:
                continue
            reasons, category, status, country, _ = invalid_reasons(row, seen)
            if reasons:
                rejected.append(f'Line {reader.line_num}: ' + ', '.join(ISSUES[reason] for reason in reasons))
                continue
            data = IncidentCreate(title=row[7].strip()[:120].strip(), description=row[7],
                                  category=CATEGORY_MAP[category], status=STATUS_MAP[status],
                                  origin='customer', branch=BRANCH_MAP[country])
            created = datetime.fromisoformat(row[1].strip()).replace(tzinfo=UTC)
            if store.seed(data, row[0].strip(), created):
                added += 1
            else:
                skipped += 1
    return added, skipped, rejected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_path', type=Path, nargs='?', default=ROOT / 'scripts' / 'incidents-trackflow.csv')
    parser.add_argument('--database', type=Path, default=incident_path())
    args = parser.parse_args()
    try:
        with IncidentStore(args.database) as store:
            added, skipped, rejected = seed_csv(args.csv_path, store)
    except (OSError, CsvInputError, csv.Error, UnicodeError):
        print('Could not read or load the CSV. Check its format and database path.', file=sys.stderr)
        return 1
    print(f'Inserted: {added}; already present: {skipped}; invalid: {len(rejected)}')
    for message in rejected:
        print(message)
    return 0


if __name__ == '__main__':
    sys.exit(main())
