# AGENTS.md — router and rebuild guide for the logarithmmedia.com archive

Read this before you rebuild, migrate or edit any page of the old site. It applies to any AI agent or person working from this folder.

This folder is an offline snapshot of **https://logarithmmedia.com/**, taken 2026-12-11 before the redesign went live. It exists so that any page can be rebuilt later with **the same URL and the same SEO signals**, which means no ranking changes in Google.

---

## 1. Golden rule

**The archive is the source of truth.** Reproduce all of the following **exactly**, character for character, unless the user explicitly asks for an SEO change:

- URL, path and slug, including the trailing slash
- `<title>`
- meta description, including where it is empty
- canonical
- meta robots
- Open Graph and Twitter tags
- JSON-LD schema: the same types, the same values and the same dates
- H1–H6 text and their order and levels
- body content, including wording, lists, tables, bold text and links
- internal link targets and their anchor text, and `rel` / `target` attributes
- image file names, their `/wp-content/uploads/...` paths and alt text, including where alt text is empty

Don't fix, improve, shorten or reword anything on your own. Improvements are listed separately in section 9, and each one needs the user's approval first.

You may change the visual design, CSS, layout and markup structure. You may not change what search engines read.

---

## 2. Start here (routing)

1. Open **[routes.csv](routes.csv)** (or `routes.json`). It has one row per URL with these columns: `url, path, content_type, md_file, raw_html_file, title, h1, meta_description, canonical, in_sitemap, status, rebuild, redirect_target, post_category, date_published, date_modified, schema_types, word_count, notes`.
2. Filter on `content_type` and `rebuild`.
3. For each row, open its `md_file`, which is the main source. Open `raw_html_file` only when section 4 says to.
4. Follow the route for its content type in section 5, then the procedure in section 6.

---

## 3. Folder map

| path | what it is |
|---|---|
| `AGENTS.md` | This guide |
| `README.md` | Human overview, counts, SEO findings at the time of the archive, and a table of every URL |
| `routes.csv`, `routes.json` | **Router**: every URL with its content type, archive files, rebuild yes/no and redirect target |
| `url-inventory.csv` | Every URL with status, title, meta description, canonical, robots, H1, word count and sitemap lastmod/priority. Use it as the verification baseline |
| `redirects.md`, `redirects.csv` | 3xx responses found while crawling, plus tests of http/https, www/non-www, trailing slash and case |
| `internal-links.md`, `internal-links.csv` | Every internal link edge (source, target, anchor, rel, target attribute, location), inbound link counts, broken links and orphan pages |
| `media-manifest.csv` | Every media URL with its local path, size in bytes, status, kind and the pages that use it |
| `external-embeds.csv` | Third-party embeds, which were recorded but not downloaded |
| `pages/` | **One `.md` per URL**, mirroring the URL path (`/about-us/` → `pages/about-us/index.md`, home → `pages/index.md`, `/sitemap.html` → `pages/sitemap.html.md`) |
| `media/` | Downloaded images and files at their original paths: `media/wp-content/uploads/2025/06/1.png` = `https://logarithmmedia.com/wp-content/uploads/2025/06/1.png`. `media/_external/<host>/...` holds third-party images (the Gravatar avatar and a Wikimedia image) |
| `_site-wide/navigation.md` | Header, nav and footer menu links, which are the same on every page |
| `_site-wide/sitemaps.md` | Every sitemap file and every sitemap URL with lastmod |
| `_site-wide/robots.txt` | The live robots.txt, verbatim |
| `_raw/html/` | Raw HTML of every URL, mirroring the path (`_raw/html/about-us/index.html`) |
| `_raw/sitemaps/` | Every sitemap XML, verbatim |
| `_raw/css/` | Theme and Elementor CSS files, used to find background images |
| `_raw/crawl-data.json` | Everything above as one JSON file (pages, media, sitemap data, redirect tests) |
| `_tools/` | `archive_site.py` (the crawler, which can be re-run), `build_routes.py` (rebuilds routes.csv/json from crawl-data.json), logs and `summary.json` |

---

## 4. Where each data point lives

