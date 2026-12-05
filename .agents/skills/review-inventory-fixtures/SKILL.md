---
name: review-inventory-fixtures
description: Review synthetic TrackFlow inventory fixtures for Los Angeles and Zaragoza before using them in inventory tests. Use when creating or changing fixture rows or their warehouse field mappings.
---

# Review inventory fixtures

Review whether a synthetic stock fixture can exercise the unified inventory view described in the [TrackFlow briefing](../../../BRIEFING.md). Return a review report without editing the input.

## Inputs

- Synthetic fixture rows in CSV, JSON, or Markdown with stable 1-based data-row numbers.
- A mapping naming the SKU, warehouse, and on-hand quantity fields and assigning accepted warehouse identifiers to Los Angeles or Zaragoza. For example, a local JSON fixture can use `sku`, `site`, and `units` with `LA` and `ZGZ` as aliases. Use the supplied mapping for the actual review.

## Procedure

1. Stop with a failing report if rows or a complete mapping are missing. Treat an empty fixture with a complete mapping as lacking both warehouses.
2. For each row, trim SKU and warehouse identifiers and apply the supplied mapping. Keep SKU case. Report a missing or blank SKU, an unknown or missing warehouse identifier, or an invalid on-hand quantity. Accept zero and positive integers. For string cells, accept digits after trimming. Flag missing values, negatives, fractions, nonnumeric values, and booleans.
3. Group rows with an identifiable warehouse and SKU by the pair of canonical warehouse and trimmed SKU. List all row numbers for every duplicate pair, including rows with invalid quantities. A SKU can appear in both warehouses.
4. Count valid rows by warehouse using rows with no findings. Report a warehouse as missing if it has no valid row.

## Output and acceptance criteria

Return **PASS** or **FAIL**, valid row counts for Los Angeles and Zaragoza, and findings ordered by row number. Each row finding includes the row number, field or pair, and reason. A missing mapping or warehouse gets its own summary finding. Return **PASS** only if each city has at least one valid row and there are zero findings.

Example verification with the mapping above. Rows `SKU-01,LA,0` and `SKU-01,ZGZ,8` pass. Appending `SKU-01,LA,4` flags both Los Angeles rows as duplicates and leaves Los Angeles without a valid row.
