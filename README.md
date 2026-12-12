# website

The LogarithmMedia agency website.

## Role

Source code for the agency's own site.

## What belongs here

- Site code
- Deployment notes

## What does not belong here

- Copy drafts (content)
- Client sites

## Layout

| Folder | Purpose |
| --- | --- |
| `src/` | Site source |
| `public/` | Static assets |
| `docs/` | Deployment and architecture notes |

## Related

- Repo map and routing: `LogarithmMedia/Progress-Memory`
- Policies: `LogarithmMedia/core`

## Build and verify the migration

Use Python 3.13 from the repository root. `old-site-archive/` is the immutable legacy source and `src/design/` contains the pinned approved design and current Media Library assets. The generator produces `dist/` (ignored by Git).

```sh
python -m pip install -r requirements.txt
python src/build.py
python src/verify.py
python src/server.py
```

The local preview listens on `127.0.0.1:8080`. The verifier writes `docs/verification.json`; it checks archived routes, titles, metadata, schema, article text and links, image availability, sitemap and a local SMTP simulation. See `docs/seo-url-mapping.csv` for the complete inventory and `docs/build-decisions.json` for heading changes and media redirects. The approved Human Led designs replace legacy service headings where their copy differs. The archive is never served.

## Coolify staging and release

- Create an isolated Dockerfile application for this repository and migration branch, exposing container port 8080 with a command health check `python /app/src/healthcheck.py` (probes `/healthz`; the slim image does not include curl or wget). Use a staging hostname and access protection; keep it out of search indexing. The application serves the final URL paths directly.
- Set `SITE_ALLOWED_ORIGINS` to the exact HTTPS staging origin. Set `TRUST_PROXY=1` only if the upstream proxy sanitizes forwarded headers and direct access to the container is blocked. Keep `CANONICAL_HOST_ENFORCE=0` in staging.
- Configure the existing Google Workspace SMTP relay or authenticated SMTP via Coolify environment variables (`SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY`, `SMTP_FROM`, and if required `SMTP_USER`, `SMTP_PASSWORD`). Use TLS, and a sender approved by the Workspace administrator. Recipient is fixed in the application to `contact@logarithmmedia.com`. Do not commit credentials. Test a real enquiry and confirm inbox receipt before release.
- Once production is approved, configure TLS for apex and www, permanent HTTP and www redirects at the edge, and `CANONICAL_HOST_ENFORCE=1` behind the verified proxy. Confirm old XML sitemap redirects, every archived route, and an end-to-end email delivery on the staging candidate first. Keep the previous deployment available for rollback. Submit the unified sitemap after production cutover.

The local verifier covers routing and the simulated SMTP path. Actual Coolify container build, proxy configuration, mailbox receipt and search performance require staging/production validation. Existing titles and metadata are preserved; missing descriptions were deferred. Unmatched old media URLs are listed in the build decisions for review; current visible imagery uses the Media Library. Search rankings cannot be guaranteed by migration checks alone.