| data point | primary source | notes |
|---|---|---|
| URL, path | `routes.csv` → `url`, `path`; `.md` front matter `url`, `path` | Always lowercase, with a trailing slash (except `*.html`) |
| Title | front matter `title` | Includes the suffix ` - Logarithm Media`. Copy it verbatim |
| Meta description | front matter `meta_description` | `""` means the live page had none. Keep it empty unless improvement 9.1 is approved |
| Meta keywords | front matter `meta_keywords` | Empty on every page |
| Canonical | front matter `canonical` | Self-referencing on every live 200 page |
| Robots | front matter `robots` and `x_robots_tag` | Live value: `index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1`. No page is noindex |
| hreflang | front matter `hreflang` | None on the site. `lang` = `en-US` |
| Open Graph / Twitter | front matter `og:` and `twitter:` maps | These include `article:published_time` and `article:modified_time` on posts, plus `twitter:label1/data1` (author and reading time) |
| Sitemap data | front matter `sitemap_lastmod`, `sitemap_files`, `in_sitemap` | Also in `_site-wide/sitemaps.md` |
| Other head meta and link tags | `.md` sections "Other meta tags" and "Head link tags" | Includes `google-site-verification`, which **must be kept** so Search Console verification survives the switch, plus `author`, `generator`, `msapplication-TileImage` and the shortlink |
| Schema JSON-LD | `.md` section "Schema JSON-LD" | Block 1 is the Yoast `@graph`, which is the real schema. Copy it verbatim and swap only the URLs if the domain ever changes. Block 2 on most pages (`{"@context":"http://schema.org","data":{"r":"..."}}`) is a plugin artifact, not real schema, and doesn't need to be reproduced |
| Headings | `.md` section "Headings outline" | In document order with level. Entries marked _(in footer)_ / _(in popup)_ belong to site-wide parts and are not page content |
| Body content | `.md` section "Body content" (Markdown) | The header, nav, footer, popups, scripts and the theme title bar have been removed. Forms appear as `[FORM: fields = ...]` |
| Internal / external links | `.md` sections "Internal links" and "External links"; `internal-links.csv` | `location` = body / header / nav / footer / popup |
| Images | `.md` section "Images" (original src, largest srcset, local file, alt, title, size); `media-manifest.csv` | Body images are embedded inline as `![alt](../../media/...)` relative links |
| Site-wide menus and footer | `_site-wide/navigation.md` | |
| Exact markup or ambiguous content | `raw_html_file` | See below |

**When to fall back to the raw HTML (`_raw/html/...`)**

- **Responsive duplicates.** Elementor sometimes builds separate desktop and mobile copies of a section, which the Markdown then shows twice (on `/web-development/`, for example, the pricing and services blocks repeat). There are 18 pages with `elementor-hidden-*` elements. In the raw HTML, find the elements with `elementor-hidden-desktop`, `elementor-hidden-tablet`, `elementor-hidden-mobile` or `elementor-hidden-mobile_extra`. The copy that is **not** hidden on desktop is the true version. Rebuild that one section once.
- **Empty headings.** Some pages have empty `### ` headings in the Markdown (decorative headings or plan names in the HTML). Check the raw HTML before you drop them.
- **Anything that looks garbled** or lost in conversion, such as tables, icon text, counters or tab and accordion content.
- **The visible breadcrumb text** (`class="pxl-breadcrumb"`). The theme's page title bar is not included in the Markdown body. Its H1 is listed in the Headings outline.

---

## 5. Route table by content type

Counts are taken from `routes.csv` (85 URLs).

