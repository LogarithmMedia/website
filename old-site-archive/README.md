# logarithmmedia.com — SEO preservation archive

> **AI agents / rebuilding a page: read [AGENTS.md](AGENTS.md) first.** It is the router and rebuild guide; [routes.csv](routes.csv) maps every URL to its content type and archive files.

Offline snapshot of the live site **https://logarithmmedia.com/** taken **2026-12-11T12:45:10+00:00** (UTC), before the redesign replaced it. It holds every URL, its metadata, content, headings, links, schema and media, so the site can be rebuilt with identical URLs and SEO signals.

## How it was made

`_tools/archive_site.py` (Python, requests + BeautifulSoup + markdownify):

1. Read `robots.txt` and every sitemap it and `/sitemap.xml` point to (recursively through sitemap indexes). Raw files in `_raw/sitemaps/`.
2. Requested each URL once without following redirects (status + Location), then fetched the final page. Raw HTML in `_raw/html/` mirroring the URL path. Browser User-Agent, ~0.7 s between requests, one retry on failure.
3. Followed internal links to find pages missing from the sitemaps (excluding wp-admin, feeds, query strings, files); cap 500 pages.
4. Extracted titles, meta, canonical, robots, hreflang, Open Graph, Twitter, JSON-LD, headings, body content (as Markdown, header/nav/footer stripped), links and images.
5. Downloaded every image and file referenced (img/srcset, CSS backgrounds, og:image, icons, uploads referenced in Elementor data) to `media/`, mirroring the original path (e.g. `media/wp-content/uploads/2025/09/x.webp`).

## Counts

| item | count |
|---|---|
| Sitemap files read | 12 |
| Unique sitemap URLs | 77 |
| Pages archived (total) | 85 |
| — from sitemaps | 77 |
| — discovered via links, not in sitemap | 8 |
| Media files downloaded | 156 |
| Media total size | 8.3 MB |
| Media references that failed / skipped | 3 |
| Third-party embeds recorded (not downloaded) | 1 |
| Redirects met while crawling | 16 |
| Redirect variant tests | 39 |
| Broken internal link edges | 0 |
| Orphan sitemap pages | 19 |

## Folder map

- `pages/` — one Markdown file per URL (front matter = all SEO fields; then headings, body, links, images, schema)
- `media/` — downloaded images/files at their original paths; `media/_external/` for third-party images
- `_site-wide/` — `navigation.md` (header/footer menus), `sitemaps.md`, `robots.txt`
- `_raw/` — raw sitemaps, raw HTML, theme/upload CSS, `crawl-data.json` (everything as JSON)
- [url-inventory.csv](url-inventory.csv), [internal-links.md](internal-links.md) / [.csv](internal-links.csv), [redirects.md](redirects.md) / [.csv](redirects.csv), [media-manifest.csv](media-manifest.csv), [external-embeds.csv](external-embeds.csv)

## SEO findings at time of archive

