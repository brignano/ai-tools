// Fleet launch check: a public site must look finished when it is shared.
// Checks the "Public site launch checklist" in fleet/README.md against a
// served site and exits 1 with a plain list of what is missing.
//
//   node launch.mjs <base-url> [path]
// No dependencies (Node 20+ fetch). The production URLs in canonical, og:url
// and og:image may point at the live domain before launch; their paths are
// fetched from <base-url> instead, so the check works on a local build.

const [base, path = "/"] = process.argv.slice(2);
if (!base) {
  console.error("usage: node launch.mjs <base-url> [path]");
  process.exit(2);
}

const missing = [];
const need = (ok, what) => { if (!ok) missing.push(what); return ok; };
const local = (href) => new URL(new URL(href, new URL(path, base)).pathname, base).href;

async function get(href) {
  try {
    const res = await fetch(local(href), { redirect: "follow" });
    return res.ok ? res : null;
  } catch {
    return null;
  }
}

// PNG width/height from the IHDR chunk; null for other formats.
function pngSize(buf) {
  const b = new Uint8Array(buf);
  if (b.length < 24 || b[1] !== 0x50 || b[2] !== 0x4e || b[3] !== 0x47) return null;
  const v = new DataView(buf);
  return { width: v.getUint32(16), height: v.getUint32(20) };
}

const page = await get(path);
if (!page) {
  console.error(`Launch check: ${new URL(path, base)} did not load.`);
  process.exit(1);
}
const html = await page.text();

// Tiny attribute reader: good enough for <meta>/<link> in a head we control.
const tags = [...html.matchAll(/<(meta|link)\b([^>]*)>/gi)].map(([, tag, attrs]) => {
  const a = { tag: tag.toLowerCase() };
  for (const [, k, , v1, v2] of attrs.matchAll(/([a-z:-]+)\s*=\s*("([^"]*)"|'([^']*)')/gi)) a[k.toLowerCase()] = v1 ?? v2;
  return a;
});
const meta = (key) => tags.find((t) => t.tag === "meta" && (t.property === key || t.name === key))?.content?.trim() || "";
const link = (rel) => tags.filter((t) => t.tag === "link" && (t.rel || "").toLowerCase().split(/\s+/).includes(rel));
const absolute = (u) => /^https:\/\//.test(u);

const title = html.match(/<title[^>]*>([^<]*)<\/title>/i)?.[1]?.trim() || "";
need(title, "a <title>");
need(meta("description"), 'a <meta name="description">');

const canonical = link("canonical")[0]?.href || "";
need(absolute(canonical), 'a <link rel="canonical"> with an absolute https URL');

// Icons
const icons = link("icon");
need(icons.some((l) => /\.svg($|\?)/.test(l.href) || l.type === "image/svg+xml"), "an SVG favicon (<link rel=\"icon\" type=\"image/svg+xml\">)");
need(icons.some((l) => /\.png($|\?)/.test(l.href) || l.type === "image/png"), "a PNG favicon fallback");
for (const l of icons) need(await get(l.href), `the favicon ${l.href} to load`);

const touch = link("apple-touch-icon")[0];
if (need(touch, 'a <link rel="apple-touch-icon"> (180x180 PNG)')) {
  const res = await get(touch.href);
  if (need(res, `the iPhone icon ${touch.href} to load`)) {
    const size = pngSize(await res.arrayBuffer());
    need(size && size.width === 180 && size.height === 180, "the iPhone icon to be a 180x180 PNG");
  }
}

const manifest = link("manifest")[0];
if (need(manifest, 'a <link rel="manifest">')) {
  const res = await get(manifest.href);
  let m = null;
  try { m = res && (await res.json()); } catch { /* reported below */ }
  if (need(m, `the manifest ${manifest.href} to load as JSON`)) {
    need(m.name, "a name in the manifest");
    const sizes = (m.icons || []).flatMap((i) => (i.sizes || "").split(/\s+/));
    need(sizes.includes("192x192") && sizes.includes("512x512"), "192x192 and 512x512 icons in the manifest");
  }
}

// Share preview
need(meta("og:title"), "og:title");
need(meta("og:description"), "og:description");
need(absolute(meta("og:url")), "og:url as an absolute https URL");
need(meta("twitter:card") === "summary_large_image", 'twitter:card set to "summary_large_image"');
const image = meta("og:image");
if (need(absolute(image), "og:image as an absolute https URL (link previews ignore relative ones)")) {
  const res = await get(image);
  if (need(res, `the share image ${new URL(image).pathname} to load`)) {
    const size = pngSize(await res.arrayBuffer());
    if (size) need(size.width >= 1200 && Math.abs(size.width / size.height - 1.905) < 0.05, `the share image to be 1200x630 (it is ${size.width}x${size.height})`);
  }
}
need(meta("og:image:alt"), "og:image:alt");

// Crawling
need(await get("/robots.txt"), "/robots.txt");
need(await get("/sitemap.xml"), "/sitemap.xml");

if (missing.length) {
  console.error(`Launch check failed for ${path}. Missing:\n${missing.map((m) => `  - ${m}`).join("\n")}`);
  console.error('See "Public site launch checklist" in brignano/ai-tools fleet/README.md.');
  process.exit(1);
}
console.log(`Launch check passed for ${path}: icons, manifest, share preview, canonical, robots and sitemap.`);