| content_type | count | URL pattern | md files | rebuild |
|---|---|---|---|---|
| `home` | 1 | `/` | `pages/index.md` | yes |
| `blog_post` | **29** | `/<post-slug>/` (top level, **no** `/blog/` prefix) | `pages/<slug>/index.md` | yes |
| `static_page` | 6 | `/about-us/`, `/contact-us/`, `/privacy-cookie-policy/`, `/terms-of-service/`, `/refund-cancellation-policy/`, `/google-form-contact/` | `pages/<slug>/index.md` | yes |
| `service_landing_page` | 5 | `/services-2/`, `/web-development/`, `/web-development-landing-uae/`, `/digital-marketing/`, `/ecommerce-webdesign/` | `pages/<slug>/index.md` | yes |
| `case_study_index` | 1 | `/case-studies/` | `pages/case-studies/index.md` | yes |
| `service_detail` | 9 | `/service/<slug>/` | `pages/service/<slug>/index.md` | yes |
| `case_study` | 2 | `/portfolio/<slug>/` | `pages/portfolio/<slug>/index.md` | yes |
| `category_archive` | 4 | `/category/<slug>/` (digital-marketing, seo, uncategorized, website-design) | `pages/category/<slug>/index.md` | yes (generated listing) |
| `category_archive_paged` | 2 | `/category/uncategorized/page/2/`, `/page/3/` | `pages/category/uncategorized/page/N/index.md` | yes (generated) |
| `case_category_archive` | 2 | `/case-category/advertisement/`, `/case-category/smm/` | `pages/case-category/<slug>/index.md` | yes (generated) |
| `author_archive` | 1 | `/author/admin/` | `pages/author/admin/index.md` | yes (generated) |
| `author_archive_paged` | 3 | `/author/admin/page/2/` – `/page/4/` | `pages/author/admin/page/N/index.md` | yes (generated) |
| `html_sitemap` | 4 | `/sitemap.html` (in the sitemap) plus `/page-sitemap.html`, `/post-sitemap.html`, `/sitemap-misc.html` | `pages/*.html.md` | regenerate with a sitemap plugin; don't hand-build |
| `post_type_archive_redirect` | 2 | `/portfolio/` → `/case-studies/`, `/service/` → `/service/search-engine-optimization-seo/` | archived for reference | **no**: keep the 301s |
| `theme_template` | 14 | `/pxl-template/*` | archived for reference | **no — do not rebuild**. They 301 to home. See 9.4 |

### 5.1 Blog posts (29): `content_type = blog_post`

- **URL:** a top-level slug with a trailing slash, e.g. `/website-design-mistakes-that-reduce-conversions/`. **Never** add `/blog/` or a date prefix. `/blog/` returns 404 on the live site.
- **Source:** `pages/<slug>/index.md`. `routes.csv` gives `post_category`, `date_published` and `date_modified` for every post.
- **Categories (one each):** digital-marketing 4, seo 3, website-design 2, uncategorized 20. These were read from the category archive listings. Only the 9 categorised posts carry `articleSection` in their schema. The 20 posts published 2026-03-10 are in "Uncategorized" and have no `articleSection`.
- **Dates:** 9 posts were published between 2025-12-26 and 2026-01-31, and 20 on 2026-03-10. Keep `datePublished` exactly. Keep `dateModified` unless the content really changes.
- **Template elements, in page order:**
  1. The theme title bar with the **H1 = post title** (the title without ` - Logarithm Media`). Visible breadcrumb: `Home › <Category name> › <Post title>`.
  2. A meta line: the date (e.g. "January 9, 2026") and "by [admin](/author/admin/)". This is the first lines of the Markdown body.
  3. **Article content**: everything after the meta line and **before `Share:`**. This is the part to reproduce verbatim. Some posts open with an H2 that repeats the title, so keep it if it is there. Section headings are H2, sometimes wrapped in bold (`## **Final Thoughts**`). Keep the heading level and the text.
  4. Share links (Facebook, Twitter, Pinterest, Google, LinkedIn).
  5. An author box (Gravatar avatar plus an "admin" H3 linking to `/author/admin/`).
  6. A comment form (H3 "Make a comment") with the fields author, email, comment and the cookies-consent checkbox.
  7. The site-wide footer and the popup.
- **No featured image and no in-content images** on any post. There is no `og:image` on posts either, so don't invent one. Adding one is improvement 9.6.
- **Meta description:** **empty on all 29 posts.** `og:description` is the automatic excerpt ending in ` […]`. Copy it verbatim.
- **Schema (Yoast `@graph`):** `Article` (headline, author → Person "admin", datePublished, dateModified, wordCount, articleSection when categorised, inLanguage en-US, potentialAction CommentAction), `WebPage`, `BreadcrumbList` (2 items: Home → post title), `WebSite` (with SearchAction), `Organization` (logo ImageObject) and `Person` (admin, Gravatar image).
- **Internal links inside the content** (e.g. "conversion-focused websites" → `/web-development/`) must keep the same target and anchor text. Each post's "Internal links" table, filtered to `location = body`, lists them.

### 5.2 Home: `content_type = home`

