# PolicyLens dashboard

The dashboard loads one disclosure-reviewed aggregate release and renders ten linked research pages. A visitor can switch models, compare states, explore event time and download results. No browser-side model refits take place. The static build uses no keys, cookies, analytics or remote fonts. Hash links such as `#inference` work on a subpath without server rewrites.

## Local build and tests

Run these commands in this folder using Node 22.12 or later. The browser checks use Playwright Chromium if installed, then a local Chrome installation. Set `CHROME_PATH` to an explicit executable when needed.

```sh
npm ci
npm run build
npm run qa
npm run preview
```

If neither browser is available, run `npx playwright install chromium` before QA. The preview binds to 127.0.0.1 on port 4173. The QA script creates its own temporary server on loopback. To test another local launcher, set `BASE_URL` to its root URL with a trailing slash. Set `QA_SHOTS=1` to refresh desktop screenshots in the repository and `QA_REVIEW=1` for full-page visual reviews in the system temporary directory.

The checks exercise ten routes at 1440, 1280, 768, 390 and 320 pixels. Axe runs WCAG 2.0 and 2.1 A/AA tagged checks at desktop and phone widths. These automated scans do not certify accessibility. Review desktop and mobile exports, keyboard focus, chart labels and color contrast after changing the data or design.

## Release boundaries

- The Vite build checks a narrow allowlist before copying `public/`. Run the repository’s Python validation and inspect the release contents first. Never put respondent data, source research documents, development secrets or private notes here.
- Upload only the reviewed contents of `dist/` to an approved static host after release authorization. The included Netlify configuration assumes this folder is the site’s base. No domain, remote deployment or external account is configured.
- Leave `VITE_ENABLE_GUIDE` unset for the public release. The local, opt-in guide requires its matching same-origin service. No private token belongs in a Vite environment variable.
- Public Sans and Source Serif 4 are delivered locally through Fontsource. US Atlas provides projected state boundaries derived from the 2017 Census cartographic files. The build writes dependency license notices to `dist/THIRD_PARTY_NOTICES.txt`.

## Important distinctions

The policy map and demographic filters affect observed averages only. The causal inference explorer displays original and state-clustered models alongside a separate group-time design. A common graphic lets readers compare intervals while the accompanying text specifies how the targets differ. State composition can vary across event horizons. Descriptive intervals show cross-state variation with a t reference and do not estimate the full ACS survey design variance.

CSV files preserve the original model scale. Convert binary slopes to percentage points by multiplying by 100. The BLS unemployment level is already a percentage. Hours retain weekly units. Excluded states have blank sample fields. The assistant operates on the complete release independently of other page filters.