- noindex pages: 0
- Missing meta description: 55
  - https://logarithmmedia.com/sitemap.html
  - https://logarithmmedia.com/website-design-mistakes-that-reduce-conversions/
  - https://logarithmmedia.com/why-every-small-business-needs-digital-marketing-in-2026/
  - https://logarithmmedia.com/how-digital-marketing-generates-quality-leads-for-businesses/
  - https://logarithmmedia.com/common-digital-marketing-mistakes-small-businesses-make/
  - https://logarithmmedia.com/local-seo-how-small-businesses-can-rank-on-google-maps/
  - https://logarithmmedia.com/seo-vs-google-ads-which-one-is-better-for-your-business/
  - https://logarithmmedia.com/what-is-seo-and-how-it-helps-businesses-grow-organically/
  - https://logarithmmedia.com/how-digital-marketing-strategies-are-changing-in-2026/
  - https://logarithmmedia.com/why-every-business-needs-a-professionally-built-website-in-2026/
  - https://logarithmmedia.com/how-a-professionally-designed-website-improves-your-digital-marketing-results/
  - https://logarithmmedia.com/seo-agency-vs-in-house-seo-which-is-better-for-your-business/
  - https://logarithmmedia.com/10-reasons-why-your-business-needs-an-seo-agency-in-2026/
  - https://logarithmmedia.com/the-future-of-digital-marketing-in-2026-what-businesses-should-expect/
  - https://logarithmmedia.com/10-key-features-every-professional-business-website-must-have/
  - https://logarithmmedia.com/online-ads-trends-every-business-should-watch-in-2026/
  - https://logarithmmedia.com/ppc-mistakes-to-avoid-and-best-practices-for-high-roi/
  - https://logarithmmedia.com/top-ppc-trends-businesses-should-know-in-2026/
  - https://logarithmmedia.com/how-to-launch-a-successful-ppc-campaign-for-your-business-in-2026/
  - https://logarithmmedia.com/how-to-choose-the-best-type-of-online-ad-for-your-business-goals/
  - https://logarithmmedia.com/complete-guide-to-types-of-online-ads-for-businesses-in-2026/
  - https://logarithmmedia.com/what-is-zero-click-seo-and-why-it-matters-for-your-business-in-2026/
  - https://logarithmmedia.com/zero-click-seo-strategy-how-to-win-search-visibility-even-without-clicks/
  - https://logarithmmedia.com/zero-click-searches-challenges-and-new-seo-opportunities/
  - https://logarithmmedia.com/how-to-increase-organic-traffic-to-your-website-in-2026-proven-strategies/
  - https://logarithmmedia.com/12-effective-ways-to-drive-more-organic-traffic-to-your-website/
  - https://logarithmmedia.com/beginners-guide-to-growing-organic-traffic-with-seo-in-2026/
  - https://logarithmmedia.com/digital-marketing-predictions-for-businesses-in-2026-what-to-prepare-for/
  - https://logarithmmedia.com/how-an-seo-agency-unlocks-business-growth-in-2026/
  - https://logarithmmedia.com/privacy-cookie-policy/
  - https://logarithmmedia.com/terms-of-service/
  - https://logarithmmedia.com/refund-cancellation-policy/
  - https://logarithmmedia.com/google-form-contact/
  - https://logarithmmedia.com/contact-us/
  - https://logarithmmedia.com/services-2/
  - https://logarithmmedia.com/web-development-landing-uae/
  - https://logarithmmedia.com/ecommerce-webdesign/
  - https://logarithmmedia.com/portfolio/ppc-advertising/
  - https://logarithmmedia.com/portfolio/social-media-marketing/
  - https://logarithmmedia.com/service/web-design-development/
  - https://logarithmmedia.com/category/digital-marketing/
  - https://logarithmmedia.com/category/seo/
  - https://logarithmmedia.com/category/uncategorized/
  - https://logarithmmedia.com/category/website-design/
  - https://logarithmmedia.com/case-category/advertisement/
  - https://logarithmmedia.com/case-category/smm/
  - https://logarithmmedia.com/author/admin/
  - https://logarithmmedia.com/page-sitemap.html
  - https://logarithmmedia.com/post-sitemap.html
  - https://logarithmmedia.com/sitemap-misc.html
  - https://logarithmmedia.com/category/uncategorized/page/2/
  - https://logarithmmedia.com/category/uncategorized/page/3/
  - https://logarithmmedia.com/author/admin/page/2/
  - https://logarithmmedia.com/author/admin/page/4/
  - https://logarithmmedia.com/author/admin/page/3/
- Duplicate titles: 1
  - "": https://logarithmmedia.com/page-sitemap.html, https://logarithmmedia.com/post-sitemap.html, https://logarithmmedia.com/sitemap-misc.html
- Duplicate meta descriptions: 0
- Pages with no H1 (ignoring the popup): 3
  - https://logarithmmedia.com/
  - https://logarithmmedia.com/web-development-landing-uae/
  - https://logarithmmedia.com/digital-marketing/