- `pages/index.md`. Title "Digital Marketing Strategies for Business Growth - Logarithm Media". The meta description and `og:image` (`/wp-content/uploads/2025/06/1.png`) are set.
- **There is no H1 in the page content.** The first heading is the H2 "Drive More Leads & Sales with Data Driven Digital Marketing". Keep it that way unless improvement 9.2 is approved.
- Schema: `WebPage`, `WebSite` + `SearchAction`, `Organization`, `BreadcrumbList`, `ImageObject`.

### 5.3 Static pages (6)

- `about-us` (has a meta description). `contact-us`, `privacy-cookie-policy`, `terms-of-service`, `refund-cancellation-policy` and `google-form-contact` have **none**.
- The H1 is the page name in the theme title bar (e.g. "Contact Us", "Privacy & Cookie Policy").
- `/contact-us/` contains a Contact Form 7 form. Its fields are listed in the body as `[FORM: ...]`: your-name, last-name, your-email, your-phone, your-message.
- `/google-form-contact/` is nearly empty (15 words) and has no inbound internal links (it is an orphan). Rebuild it as it is.
- Schema: `WebPage`, `BreadcrumbList`, `WebSite`, `Organization`.

### 5.4 Service landing pages (5)

- `/services-2/` is the "Our Services" overview: 9 numbered service cards linking to `/service/*`. `/services/` 301-redirects here.
- `/web-development/` is a long Elementor sales page with pricing plans, a services grid, testimonials and an FAQ. **Its only H1 is "E-Commerce Solutions"**, in the middle of the page. Keep it. It contains responsive duplicates (see section 4).
- `/web-development-landing-uae/` and `/digital-marketing/` have **no H1**.
- `/ecommerce-webdesign/` is **empty on the live site**: its only content is the title bar H1 "Ecommerce Webdesign". It is also an orphan.
- `/web-development/` and `/digital-marketing/` have meta descriptions. The other three don't.

### 5.5 Service detail pages (9): `/service/<slug>/`

- The slugs are content-marketing, e-commerce, email-marketing, market-research, pay-per-click-ppc-advertising, search-engine-marketing, search-engine-optimization-seo, social-media-marketing and web-design-development.
- Shared template: the H1 is the service name in the title bar, then an intro paragraph. The H3s are "Over the …, We've …", then "Service Options" (a bullet list whose items link to `#`), 2–3 images from `/wp-content/uploads/2023/06/`, then closing paragraphs. A service sidebar comes from the theme template.
- 8 of the 9 have a meta description. `web-design-development` doesn't.
- `/service/` (the archive) 301-redirects to `/service/search-engine-optimization-seo/`. Keep that redirect.

### 5.6 Case studies (2) and the case study index

- `/portfolio/ppc-advertising/` and `/portfolio/social-media-marketing/`. The H1 is the project name, then H3s "Project Information" and the project name, then the brief. Neither has a meta description.
- `/case-studies/` is a grid linking to both. `/portfolio/` 301-redirects to it.
- Case categories: `/case-category/advertisement/` and `/case-category/smm/`. Both are orphans with no inbound links.

### 5.7 Category and author archives (generated)

- Each one is a listing of posts. Every entry has: an H2 linking to the post, an excerpt ending in `…`, and a "Read Article" link. Titles follow the pattern `<Name> Archives - Logarithm Media`. Schema: `CollectionPage` (author pages: `ProfilePage` + `Person`).
- `/category/uncategorized/` has 3 pages and `/author/admin/` has 4. **Keep the same pagination URLs** (`/page/N/`), and use the same posts per page and order as the archive (newest first). If the new CMS generates these automatically, just check that the URLs and titles match.

### 5.8 HTML sitemaps

- `/sitemap.html` (H1 "XML Sitemap Index") is listed in `sitemap-misc.xml`. `/page-sitemap.html`, `/post-sitemap.html` and `/sitemap-misc.html` are XML served at `.html` addresses by the "Google XML Sitemaps" plugin. Keep these URLs working, or 301 them to the new XML sitemap (ask the user which).

### 5.9 Theme templates (14): **do not rebuild**

- `/pxl-template/*` are Elementor header, footer and sidebar templates of the theme. Each one already 301s to `https://logarithmmedia.com` and canonicalises to `/`. They should not be pages.

---

## 6. Rebuild procedure

### 6.1 One page

