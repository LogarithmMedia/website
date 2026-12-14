# Portfolio projects

Each JSON file in this folder is one client project. `src/build.py` reads every file here and renders:

- the project card on the Work hub (`/case-studies/`) and on the case-category views
  (`/case-category/advertisement/`, `/case-category/smm/`), and
- the project's detail page at `route`, from one shared template.

Adding a project means adding one file here, adding its route to `docs/seo-url-mapping.csv`
(`content_type` `case_study`, `expected_status` `200`) and registering its images in
`src/design/media/catalog.json`. Then run `python src/build.py` and `python src/verify.py`.

Only write what is verifiable: the client's public website or channel, an approved archived case
study, or the service LogarithmMedia delivered. Never invent metrics, timelines, results or quotes.

## Fields

| Field | Required | Notes |
| --- | --- | --- |
| `slug` | yes | Same as the file name. |
| `route` | yes | Public URL of the detail page, e.g. `/portfolio/<slug>/`. |
| `archive_route` | no | Set for pages that existed on the old site. Title, meta, schema and the archived text come from `old-site-archive/`; `verify.py` checks that every archived sentence still appears on the page. |
| `seo` | new pages | `title` and `description` for pages without an archive. Used for `<title>`, meta description, Open Graph and the `CreativeWork` JSON-LD. |
| `category` | no | `{label, route}` of an archived case-category page that lists this project. |
| `client`, `industry`, `location` | yes | Shown in the hero facts and on cards. |
| `sector` | yes | Industry filter id: `technology`, `retail`, `manufacturing` or `media` (labels in `PORTFOLIO_SECTORS` in `build.py`). |
| `services` | yes | Service filter ids: `seo`, `ppc`, `social`, `youtube`, `web`, `ecommerce`, `proposals` (labels in `PORTFOLIO_SERVICES`). |
| `type` | yes | `Case study`, `Website project` or `Content & creative`. |
| `year`, `timeline` | no | Only when known. Omit otherwise. |
| `featured`, `order` | yes | `order` drives the default "Featured" sort; `featured` marks the card. |
| `title` | yes | The page `<h1>`. For archived pages it must stay the archived H1. |
| `headline` | yes | One sentence under the H1. |
| `outcome` | yes | One line on the card. Only documented outcomes. |
| `summary` | yes | Client overview paragraphs. |
| `challenge`, `approach` | yes | Blocks: a string is a paragraph, `{"lead": "…"}` an emphasised line, `{"heading": "…"}` a sub-heading, `{"list": […], "ordered": true}` a list. |
| `deliverables` | yes | Short list. |
| `tools` | no | `{intro, items}`. |
| `results` | no | `{items, source}`. Only results already documented, with the source noted. |
| `testimonial` | no | `{quote, name, role}`. Verbatim, approved quotes only. |
| `link` | no | `{href, label, display?}` of the client's public site or channel (`display` overrides the shortened URL in the facts panel). Rendered with `rel="nofollow noopener noreferrer"`. |
| `images` | yes | `[{id, caption}]` media catalog ids. The first is the card and hero image; the rest form the gallery. |
