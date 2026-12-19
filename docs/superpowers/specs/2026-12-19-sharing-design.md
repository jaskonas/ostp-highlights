# Sharing highlights: design

Date: 2026-12-19 · Status: approved in conversation ("Yes, do both together")

## Intent

Jon wants individual highlights shared, mostly on social media. A share button only opens a draft
post; what people see in a feed is the link preview that X, LinkedIn or Facebook builds from tags in
the page. Today every highlight page has the same generic description, no image and no preview tags,
so a shared highlight shows on X as a bare link and elsewhere as a title over boilerplate. This round
adds both: share buttons, and a link preview of its own for every highlight, with a generated image.

## Goals

- Every highlight page has its own preview: its title, its first sentence, its own image and its address.
- Every highlight page has a share row: Share… (only where the device supports it), X, LinkedIn,
  Facebook, Copy link.
- The build draws all 168 preview images, in the brand, with nothing to maintain by hand.

## Non-goals

- Previews for the main, Top Ten and About pages (a later round).
- Email and "Copy text" buttons. Dropped for the social focus; Jon can ask for them.
- Analytics, share counts, third-party share widgets or any third-party script.
- Any change to the highlight JSON fields.

## Constraints

- No third-party scripts or tracking. One first-party script, for Copy link and Share… only; the X,
  LinkedIn and Facebook links work with scripts blocked.
- Previews need full addresses. A new `edition.json` field, `url`, holds the edition's address
  (`https://www.jaskonas.com/ostp-highlights/` for 2025); it must start with `https://` and end with `/`.
- Brand as on the site: vellum and ink, primaries at 0.8 in the chapter's pattern, Source Serif 4,
  Public Sans and Cinzel. Site copy rules hold: no "!", no hype, no emoji.
- Nothing is published until Jon has seen sample images.

## Approaches

- **Plain share links, one small first-party script, preview tags written by the build (chosen).**
  Works without scripts except the two buttons that need one; previews come from the build, which
  already knows every title and sentence.
- Ready-made share widget: rejected. It loads third-party code that tracks readers.
- Everything in script, addresses from the browser: rejected. Nothing works with scripts blocked, and
  preview tags need full addresses at build time anyway.

## Decisions

**Share row.** Under the highlight's text, above Previous/Next: a "Share" label, then Share…, X,
LinkedIn, Facebook, Copy link, in the site's small sans capitals with ink rules; no logos or emoji.
Network links open in a new tab (`rel="noopener noreferrer"`). Share… and Copy link are `<button>`s
rendered `hidden` and shown by the script; Share… only where `navigator.share` exists. Copying shows
"Link copied." in a `role="status"` line; if copying fails it says "Copy failed. The link is …".

| Button | Address |
|---|---|
| X | `https://x.com/intent/tweet?text=<title>&url=<page>` |
| LinkedIn | `https://www.linkedin.com/sharing/share-offsite/?url=<page>` |
| Facebook | `https://www.facebook.com/sharer/sharer.php?u=<page>` |
| Share… | `navigator.share({title, text: first sentence, url: page})` |
| Copy link | the page's address |

**Preview tags (highlight pages).** `meta description` and `og:description` = the first sentence;
`link rel=canonical` and `og:url` = the page's address; `og:type` article; `og:site_name` = the
edition title; `og:title` = the title; `og:image` = `img/share/<slug>.jpg` as a full address, with
width 1200, height 630 and alt = the title; `twitter:card` = `summary_large_image`. Other pages keep
today's tags.

**Preview image.** 1200×630 JPEG at `img/share/<slug>.jpg`. Vellum background. Left: a large square in
the chapter's color and pattern at 0.8 with an ink outline, over the photo where there is one (as the
site's squares do), with the Top Ten number in its corner for ranked highlights. Right: the chapter
in bronze sans capitals, the title in Source Serif 4 semibold sized to fit, and a footer with
"Science & Technology Highlights · 2025" and the wordmark "Office of Science and Technology Policy"
in Cinzel.

## Left to the builder

Exact sizes and spacing in the image, the script's structure, and CSS details. Before publishing,
Jon sees samples: a solid, a hatch, a dot, a photo, a Top Ten entry and the longest title.