1. Find the row in `routes.csv`. Confirm `rebuild = yes` and note the `content_type`.
2. Open `md_file`. From the front matter, set the URL/slug, `<title>`, meta description (or none), canonical, robots, `og:*` and `twitter:*`.
3. Recreate the content from **Body content**. Check the heading levels and order against **Headings outline**: same text, same levels, same order, ignoring footer and popup entries. Resolve any responsive duplicates using the raw HTML (section 4).
4. Use each content link's exact `href`, anchor text, `rel` and `target` from the **Internal links** and **External links** tables.
5. For images, use the same file at the same path (6.3), with the same `alt` (empty stays empty) and `title`, and the width and height from the **Images** table.
6. Schema: paste block 1 from **Schema JSON-LD** verbatim, or configure the SEO plugin until it outputs an identical graph. Compare `@type`s with the `schema_types` column.
7. Add the site-wide header, footer and menus from `_site-wide/navigation.md`, unless the redesign replaces them. Menu changes affect internal linking, so list them for the user.
8. Run the checklist in section 8.

### 6.2 Batch: all 29 blog posts

```text
rows = routes.csv where content_type == "blog_post"        # 29 rows, sorted by date_published
for row in rows:
    md   = read(row.md_file)
    fm   = YAML front matter of md
    body = text between the "## Body content" heading and the line "Share:",
           minus the leading date line and "by admin" line
    create post:
        slug            = row.path stripped of slashes        # top-level, no /blog/
        title (SEO)     = fm.title                           # with " - Logarithm Media"
        post title / H1 = fm.title minus " - Logarithm Media" (= Article.headline in schema)
        content         = body (Markdown -> HTML, keep H2/H3, lists, bold and links exactly)
        category        = row.post_category
        author          = admin  (archive URL /author/admin/)
        published date  = row.date_published   # exact, with time and +00:00
        modified date   = row.date_modified
        meta description= fm.meta_description  # empty for all 29: leave empty unless approved
        featured image  = none
    verify against section 8
```

- If the new site runs WordPress with Yoast, the schema and OG tags are produced automatically from the fields above. Compare the output with block 1 of the archived JSON-LD.
- If the new site is static or headless, render the head tags and JSON-LD from the front matter and the archived JSON-LD.
- Re-create the 4 category archives and the author archive at the same URLs (5.7).

### 6.3 Media

- Copy the **contents** of `media/wp-content/` to the new site's web root as `/wp-content/`, so `media/wp-content/uploads/2023/06/1-6.jpg` is served at `https://logarithmmedia.com/wp-content/uploads/2023/06/1-6.jpg`. The files are already in that folder layout, so a direct copy keeps every image URL the same.
- `media/wp-content/uploads/elementor/thumbs/` holds Elementor-generated thumbnails used on pages. Keep them at the same paths.
- `media/_external/` holds third-party images (the Gravatar avatar and a Wikimedia file). Don't host these under `/wp-content/`. Reference the original URL, or a local copy at any path.
- **If image paths must change** (a new CMS, a CDN or format conversion), add a **301 redirect from every old `/wp-content/uploads/...` URL to its new URL**. `media-manifest.csv` lists every original URL and the pages using it. Keep the file names and alt text the same.
- Two images were already missing on the live site (404): `/wp-content/uploads/2023/06/market-research.jpg` and `/wp-content/uploads/2023/07/case-study-ppc.jpg`. They are not in the archive (see 9.8).

---

## 7. Redirects and host rules (must keep)

Host rules, observed live (see `redirects.md`):

| request | live behaviour | keep |
|---|---|---|
| `http://logarithmmedia.com/x/` | 301 → `https://logarithmmedia.com/x/` | yes |
| `https://www.logarithmmedia.com/x/` | 301 → `https://logarithmmedia.com/x/` | yes: **non-www is primary** |
| `http://www.logarithmmedia.com/x/` | 301 → `https://www…` → 301 → `https://logarithmmedia.com/x/` (2 hops) | yes; one hop would be better |
| `https://logarithmmedia.com/x` (no slash) | 301 → `/x/` | yes: **trailing slash is canonical** |
| `https://logarithmmedia.com/ABOUT-US/` (uppercase) | 200, with the canonical pointing to the lowercase URL | the canonical tag handles this |
| `/index.php` | 301 → `/` | yes |

Path redirects (from `redirects.csv`):

