import assert from "node:assert/strict";
import { access, readFile } from "node:fs/promises";
import test from "node:test";

async function render(path = "/") {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `${process.pid}-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);

  return worker.fetch(
    new Request(`http://localhost${path}`, {
      headers: { accept: "text/html" },
    }),
    {
      ASSETS: {
        fetch: async () => new Response("Not found", { status: 404 }),
      },
    },
    {
      waitUntil() {},
      passThroughOnException() {},
    },
  );
}

test("renders the Decants Leo storefront and production metadata", async () => {
  const response = await render();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /^text\/html\b/i);

  const html = await response.text();
  assert.match(html, /<html lang="es">/i);
  assert.match(html, /<title>Decants Leo · Seiko Mods en Tijuana \| Arma tu reloj<\/title>/i);
  assert.match(html, /El tiempo,/);
  assert.match(html, /Stock seleccionado/);
  assert.match(html, /Seiko Mods/);
  assert.match(html, /Santos/);
  assert.match(html, /<link rel="canonical" href="https:\/\/decantsleo\.online\/?"/i);
  assert.match(html, /property="og:image" content="https:\/\/decantsleo\.online\/og\.jpg"/i);
  assert.match(html, /<script type="application\/ld\+json">/i);
  assert.match(html, /"@type":\["Organization","Store"\]/);
  assert.match(html, /"telephone":"\+52 665 142 6008"/);
  assert.doesNotMatch(html, /name="keywords"/i);
  const waLinks = [...html.matchAll(/https:\/\/wa\.me\/[^"?]*/g)].map((m) => m[0]);
  assert.ok(waLinks.length > 0);
  for (const link of waLinks) assert.equal(link, "https://wa.me/526651426008");
  assert.doesNotMatch(html, /codex-preview|Your site is taking shape/i);
});

test("keeps licensed audio, catalog assets, and disclosure copy in source", async () => {
  const sources = [
    "../app/page.tsx",
    "../app/components/header.tsx",
    "../app/components/store.tsx",
    "../app/lib/site.ts",
  ];
  const [layout, license, ...files] = await Promise.all([
    readFile(new URL("../app/layout.tsx", import.meta.url), "utf8"),
    readFile(new URL("../public/audio/LICENSE.txt", import.meta.url), "utf8"),
    ...sources.map((path) => readFile(new URL(path, import.meta.url), "utf8")),
  ]);
  const [page, header] = files;
  const source = files.join("\n");

  assert.match(header, /deep-techno-ambience\.mp3/);
  // Music never autoplays: it only starts from the header toggle.
  assert.match(header, /preload="none"/);
  assert.doesNotMatch(header, /autoPlay/);
  assert.match(page, /piezas personalizadas independientes/i);
  assert.match(source, /disponibilidad, especificaciones y precio/i);
  assert.match(source, /wa\.me/);
  assert.match(layout, /locale:\s*"es_MX"/);
  assert.match(license, /Mixkit Stock Music Free License/);

  await Promise.all([
    access(new URL("../public/og.jpg", import.meta.url)),
    access(new URL("../public/products/santos-dumont-seiko-mod.jpg", import.meta.url)),
    access(new URL("../public/brand/instagram-profile.jpg", import.meta.url)),
  ]);
});

const STYLE_PAGES = [
  ["gmt", "Seiko Mod GMT en Tijuana"],
  ["nautilus", "Seiko Mod estilo Nautilus en Tijuana"],
  ["santos", "Seiko Mod estilo Santos en Tijuana"],
  ["daytona", "Seiko Mod estilo Daytona en Tijuana"],
  ["day-date", "Seiko Mod estilo Day-Date en Tijuana"],
];

test("renders the indexable style landing pages", async () => {
  for (const [slug, h1] of STYLE_PAGES) {
    const response = await render(`/${slug}`);
    assert.equal(response.status, 200, slug);
    const html = await response.text();
    assert.match(html, new RegExp(`<h1[^>]*>${h1}</h1>`), slug);
    assert.match(html, new RegExp(`<link rel="canonical" href="https://decantsleo\\.online/${slug}"`), slug);
    assert.match(html, /"@type":"FAQPage"/, slug);
    assert.match(html, /"@type":"BreadcrumbList"/, slug);
    assert.match(html, /id="arma"/, slug);
  }
});

test("lists the style pages in the sitemap", async () => {
  const response = await render("/sitemap.xml");
  assert.equal(response.status, 200);
  const xml = await response.text();
  for (const [slug] of STYLE_PAGES) assert.match(xml, new RegExp(`<loc>https://decantsleo\\.online/${slug}</loc>`));
});

test("shared builder links expose the build image for link previews", async () => {
  const build = "daytona.dt-11.dt-12.dt-08";
  const shared = await (await render(`/daytona?arma=${build}`)).text();
  assert.match(shared, new RegExp(`property="og:image" content="https://decantsleo\\.online/api/og\\?arma=${build}"`));
  assert.match(shared, new RegExp(`name="twitter:image" content="https://decantsleo\\.online/api/og\\?arma=${build}"`));
  assert.match(shared, /<link rel="canonical" href="https:\/\/decantsleo\.online\/daytona"/);

  const plain = await (await render("/daytona")).text();
  assert.match(plain, /property="og:image" content="https:\/\/decantsleo\.online\/og\.jpg"/);

  const home = await (await render(`/?arma=gmt.gmt-02.gmt-02.gmt-02.gmt-02`)).text();
  assert.match(home, /property="og:image" content="https:\/\/decantsleo\.online\/api\/og\?arma=gmt\.gmt-02/);

  const invalid = await (await render("/daytona?arma=daytona.nope")).text();
  assert.match(invalid, /property="og:image" content="https:\/\/decantsleo\.online\/og\.jpg"/);
});

test("the Day-Date class (class id daydate, page /day-date) is wired through links and share metadata", async () => {
  const build = "daydate.dd-07.dd-06.dd-03";
  const shared = await (await render(`/day-date?arma=${build}`)).text();
  assert.match(shared, new RegExp(`property="og:image" content="https://decantsleo\\.online/api/og\\?arma=${build}"`));
  assert.match(shared, /<link rel="canonical" href="https:\/\/decantsleo\.online\/day-date"/);
  assert.match(shared, /Seiko Mod Day-Date armado: oro amarillo, chocolate arábiga, president oro rosa/);

  const invalid = await (await render("/day-date?arma=daydate.dd-99.dd-01.dd-01")).text();
  assert.match(invalid, /property="og:image" content="https:\/\/decantsleo\.online\/og\.jpg"/);

  const home = await (await render("/")).text();
  assert.match(home, /<a href="\/day-date">Estilo Day-Date<\/a>/);
  const daytona = await (await render("/daytona")).text();
  assert.match(daytona, /<a href="\/day-date">Estilo Day-Date/);
  const own = await (await render("/day-date")).text();
  assert.doesNotMatch(own, /href="\/daydate"/);
  assert.match(own, /href="\/daytona"/);
  assert.match(own, /Day-Date/);

  // every layer of every option exists in the builder asset folder
  const dir = "../public/builder/leo/daydate/";
  const files = ["shadowdial", ...["dd-05", "dd-07", "dd-08"].map((id) => `case-${id}`),
    ...["01", "02", "03", "04", "05", "06", "07", "08"].map((n) => `dial-dd-${n}`),
    ...["01", "02", "03", "07", "08"].map((n) => `strap-dd-${n}`)];
  await Promise.all(files.map((name) => access(new URL(`${dir}${name}.webp`, import.meta.url))));
});

test("robots allows the share-image endpoint on the production host", async () => {
  const { default: worker } = await import(new URL("../dist/server/index.js", import.meta.url).href);
  const response = await worker.fetch(
    new Request("https://decantsleo.online/robots.txt", { headers: { host: "decantsleo.online" } }),
    { ASSETS: { fetch: async () => new Response("Not found", { status: 404 }) } },
    { waitUntil() {}, passThroughOnException() {} },
  );
  const body = await response.text();
  assert.ok(body.indexOf("Allow: /api/og") !== -1);
  assert.ok(body.indexOf("Allow: /api/og") < body.indexOf("Disallow: /api/"));
});