- Every page also carries a second H1, "Want to talk about your website?", inside the site-wide popup.
- Pages with more than one H1 (outside the popup): 0
- Canonical points elsewhere: 16
  - https://logarithmmedia.com/pxl-template/sidebar-service/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/sidebar-case/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-3/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-digital-marketing-agency-sticky/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-digital-marketing-agency/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/hidden-sidebar/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-transparent/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-lead-capture-sticky/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-lead-capture-sticky-2/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/footer-lead-capture/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/footer-digital-marketing-agency/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/header-lead-capture/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/pxl-template/footer/ → https://logarithmmedia.com/
  - https://logarithmmedia.com/portfolio/ → https://logarithmmedia.com/case-studies/
  - https://logarithmmedia.com/service/ → https://logarithmmedia.com/service/search-engine-optimization-seo/
- Missing canonical: 4
  - https://logarithmmedia.com/sitemap.html
  - https://logarithmmedia.com/page-sitemap.html
  - https://logarithmmedia.com/post-sitemap.html
  - https://logarithmmedia.com/sitemap-misc.html
- Images without alt text (all pages, incl. repeats): 619

## Verification

- Sitemap URLs with an .md file: 77 / 77
- Relative image links in pages/: 1934 checked, 0 unresolved

## Every URL

| url | status | title | archive file | in sitemap |
|---|---|---|---|---|
| https://logarithmmedia.com/ | 200 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/index.md](pages/index.md) | yes |
| https://logarithmmedia.com/sitemap.html | 200 | XML Sitemap | [pages/sitemap.html.md](pages/sitemap.html.md) | yes |
| https://logarithmmedia.com/website-design-mistakes-that-reduce-conversions/ | 200 | Website Design Mistakes That Reduce Conversions - Logarithm Media | [pages/website-design-mistakes-that-reduce-conversions/index.md](pages/website-design-mistakes-that-reduce-conversions/index.md) | yes |
| https://logarithmmedia.com/why-every-small-business-needs-digital-marketing-in-2026/ | 200 | Why Every Small Business Needs Digital Marketing in 2026 - Logarithm Media | [pages/why-every-small-business-needs-digital-marketing-in-2026/index.md](pages/why-every-small-business-needs-digital-marketing-in-2026/index.md) | yes |
| https://logarithmmedia.com/how-digital-marketing-generates-quality-leads-for-businesses/ | 200 | How Digital Marketing Generates Quality Leads for Businesses - Logarithm Media | [pages/how-digital-marketing-generates-quality-leads-for-businesses/index.md](pages/how-digital-marketing-generates-quality-leads-for-businesses/index.md) | yes |
| https://logarithmmedia.com/common-digital-marketing-mistakes-small-businesses-make/ | 200 | Common Digital Marketing Mistakes Small Businesses Make - Logarithm Media | [pages/common-digital-marketing-mistakes-small-businesses-make/index.md](pages/common-digital-marketing-mistakes-small-businesses-make/index.md) | yes |
| https://logarithmmedia.com/local-seo-how-small-businesses-can-rank-on-google-maps/ | 200 | Local SEO: How Small Businesses Can Rank on Google Maps - Logarithm Media | [pages/local-seo-how-small-businesses-can-rank-on-google-maps/index.md](pages/local-seo-how-small-businesses-can-rank-on-google-maps/index.md) | yes |
| https://logarithmmedia.com/seo-vs-google-ads-which-one-is-better-for-your-business/ | 200 | SEO vs Google Ads: Which One Is Better for Your Business? - Logarithm Media | [pages/seo-vs-google-ads-which-one-is-better-for-your-business/index.md](pages/seo-vs-google-ads-which-one-is-better-for-your-business/index.md) | yes |
| https://logarithmmedia.com/what-is-seo-and-how-it-helps-businesses-grow-organically/ | 200 | What Is SEO and How It Helps Businesses Grow Organically - Logarithm Media | [pages/what-is-seo-and-how-it-helps-businesses-grow-organically/index.md](pages/what-is-seo-and-how-it-helps-businesses-grow-organically/index.md) | yes |
| https://logarithmmedia.com/why-a-professional-website-is-important-for-business-growth/ | 200 | Why a Professional Website Is Important for Business Growth - Logarithm Media | [pages/why-a-professional-website-is-important-for-business-growth/index.md](pages/why-a-professional-website-is-important-for-business-growth/index.md) | yes |
| https://logarithmmedia.com/how-digital-marketing-strategies-are-changing-in-2026/ | 200 | How Digital Marketing Strategies Are Changing in 2026 - Logarithm Media | [pages/how-digital-marketing-strategies-are-changing-in-2026/index.md](pages/how-digital-marketing-strategies-are-changing-in-2026/index.md) | yes |
| https://logarithmmedia.com/why-every-business-needs-a-professionally-built-website-in-2026/ | 200 | Why Every Business Needs a Professionally Built Website in 2026 - Logarithm Media | [pages/why-every-business-needs-a-professionally-built-website-in-2026/index.md](pages/why-every-business-needs-a-professionally-built-website-in-2026/index.md) | yes |
| https://logarithmmedia.com/how-a-professionally-designed-website-improves-your-digital-marketing-results/ | 200 | How a Professionally Designed Website Improves Your Digital Marketing Results - Logarithm Media | [pages/how-a-professionally-designed-website-improves-your-digital-marketing-results/index.md](pages/how-a-professionally-designed-website-improves-your-digital-marketing-results/index.md) | yes |
| https://logarithmmedia.com/seo-agency-vs-in-house-seo-which-is-better-for-your-business/ | 200 | SEO Agency vs In House SEO: Which Is Better for Your Business - Logarithm Media | [pages/seo-agency-vs-in-house-seo-which-is-better-for-your-business/index.md](pages/seo-agency-vs-in-house-seo-which-is-better-for-your-business/index.md) | yes |
| https://logarithmmedia.com/10-reasons-why-your-business-needs-an-seo-agency-in-2026/ | 200 | 10 Reasons Why Your Business Needs an SEO Agency in 2026 - Logarithm Media | [pages/10-reasons-why-your-business-needs-an-seo-agency-in-2026/index.md](pages/10-reasons-why-your-business-needs-an-seo-agency-in-2026/index.md) | yes |
| https://logarithmmedia.com/the-future-of-digital-marketing-in-2026-what-businesses-should-expect/ | 200 | The Future of Digital Marketing in 2026: What Businesses Should Expect - Logarithm Media | [pages/the-future-of-digital-marketing-in-2026-what-businesses-should-expect/index.md](pages/the-future-of-digital-marketing-in-2026-what-businesses-should-expect/index.md) | yes |
| https://logarithmmedia.com/10-key-features-every-professional-business-website-must-have/ | 200 | 10 Key Features Every Professional Business Website Must Have - Logarithm Media | [pages/10-key-features-every-professional-business-website-must-have/index.md](pages/10-key-features-every-professional-business-website-must-have/index.md) | yes |
| https://logarithmmedia.com/online-ads-trends-every-business-should-watch-in-2026/ | 200 | Online Ads Trends Every Business Should Watch in 2026 - Logarithm Media | [pages/online-ads-trends-every-business-should-watch-in-2026/index.md](pages/online-ads-trends-every-business-should-watch-in-2026/index.md) | yes |
| https://logarithmmedia.com/ppc-mistakes-to-avoid-and-best-practices-for-high-roi/ | 200 | PPC Mistakes to Avoid and Best Practices for High ROI - Logarithm Media | [pages/ppc-mistakes-to-avoid-and-best-practices-for-high-roi/index.md](pages/ppc-mistakes-to-avoid-and-best-practices-for-high-roi/index.md) | yes |
| https://logarithmmedia.com/top-ppc-trends-businesses-should-know-in-2026/ | 200 | Top PPC Trends Businesses Should Know in 2026 - Logarithm Media | [pages/top-ppc-trends-businesses-should-know-in-2026/index.md](pages/top-ppc-trends-businesses-should-know-in-2026/index.md) | yes |
| https://logarithmmedia.com/how-to-launch-a-successful-ppc-campaign-for-your-business-in-2026/ | 200 | How to Launch a Successful PPC Campaign for Your Business in 2026 - Logarithm Media | [pages/how-to-launch-a-successful-ppc-campaign-for-your-business-in-2026/index.md](pages/how-to-launch-a-successful-ppc-campaign-for-your-business-in-2026/index.md) | yes |
| https://logarithmmedia.com/how-to-choose-the-best-type-of-online-ad-for-your-business-goals/ | 200 | How to Choose the Best Type of Online Ad for Your Business Goals - Logarithm Media | [pages/how-to-choose-the-best-type-of-online-ad-for-your-business-goals/index.md](pages/how-to-choose-the-best-type-of-online-ad-for-your-business-goals/index.md) | yes |
| https://logarithmmedia.com/complete-guide-to-types-of-online-ads-for-businesses-in-2026/ | 200 | Complete Guide to Types of Online Ads for Businesses in 2026 - Logarithm Media | [pages/complete-guide-to-types-of-online-ads-for-businesses-in-2026/index.md](pages/complete-guide-to-types-of-online-ads-for-businesses-in-2026/index.md) | yes |
| https://logarithmmedia.com/what-is-zero-click-seo-and-why-it-matters-for-your-business-in-2026/ | 200 | What Is Zero Click SEO and Why It Matters for Your Business in 2026 - Logarithm Media | [pages/what-is-zero-click-seo-and-why-it-matters-for-your-business-in-2026/index.md](pages/what-is-zero-click-seo-and-why-it-matters-for-your-business-in-2026/index.md) | yes |
| https://logarithmmedia.com/zero-click-seo-strategy-how-to-win-search-visibility-even-without-clicks/ | 200 | Zero Click SEO Strategy: How to Win Search Visibility Even Without Clicks - Logarithm Media | [pages/zero-click-seo-strategy-how-to-win-search-visibility-even-without-clicks/index.md](pages/zero-click-seo-strategy-how-to-win-search-visibility-even-without-clicks/index.md) | yes |
| https://logarithmmedia.com/zero-click-searches-challenges-and-new-seo-opportunities/ | 200 | Zero Click Searches: Challenges and New SEO Opportunities - Logarithm Media | [pages/zero-click-searches-challenges-and-new-seo-opportunities/index.md](pages/zero-click-searches-challenges-and-new-seo-opportunities/index.md) | yes |
| https://logarithmmedia.com/how-to-increase-organic-traffic-to-your-website-in-2026-proven-strategies/ | 200 | How to Increase Organic Traffic to Your Website in 2026 Proven Strategies - Logarithm Media | [pages/how-to-increase-organic-traffic-to-your-website-in-2026-proven-strategies/index.md](pages/how-to-increase-organic-traffic-to-your-website-in-2026-proven-strategies/index.md) | yes |
| https://logarithmmedia.com/12-effective-ways-to-drive-more-organic-traffic-to-your-website/ | 200 | 12 Effective Ways to Drive More Organic Traffic to Your Website - Logarithm Media | [pages/12-effective-ways-to-drive-more-organic-traffic-to-your-website/index.md](pages/12-effective-ways-to-drive-more-organic-traffic-to-your-website/index.md) | yes |
| https://logarithmmedia.com/beginners-guide-to-growing-organic-traffic-with-seo-in-2026/ | 200 | Beginner’s Guide to Growing Organic Traffic with SEO in 2026 - Logarithm Media | [pages/beginners-guide-to-growing-organic-traffic-with-seo-in-2026/index.md](pages/beginners-guide-to-growing-organic-traffic-with-seo-in-2026/index.md) | yes |
| https://logarithmmedia.com/digital-marketing-predictions-for-businesses-in-2026-what-to-prepare-for/ | 200 | Digital Marketing Predictions for Businesses in 2026: What to Prepare For - Logarithm Media | [pages/digital-marketing-predictions-for-businesses-in-2026-what-to-prepare-for/index.md](pages/digital-marketing-predictions-for-businesses-in-2026-what-to-prepare-for/index.md) | yes |
| https://logarithmmedia.com/how-an-seo-agency-unlocks-business-growth-in-2026/ | 200 | How an SEO Agency Unlocks Business Growth in 2026 - Logarithm Media | [pages/how-an-seo-agency-unlocks-business-growth-in-2026/index.md](pages/how-an-seo-agency-unlocks-business-growth-in-2026/index.md) | yes |
| https://logarithmmedia.com/privacy-cookie-policy/ | 200 | Privacy & Cookie Policy - Logarithm Media | [pages/privacy-cookie-policy/index.md](pages/privacy-cookie-policy/index.md) | yes |
| https://logarithmmedia.com/terms-of-service/ | 200 | Terms of Service - Logarithm Media | [pages/terms-of-service/index.md](pages/terms-of-service/index.md) | yes |
| https://logarithmmedia.com/refund-cancellation-policy/ | 200 | Refund & Cancellation Policy - Logarithm Media | [pages/refund-cancellation-policy/index.md](pages/refund-cancellation-policy/index.md) | yes |
| https://logarithmmedia.com/google-form-contact/ | 200 | Google form Contact - Logarithm Media | [pages/google-form-contact/index.md](pages/google-form-contact/index.md) | yes |
| https://logarithmmedia.com/contact-us/ | 200 | Contact Us - Logarithm Media | [pages/contact-us/index.md](pages/contact-us/index.md) | yes |
| https://logarithmmedia.com/services-2/ | 200 | Our Services - Logarithm Media | [pages/services-2/index.md](pages/services-2/index.md) | yes |
| https://logarithmmedia.com/web-development-landing-uae/ | 200 | Website Development - Logarithm Media | [pages/web-development-landing-uae/index.md](pages/web-development-landing-uae/index.md) | yes |
| https://logarithmmedia.com/digital-marketing/ | 200 | Digital Marketing Services for Guaranteed Growth - Logarithm Media | [pages/digital-marketing/index.md](pages/digital-marketing/index.md) | yes |
| https://logarithmmedia.com/case-studies/ | 200 | Case Studies - Logarithm Media Digital Marketing Agency in Delhi | [pages/case-studies/index.md](pages/case-studies/index.md) | yes |
| https://logarithmmedia.com/web-development/ | 200 | Web Design & Development Services to Boost Online Presence - Logarithm Media | [pages/web-development/index.md](pages/web-development/index.md) | yes |
| https://logarithmmedia.com/about-us/ | 200 | Top Digital Marketing Agency in Delhi NCR - Logarithm Media | [pages/about-us/index.md](pages/about-us/index.md) | yes |
| https://logarithmmedia.com/ecommerce-webdesign/ | 200 | Ecommerce Webdesign - Logarithm Media | [pages/ecommerce-webdesign/index.md](pages/ecommerce-webdesign/index.md) | yes |
| https://logarithmmedia.com/pxl-template/sidebar-service/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/sidebar-service/index.md](pages/pxl-template/sidebar-service/index.md) | yes |
| https://logarithmmedia.com/pxl-template/sidebar-case/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/sidebar-case/index.md](pages/pxl-template/sidebar-case/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-3/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-3/index.md](pages/pxl-template/header-3/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-digital-marketing-agency-sticky/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-digital-marketing-agency-sticky/index.md](pages/pxl-template/header-digital-marketing-agency-sticky/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-digital-marketing-agency/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-digital-marketing-agency/index.md](pages/pxl-template/header-digital-marketing-agency/index.md) | yes |
| https://logarithmmedia.com/pxl-template/hidden-sidebar/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/hidden-sidebar/index.md](pages/pxl-template/hidden-sidebar/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-transparent/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-transparent/index.md](pages/pxl-template/header-transparent/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-lead-capture-sticky/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-lead-capture-sticky/index.md](pages/pxl-template/header-lead-capture-sticky/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-lead-capture-sticky-2/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-lead-capture-sticky-2/index.md](pages/pxl-template/header-lead-capture-sticky-2/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header/index.md](pages/pxl-template/header/index.md) | yes |
| https://logarithmmedia.com/pxl-template/footer-lead-capture/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/footer-lead-capture/index.md](pages/pxl-template/footer-lead-capture/index.md) | yes |
| https://logarithmmedia.com/pxl-template/footer-digital-marketing-agency/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/footer-digital-marketing-agency/index.md](pages/pxl-template/footer-digital-marketing-agency/index.md) | yes |
| https://logarithmmedia.com/pxl-template/header-lead-capture/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/header-lead-capture/index.md](pages/pxl-template/header-lead-capture/index.md) | yes |
| https://logarithmmedia.com/pxl-template/footer/ | 301 | Digital Marketing Strategies for Business Growth - Logarithm Media | [pages/pxl-template/footer/index.md](pages/pxl-template/footer/index.md) | yes |
| https://logarithmmedia.com/portfolio/ | 301 | Case Studies - Logarithm Media Digital Marketing Agency in Delhi | [pages/portfolio/index.md](pages/portfolio/index.md) | yes |
| https://logarithmmedia.com/portfolio/ppc-advertising/ | 200 | PPC Advertising - Logarithm Media | [pages/portfolio/ppc-advertising/index.md](pages/portfolio/ppc-advertising/index.md) | yes |
| https://logarithmmedia.com/portfolio/social-media-marketing/ | 200 | Social Media Marketing - Logarithm Media | [pages/portfolio/social-media-marketing/index.md](pages/portfolio/social-media-marketing/index.md) | yes |
| https://logarithmmedia.com/service/ | 301 | Top SEO Services \| Improve Rankings with Logarithm Media | [pages/service/index.md](pages/service/index.md) | yes |
| https://logarithmmedia.com/service/market-research/ | 200 | Business Market Research Agency - Logarithm Media | [pages/service/market-research/index.md](pages/service/market-research/index.md) | yes |
| https://logarithmmedia.com/service/e-commerce/ | 200 | E-Commerce Website Development Company \| Custom Online Store Solutions – Logarithm Media Solutions - Logarithm Media | [pages/service/e-commerce/index.md](pages/service/e-commerce/index.md) | yes |
| https://logarithmmedia.com/service/social-media-marketing/ | 200 | Social Media Marketing Agency \| SMM & Brand Growth Services – Logarithm Media Solutions - Logarithm Media | [pages/service/social-media-marketing/index.md](pages/service/social-media-marketing/index.md) | yes |
| https://logarithmmedia.com/service/search-engine-marketing/ | 200 | Search Engine Marketing Agency \| PPC & Google Ads Experts – Logarithm Media Solutions - Logarithm Media | [pages/service/search-engine-marketing/index.md](pages/service/search-engine-marketing/index.md) | yes |
| https://logarithmmedia.com/service/search-engine-optimization-seo/ | 200 | Top SEO Services \| Improve Rankings with Logarithm Media | [pages/service/search-engine-optimization-seo/index.md](pages/service/search-engine-optimization-seo/index.md) | yes |
| https://logarithmmedia.com/service/pay-per-click-ppc-advertising/ | 200 | PPC Advertising Agency \| Pay Per Click & Google Ads Experts – Logarithm Media Solutions | [pages/service/pay-per-click-ppc-advertising/index.md](pages/service/pay-per-click-ppc-advertising/index.md) | yes |
| https://logarithmmedia.com/service/email-marketing/ | 200 | Email Marketing Solutions for Businesses - Logarithm Media | [pages/service/email-marketing/index.md](pages/service/email-marketing/index.md) | yes |
| https://logarithmmedia.com/service/content-marketing/ | 200 | Content Marketing Agency \| SEO Content Strategy & Writing Services – Logarithm Media Solutions - Logarithm Media | [pages/service/content-marketing/index.md](pages/service/content-marketing/index.md) | yes |
| https://logarithmmedia.com/service/web-design-development/ | 200 | Web Design & Development - Logarithm Media | [pages/service/web-design-development/index.md](pages/service/web-design-development/index.md) | yes |
| https://logarithmmedia.com/category/digital-marketing/ | 200 | Digital Marketing Archives - Logarithm Media | [pages/category/digital-marketing/index.md](pages/category/digital-marketing/index.md) | yes |
| https://logarithmmedia.com/category/seo/ | 200 | SEO Archives - Logarithm Media | [pages/category/seo/index.md](pages/category/seo/index.md) | yes |
| https://logarithmmedia.com/category/uncategorized/ | 200 | Uncategorized Archives - Logarithm Media | [pages/category/uncategorized/index.md](pages/category/uncategorized/index.md) | yes |
| https://logarithmmedia.com/category/website-design/ | 200 | Website Design Archives - Logarithm Media | [pages/category/website-design/index.md](pages/category/website-design/index.md) | yes |
| https://logarithmmedia.com/case-category/advertisement/ | 200 | Advertisement Archives - Logarithm Media | [pages/case-category/advertisement/index.md](pages/case-category/advertisement/index.md) | yes |
| https://logarithmmedia.com/case-category/smm/ | 200 | SMM Archives - Logarithm Media | [pages/case-category/smm/index.md](pages/case-category/smm/index.md) | yes |
| https://logarithmmedia.com/author/admin/ | 200 | admin, Author at Logarithm Media | [pages/author/admin/index.md](pages/author/admin/index.md) | yes |
| https://logarithmmedia.com/page-sitemap.html | 200 |  | [pages/page-sitemap.html.md](pages/page-sitemap.html.md) | **no** |
| https://logarithmmedia.com/post-sitemap.html | 200 |  | [pages/post-sitemap.html.md](pages/post-sitemap.html.md) | **no** |
| https://logarithmmedia.com/sitemap-misc.html | 200 |  | [pages/sitemap-misc.html.md](pages/sitemap-misc.html.md) | **no** |
| https://logarithmmedia.com/category/uncategorized/page/2/ | 200 | Uncategorized Archives - Page 2 of 3 - Logarithm Media | [pages/category/uncategorized/page/2/index.md](pages/category/uncategorized/page/2/index.md) | **no** |
| https://logarithmmedia.com/category/uncategorized/page/3/ | 200 | Uncategorized Archives - Page 3 of 3 - Logarithm Media | [pages/category/uncategorized/page/3/index.md](pages/category/uncategorized/page/3/index.md) | **no** |
| https://logarithmmedia.com/author/admin/page/2/ | 200 | admin, Author at Logarithm Media - Page 2 of 4 | [pages/author/admin/page/2/index.md](pages/author/admin/page/2/index.md) | **no** |
| https://logarithmmedia.com/author/admin/page/4/ | 200 | admin, Author at Logarithm Media - Page 4 of 4 | [pages/author/admin/page/4/index.md](pages/author/admin/page/4/index.md) | **no** |
| https://logarithmmedia.com/author/admin/page/3/ | 200 | admin, Author at Logarithm Media - Page 3 of 4 | [pages/author/admin/page/3/index.md](pages/author/admin/page/3/index.md) | **no** |