| source | code | target |
|---|---|---|
| `/portfolio/` | 301 | `/case-studies/` |
| `/service/` | 301 | `/service/search-engine-optimization-seo/` |
| `/services/` | 301 | `/services-2/` |
| `/home/` | 301 | `/` |
| `/pxl-template/*` (14 URLs) | 301 | `/`: keep, or retire with approval (9.4) |

`/blog/` and `/?p=1` returned **404** on the live site. Nothing to preserve there.

Any URL in `routes.csv` with `rebuild = yes` that the new site does **not** recreate needs a 301 to its closest equivalent, and the user must approve that. Never leave a former 200 URL returning 404.

Keep robots.txt equivalent to `_site-wide/robots.txt` (allow everything, with the sitemap lines). Make sure the new XML sitemap lists the same URLs (`_site-wide/sitemaps.md`).

---

## 8. Verification checklist (for each page)

Compare the rebuilt page with `url-inventory.csv`, `routes.csv` and the page's `.md`:

- [ ] The URL returns **200** at exactly `routes.csv.url`, the no-slash version 301s to it, and http/www 301 to it
- [ ] `<title>` == front matter `title`
- [ ] meta description == `meta_description` (absent if it was empty)
- [ ] canonical == `canonical`. robots == `robots`. No accidental `noindex`
- [ ] `og:*` / `twitter:*` match
- [ ] The H1 matches the `h1` column of `routes.csv` (empty means no H1 in the content). H2–H6 match the **Headings outline**, ignoring footer and popup entries
- [ ] Word count is close to `word_count` (±5%; the template chrome counts too)
- [ ] Every body internal link in the `.md` is present with the same href and anchor
- [ ] Every image resolves at its original `/wp-content/uploads/...` URL (or 301s to its new URL) with the same alt text
- [ ] JSON-LD contains the same `@type`s as `schema_types`, with the same `headline` and dates for posts. Check it with Google's Rich Results Test
- [ ] The page is listed in the new XML sitemap if `in_sitemap = yes`

For a batch: every `rebuild = yes` row returns 200, every `redirect_target` row returns 301 to its target, and no URL in `internal-links.csv` returns 4xx.

---

## 9. Optional SEO improvements: **user approval required for each**

The archive records the site **as it was**. These were found during archiving. Do not apply any of them without explicit approval.

1. **Missing meta descriptions: 55 URLs**, including all 29 posts, contact-us, services-2, terms, privacy, refund, the landing pages and 1 service page. The full list is in `README.md`.
2. **No H1** on `/`, `/digital-marketing/` and `/web-development-landing-uae/`. The only H1 on `/web-development/` is "E-Commerce Solutions", which doesn't match the topic.
3. **Popup H1 on every page.** The site-wide popup contains `<h1>Want to talk about your website?</h1>`, which gives every page a second H1 in the HTML. If the popup is kept, use a non-heading element.
4. **Theme template URLs in the sitemap.** The 14 `/pxl-template/*` URLs are listed in `pxl-template-sitemap.xml` but 301 to home. Leave them out of the new sitemap. Whether to keep their 301s or let them 410 is the user's choice.
5. **Images without alt text: 619 occurrences** (counting repeats across pages). Each page's Images table lists them.
6. **No featured image and no `og:image` on posts.** Social shares have no picture.
7. **Orphan pages** (in the sitemap, with no inbound internal links): `/google-form-contact/`, `/ecommerce-webdesign/` (also empty), `/case-category/advertisement/`, `/case-category/smm/` and `/sitemap.html`.
8. **Two images missing on the live site:** `2023/06/market-research.jpg` and `2023/07/case-study-ppc.jpg`. Pages reference them, but the files 404.
9. **2-hop redirect** for `http://www.` (section 7). It could be one hop.
10. **Two sitemap systems.** Both Yoast (`/sitemap_index.xml`) and Google XML Sitemaps (`/sitemap.xml`, `*.html`) are active. Pick one for the new site and redirect the other's URLs.
11. **20 posts in "Uncategorized"** with no `articleSection`.
12. Service Options list items link to `#`.

---

## 10. Re-running the archive

From `_tools/`: `python archive_site.py`, which takes about 10 minutes and needs `requests`, `beautifulsoup4` and `markdownify`, then `python build_routes.py`. Re-run only while the **old** site is still live. After launch it would archive the new site instead.
