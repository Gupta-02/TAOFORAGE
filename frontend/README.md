# Frontend

TaoForge’s Next.js interface currently lives in the repository-level [`app/`](../app/) directory because Next.js resolves routes from the project root.

This folder is the frontend ownership boundary for future UI work. Keep route components, visual components, theme tokens, wallet UI, and browser-facing integrations documented here before moving the Next.js root in a coordinated deployment change.

Key areas:

- [`../app/`](../app/) — routes and React components
- [`../public/`](../public/) — browser assets
- [`../package.json`](../package.json) — frontend scripts and dependencies
- [`../next.config.mjs`](../next.config.mjs) — API rewrite configuration
