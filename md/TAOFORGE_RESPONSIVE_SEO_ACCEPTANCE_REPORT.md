# TaoForge Responsive, SEO and Cross-Browser Acceptance

## Attempted verification

The repository's Playwright accessibility suite was executed with:

```text
node qa_accessibility.cjs
```

The run could not connect to the local browser target (`127.0.0.1:13001`). A
local Next development server was started on port 3000, but the sandboxed
browser process could not reach that process either. Therefore no new browser
screenshots or Lighthouse measurements are claimed from this run.

## Repository-controlled SEO changes

- Generated `/sitemap.xml` route exists.
- Generated `/robots.txt` route exists.
- Workspace metadata is `noindex,nofollow`.
- Public canonical, Open Graph, Twitter and favicon metadata remain configured.
- `npm run typecheck` passes.

## Browser coverage

Chrome, Firefox and Safari acceptance: **not verified in this run** because the
browser target was unreachable. Existing historical Chrome/accessibility
evidence remains separate and is not reclassified as new acceptance.

## Remaining action

Run `qa_accessibility.cjs`, a full viewport matrix and Lighthouse against a
reachable production build or deployed target. Do not mark cross-browser or
Core Web Vitals acceptance complete until those commands produce evidence.
