# TrackFlow performance results

**The largest improvement came from compressing public text assets.** On the same constrained mobile connection, home Performance rose from 87 to 96. Largest Contentful Paint fell from 3,605 to 2,465 ms. The page transferred 76% fewer bytes. Standard mobile and desktop scores stayed at 100 across both public pages.

The authenticated directory improved from 96 to 100 for Best Practices and 90 to 100 for SEO. Performance and Accessibility finished at 100. Its transfer size fell from 26,000 to 12,709 bytes, though LCP increased from 262 to 294 ms. These are individual lab observations. Small timing differences may reflect local scheduling.

## Final measurements

See the [baseline and reproduction steps](AUDIT.md). Scores follow Performance / Accessibility / Best Practices / SEO. Server response, LCP and total blocking time are in milliseconds. Each view links to its Lighthouse screenshot.

| View | Scores | Server | LCP | CLS | Blocking time | Bytes |
|---|---|---:|---:|---:|---:|---:|
| [Home mobile](audit/after/mobile.png) | 100 / 100 / 100 / 100 | 9 | 938 | 0.0000 | 0 | 11586 |
| [Home desktop](audit/after/desktop.png) | 100 / 100 / 100 / 100 | 1 | 249 | 0.0000 | 0 | 11586 |
| [Inquiry mobile](audit/after/formmobile.png) | 100 / 100 / 100 / 100 | 2 | 903 | 0.0000 | 0 | 14644 |
| [Inquiry desktop](audit/after/formdesktop.png) | 100 / 100 / 100 / 100 | 1 | 246 | 0.0000 | 0 | 14644 |
| [Home slow mobile](audit/after/slow.png) | 96 / 100 / 100 / 100 | 1 | 2465 | 0.0000 | 0 | 11586 |
| [Directory desktop](audit/after/suppliers.png) | 100 / 100 / 100 / 100 | 3 | 294 | 0.0026 | 0 | 12709 |

## Changes and checks

1. **Public delivery.** The production build now writes Brotli copies of both pages, their stylesheet and scripts. The server negotiates compression and retains the originals for fallback. Mobile home LCP improved from 1,204 to 938 ms and mobile inquiry from 1,203 to 903 ms. Rebuild after source edits.
2. **Directory delivery.** Gzip on the static mount cut the directory transfer to 12,249 bytes in the first repeat. Scores stayed 100 / 100 / 96 / 90. Authenticated API responses remain outside this middleware.
3. **Rate field.** Both forms now use one native template and validation function. The edit dialog retains autofocus. The repeat scored 99 / 100 / 96 / 90 with CLS 0.0697. A later trace implicated the main container and filter group as rows arrived.
4. **Missing icon.** Serving the existing brand asset under the backoffice mount removed the favicon 404. The repeat scored 99 / 100 / 100 / 90 with CLS 0.0703.
5. **Layout.** Reserving scrollbar space and sizing the desktop category filter reduced observed movement to 0.0026. The repeat scored 100 / 100 / 100 / 90.
6. **Page description.** Adding the directory summary brought SEO to 100. The metadata does not grant access or change authentication.

## Regression checks and limits

- Website production build and `npm test` passed all 20 Playwright tests, including bilingual navigation, validation and responsive layouts.
- `python -m unittest discover -s services/api/tests` passed 12 tests. The supplier script passed `node --check`. Chrome rendered 15 synthetic suppliers, filtered by Spain, opened and cancelled both dialogs, rejected zero and negative rates, and accepted a positive decimal.
- The directory requires a bearer token. Local automation provided it through a private header file. The existing standalone page still needs authenticated access. No login flow was added.
- No field INP data was collected. The unversioned stylesheet remains render blocking. Longer caching would need a release invalidation strategy. Website installation reported two moderate and six high dependency advisories. Dependency upgrades were outside this audit.
