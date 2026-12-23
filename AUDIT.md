# TrackFlow frontend performance audit

Baseline **9ad1549**. The public homepage and inquiry form represent discovery and conversion. The Supplier Directory renders the largest backoffice table, with 15 seeded rows and two actions per row. I verified a successful authenticated data request before using the results. An anonymous probe returned 401 and was excluded.

## Production measurements

Scores are Performance / Accessibility / Best Practices / SEO. Times are milliseconds. Server is the local Lighthouse server-response-time diagnostic, not field TTFB.

| View | Scores | Server | LCP | CLS | Blocking time | Bytes |
|---|---|---:|---:|---:|---:|---:|
| [Home mobile](audit/before/mobile.png) | 100 / 100 / 100 / 100 | 3 | 1204 | 0.0000 | 0 | 48270 |
| [Home desktop](audit/before/desktop.png) | 100 / 100 / 100 / 100 | 1 | 283 | 0.0000 | 0 | 48270 |
| [Inquiry mobile](audit/before/formmobile.png) | 100 / 100 / 100 / 100 | 1 | 1203 | 0.0000 | 0 | 67387 |
| [Inquiry desktop](audit/before/formdesktop.png) | 100 / 100 / 100 / 100 | 2 | 324 | 0.0000 | 0 | 67387 |
| [Home slow mobile](audit/before/slow.png) | 87 / 100 / 100 / 100 | 2 | 3605 | 0.0000 | 0 | 48270 |
| [Directory desktop](audit/before/suppliers.png) | 100 / 100 / 96 / 90 | 19 | 262 | 0.0032 | 0 | 26000 |

## Reproduce the comparison

- Use the website lockfile, Chrome 159 and Lighthouse 13.5.0. In `uis/website`, run `npm ci && npm run build`, then `node_modules/.bin/http-server . -a 127.0.0.1 -p 3174 -c-1 -b`. This is the production start command with an isolated port and Brotli negotiation enabled in both rounds. Only the optimized build supplies compressed copies.
- Follow [API setup](services/api/README.md) with a local secret and isolated data. Build with `uv sync --project services/api --locked`. Start Uvicorn on loopback port 8174 without reload. FastAPI serves plain HTML, CSS and JS directly. There is no separate backoffice bundler. Authenticate a synthetic user and pass a private JSON header file to Lighthouse via `--extra-headers` for the directory only. Never commit that file or raw authenticated reports.
- Run the website's Lighthouse CLI with `--chrome-flags="--headless" --only-categories=performance,accessibility,best-practices,seo`. Measure `http://127.0.0.1:3174/` and `/application.html` with default mobile and `--preset=desktop`. Measure `http://127.0.0.1:8174/backoffice/suppliers/` on desktop.
- Standard public scores already reached the ceiling. To isolate transfer cost, repeat the homepage on mobile with `--throttling.rttMs=400 --throttling.throughputKbps=400` in both rounds. This is a supplemental simulation, not a field sample.

## Agent review and priorities

I installed the [Performance skill](https://github.com/addyosmani/web-quality-skills/tree/afa8da9/skills/performance) at revision `afa8da9` in an isolated tools directory. I applied its server response, critical path and runtime checks to both production traces and sources.

1. **Server timing.** Local response times were low, but the website build only minified CSS and FastAPI mounted raw static files. Both transferred uncompressed text. Enable compression for these assets. Keep private API data separate.
2. **Largest Contentful Paint.** On the constrained link, the homepage missed 2.5 seconds. The browser had to fetch the full stylesheet before painting text. HTML, CSS and translations accounted for 47,777 bytes including headers. Compress these first. Neither page depends on an external font or hero photo.
3. **Layout stability.** The public pages showed no shift. The directory starts with an empty table and populates its filter options and rows asynchronously. Monitor the shell and filter width as data arrives.
4. **Interaction.** Total blocking time was zero. Navigation audits cannot establish field INP. Test actual form controls and filters instead of claiming a field result.
5. **Other failures.** The directory omitted its icon link, causing a failed browser request to /favicon.ico. Its head also lacked a description. Supply the brand icon and a concise page summary without changing access controls.

## Reuse candidates

- In `uis/backoffice/suppliers/index.html`, create and edit repeat the numeric rate label and input. A single template mounted by `directory.js` can own name, step, validity and optional autofocus. This prevents inconsistent validation between the two dialogs.
- In `uis/website/index.html` and `application.html`, both headers duplicate the English and Spanish button group. A build-time language switcher partial could keep accessible names and pressed states in sync. Retain both standalone HTML pages for now because a runtime-only replacement would delay navigation controls and a template build would change the direct preview workflow.
