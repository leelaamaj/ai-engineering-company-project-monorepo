import sys
from json import JSONDecodeError

from pydantic import ValidationError

from database import SupplierDirectory, database_path


def main() -> int:
    try:
        with SupplierDirectory(database_path()) as directory:
            count = directory.seed()
    except (OSError, JSONDecodeError, UnicodeError, ValidationError, KeyError, TypeError):
        print("Error: Could not seed suppliers. Check that the supplier database is readable and valid.", file=sys.stderr)
        return 1
    print(f"Inserted {count} supplier records.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
