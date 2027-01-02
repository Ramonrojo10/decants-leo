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
  assert.match(html, /Rondan los \$4,000 pesos/);
  assert.match(html, /50% de anticipo/);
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
    "../app/components/home-page.tsx",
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
    access(new URL("../public/brand/leon-decants-leo.jpg", import.meta.url)),
  ]);
});

const STYLE_PAGES = [
  ["gmt", "Mod GMT y Submariner en Tijuana"],
  ["datejust", "Mod estilo Datejust y Oyster en Tijuana"],
  ["nautilus", "Mod estilo Nautilus en Tijuana"],
  ["santos", "Mod estilo Santos en Tijuana"],
  ["daytona", "Mod estilo Daytona en Tijuana"],
  ["day-date", "Mod estilo Day-Date en Tijuana"],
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

async function post(path, body, headers = {}) {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  const { default: worker } = await import(workerUrl.href);
  return worker.fetch(
    new Request(`http://localhost${path}`, {
      method: "POST",
      headers: { "content-type": "application/json", ...headers },
      body: JSON.stringify(body),
    }),
    { ASSETS: { fetch: async () => new Response("Not found", { status: 404 }) } },
    { waitUntil() {}, passThroughOnException() {} },
  );
}

test("the Claude connector rejects wrong keys with 404 and serves the catalog tools to the right key", async () => {
  const { createHash } = await import("node:crypto");
  process.env.LEO_KEY_SHA256 = createHash("sha256").update("clave-de-prueba").digest("hex");
  try {
    const wrong = await post("/api/mcp/otra-clave", { jsonrpc: "2.0", id: 1, method: "tools/list" });
    assert.equal(wrong.status, 404);

    const init = await post("/api/mcp/clave-de-prueba", {
      jsonrpc: "2.0", id: 1, method: "initialize",
      params: { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "test", version: "1" } },
    });
    assert.equal(init.status, 200);
    const initBody = await init.json();
    assert.equal(initBody.result.serverInfo.name, "Decants Leo · Catálogo");
    assert.equal(initBody.result.protocolVersion, "2025-06-18");

    const list = await (await post("/api/mcp/clave-de-prueba", { jsonrpc: "2.0", id: 2, method: "tools/list" })).json();
    const names = list.result.tools.map((t) => t.name);
    for (const name of ["ver_catalogo", "ver_producto", "agregar_producto", "editar_producto", "quitar_producto", "restaurar_producto",
      "agregar_foto_por_url", "crear_link_de_fotos", "quitar_foto", "ordenar_catalogo", "ver_historial", "deshacer"])
      assert.ok(names.includes(name), name);

    const notify = await post("/api/mcp/clave-de-prueba", { jsonrpc: "2.0", method: "notifications/initialized" });
    assert.equal(notify.status, 202);
  } finally {
    delete process.env.LEO_KEY_SHA256;
  }
});

test("catalog images only serve strictly validated names and the upload page is noindex", async () => {
  const bad = await render("/catalogo-img/..%2Fcatalog.json");
  assert.equal(bad.status, 404);
  const missing = await render("/catalogo-img/no-existe.jpg");
  assert.equal(missing.status, 404);
  const page = await (await render(`/subir-fotos/${"0".repeat(40)}`)).text();
  assert.match(page, /noindex/);
  assert.match(page, /venció/);
  const robots = await (await render("/robots.txt")).text();
  assert.match(robots, /Disallow: \/api\/mcp/);
  assert.match(robots, /Disallow: \/subir-fotos/);
});

test("/api/version returns JSON without caching and the watcher stays inert locally", async () => {
  const response = await render("/api/version");
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /application\/json/i);
  assert.equal(response.headers.get("cache-control"), "no-store");
  const body = await response.json();
  assert.ok("running" in body && "builtAt" in body && "status" in body);
  assert.equal(body.status, null);
});

test("the word Seiko never shows in page content, only in head metadata", async () => {
  for (const path of ["/", "/gmt", "/datejust", "/nautilus", "/santos", "/daytona", "/day-date"]) {
    const html = await (await render(path)).text();
    assert.match(html, /<title>[^<]*Seiko Mod/i, path);
    const body = html
      .slice(html.search(/<body/i))
      .replace(/<script[\s\S]*?<\/script>/gi, "")
      .replace(/(src|srcset|href)="[^"]*"/gi, "");
    assert.doesNotMatch(body, /seiko/i, path);
    assert.match(body, /no son originales de las marcas/i, path);
  }
});

test("accessories stay hidden on the storefront", async () => {
  const html = await (await render("/")).text();
  assert.doesNotMatch(html, /id="accesorios"|href="#accesorios"|Tarjeteros/);
});

test("the visit counter stores only totals and is readable just through the connector", async () => {
  const { mkdtemp, readFile: read, readdir, rm } = await import("node:fs/promises");
  const { tmpdir } = await import("node:os");
  const { createHash } = await import("node:crypto");
  const dir = await mkdtemp(`${tmpdir()}/visitas-`);
  process.env.CATALOG_DIR = dir;
  process.env.LEO_KEY_SHA256 = createHash("sha256").update("clave-de-prueba").digest("hex");
  const phone = { "user-agent": "Mozilla/5.0 (iPhone) Mobile Safari", "x-forwarded-for": "203.0.113.9" };
  try {
    const hit = (body, headers = phone) => post("/api/visita", body, headers);
    assert.equal((await hit({ event: "pagina", page: "/", source: "instagram" })).status, 204);
    assert.equal((await hit({ event: "pagina", page: "/gmt", source: "directo" })).status, 204);
    assert.equal((await hit({ event: "producto", page: "/", product: "santos-dumont" })).status, 204);
    assert.equal((await hit({ event: "whatsapp", page: "/" })).status, 204);
    assert.equal((await hit({ event: "producto", page: "/", product: "no-existe" })).status, 400);
    assert.equal((await hit({ event: "otra", page: "/" })).status, 400);
    assert.equal((await hit({ event: "pagina", page: "/" }, { ...phone, "sec-fetch-site": "cross-site" })).status, 403);
    await hit({ event: "pagina", page: "/" }, { ...phone, "user-agent": "Googlebot/2.1" });

    const [file] = await readdir(`${dir}/visits`);
    const raw = await read(`${dir}/visits/${file}`, "utf8");
    assert.doesNotMatch(raw, /203\.0\.113\.9|iPhone/);

    const call = await post("/api/mcp/clave-de-prueba", { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "ver_visitas", arguments: { dias: 7 } } });
    const { result } = (await call.json()).result.structuredContent;
    assert.equal(result.visitors, 1);
    assert.equal(result.events.pagina, 2);
    assert.equal(result.events.whatsapp, 1);
    assert.deepEqual(result.sources, { instagram: 1 });
    assert.deepEqual(result.products, { "santos-dumont": 1 });
    assert.doesNotMatch(JSON.stringify(result), /salt|seen/);
  } finally {
    delete process.env.CATALOG_DIR;
    delete process.env.LEO_KEY_SHA256;
    await rm(dir, { recursive: true, force: true });
  }
});

test("the storefront splits ready stock from watches already made, and shows hero buttons at once", async () => {
  const html = await (await render("/")).text();
  const stock = html.slice(html.indexOf('id="stock"'), html.indexOf('id="hechos"'));
  const made = html.slice(html.indexOf('id="hechos"'), html.indexOf('id="arma"'));
  assert.match(stock, /Santos Dumont/);
  assert.doesNotMatch(stock, /Consultar disponibilidad/);
  assert.match(made, /Consultar disponibilidad/);
  assert.match(made, /Quiero uno así/);
  const intro = html.slice(html.indexOf("hero-copy--intro"), html.indexOf("hero-copy--done"));
  assert.match(intro, /href="#stock"/);
  await Promise.all(["pc/0001", "pc/0193", "cel/0001", "cel/0097"].map((n) => access(new URL(`../public/hero/${n}.webp`, import.meta.url))));
});

test("Santos: cronógrafos VK en la misma clase y enlaces anteriores intactos", async () => {
  const og = async (path) => /api\/og\?arma=/.test(await (await render(path)).text());
  assert.equal(await og("/santos?arma=santos.santos-08.santos-08.santos-08"), true, "enlace anterior");
  assert.equal(await og("/santos?arma=santos.santos-21.santos-23.santos-20"), true, "cronógrafo completo");
  assert.equal(await og("/santos?arma=santos.santos-21.santos-08.santos-20"), false, "caja crono con esfera automática");
  assert.equal(await og("/santos?arma=santos.santos-08.santos-22.santos-08"), false, "caja automática con esfera crono");
  const html = (await (await render("/santos")).text()).replace(/<!-- -->/g, "");
  assert.match(html, /1,670 combinaciones/);
  assert.match(html, /VK63 mecacuarzo/);
});

test("Day-Date: piezas nuevas combinables", async () => {
  const html = (await (await render("/day-date?arma=daydate.dd-07.dd-13.dd-09")).text()).replace(/<!-- -->/g, "");
  assert.match(html, /api\/og\?arma=daydate\.dd-07\.dd-13\.dd-09/);
  assert.match(html, /252 combinaciones/);
  assert.match(html, /Miyota 8285 automático \(día y fecha\)|automático Miyota 8285/);
  assert.doesNotMatch(html.slice(html.indexOf("<main")), /NH35/);
});

test("Daytona: piezas nuevas combinables y con todas sus capas", async () => {
  const og = async (q) => /api\/og\?arma=/.test(await (await render(`/daytona?arma=${q}`)).text());
  assert.equal(await og("daytona.dt-02.dt-02.dt-02"), true, "enlace anterior");
  assert.equal(await og("daytona.dt-31.dt-56.dt-26"), true);
  assert.equal(await og("daytona.dt-32.dt-56.dt-26"), false, "caja inexistente");
  const html = (await (await render("/daytona")).text()).replace(/<!-- -->/g, "");
  assert.match(html, /25,200 combinaciones/);
  const names = [["case", 16, 31], ["dial", 1, 56], ["strap", 12, 26]].flatMap(([type, from, to]) =>
    Array.from({ length: to - from + 1 }, (_, i) => `${type}-dt-${String(from + i).padStart(2, "0")}`));
  await Promise.all(names.map((n) => access(new URL(`../public/builder/leo/daytona/${n}.webp`, import.meta.url))));
});

test("Daytona: cronógrafo VK63, sin menciones a NH35", async () => {
  const html = await (await render("/daytona")).text();
  assert.match(html, /VK63 mecacuarzo/);
  assert.doesNotMatch(html.slice(html.indexOf("<main")), /NH35/);
});

test("GMT / Submariner: versiones, biseles combinables y enlaces anteriores", async () => {
  const og = async (q) => /api\/og\?arma=/.test(await (await render(`/gmt?arma=${q}`)).text());
  assert.equal(await og("gmt.gmt-02.gmt-02.gmt-02.gmt-02"), true, "enlace anterior");
  assert.equal(await og("gmt.gmt-12.sub-10.sub-05.gmt-12"), true, "Submariner");
  assert.equal(await og("gmt.gmt-02.sub-01.gmt-03.gmt-02"), true, "Submariner con bisel de 24 h");
  assert.equal(await og("gmt.gmt-15.gmt-15.gmt-11.gmt-02"), true, "zurdo GMT");
  assert.equal(await og("gmt.gmt-15.sub-01.sub-01.gmt-02"), false, "caja zurda con esfera normal");
  assert.equal(await og("gmt.gmt-02.sub-12.sub-01.gmt-02"), false, "caja normal con esfera zurda");
  const html = (await (await render("/gmt")).text()).replace(/<!-- -->/g, "");
  assert.match(html, /35,136 combinaciones/);
  assert.match(html, /NH34/);
});

test("Datejust / Oyster: todo combinable y con todas sus capas", async () => {
  const og = async (q) => /api\/og\?arma=/.test(await (await render(`/datejust?arma=${q}`)).text());
  assert.equal(await og("datejust.dj-15.dj-52.dj-17"), true);
  assert.equal(await og("datejust.dj-02.dj-36.dj-09"), true);
  assert.equal(await og("datejust.dj-16.dj-36.dj-09"), false, "caja inexistente");
  const html = (await (await render("/datejust")).text()).replace(/<!-- -->/g, "");
  assert.match(html, /13,260 combinaciones/);
  assert.match(html, />Datejust \/ Oyster<\/button>/);
  const names = Object.entries({ case: 15, dial: 52, strap: 17 }).flatMap(([type, count]) =>
    Array.from({ length: count }, (_, i) => `${type}-dj-${String(i + 1).padStart(2, "0")}`));
  await Promise.all(["shadowdial", ...names].map((n) => access(new URL(`../public/builder/leo/datejust/${n}.webp`, import.meta.url))));
});

test("Nautilus: cajas con piedras de cuatro colores en acero y oro rosa", async () => {
  const html = (await (await render("/nautilus?arma=nautilus.naut-22.naut-07.naut-08")).text()).replace(/<!-- -->/g, "");
  assert.match(html, /api\/og\?arma=nautilus\.naut-22/);
  assert.match(html, /1,980 combinaciones/);
  assert.match(html, /NH38/);
  const mov = async (dial) => (await (await render(`/nautilus?arma=nautilus.naut-25.${dial}.naut-16`)).text()).includes(`api/og?arma=nautilus.naut-25.${dial}`);
  for (const dial of ["naut-12", "naut-20", "naut-28", "naut-30"]) assert.equal(await mov(dial), true, dial);
  await Promise.all(Array.from({ length: 30 }, (_, i) => access(new URL(`../public/builder/leo/nautilus/dial-naut-${String(i + 1).padStart(2, "0")}.webp`, import.meta.url))));
  await Promise.all([20, 21, 22, 23, 24, 25, 26, 27].map((n) => access(new URL(`../public/builder/leo/nautilus/case-naut-${n}.webp`, import.meta.url))));
});

test("Relojes guardados: el respaldo valida, no repite y se lee de la cookie", async () => {
  const workerUrl = new URL("../dist/server/index.js", import.meta.url);
  workerUrl.searchParams.set("test", `guardados-${Date.now()}`);
  const { default: worker } = await import(workerUrl.href);
  const call = (init) =>
    worker.fetch(new Request("http://localhost/api/guardados", init), {}, { waitUntil() {}, passThroughOnException() {} });
  const post = (body) => call({ method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });

  const a = "santos.santos-08.santos-08.santos-08";
  const b = "gmt.gmt-15.gmt-15.gmt-11.gmt-02";
  const saved = await post({ armados: [a, b, a, "santos.santos-21.santos-08.santos-20", "x; Path=/evil", 7] });
  assert.deepEqual((await saved.json()).armados, [a, b]);
  const cookie = saved.headers.get("set-cookie");
  assert.match(cookie, /HttpOnly; Secure; SameSite=Lax/);

  const back = await call({ headers: { cookie: `otra=1; ${cookie.split(";")[0]}` } });
  assert.deepEqual((await back.json()).armados, [a, b]);
  assert.match((await post({ armados: [] })).headers.get("set-cookie"), /Max-Age=0/);
  assert.equal((await post({ armados: "no" })).status, 400);
});

test("Inglés: portada y estilos en /en, sin textos en español y con enlaces entre idiomas", async () => {
  const source = await readFile(new URL("../app/data/builder.ts", import.meta.url), "utf8");
  const i18n = await readFile(new URL("../app/lib/i18n.ts", import.meta.url), "utf8");
  const names = [...source.matchAll(/\["[a-z]+-[0-9a-z]+", ("[^"]+")\]/g)].map((m) => m[1]);
  assert.ok(names.length > 300);
  const missing = [...new Set(names)].filter((name) => !i18n.includes(`  ${name}: `));
  assert.deepEqual(missing, [], "piezas sin traducir en app/lib/i18n.ts");

  for (const path of ["", "/gmt", "/datejust", "/nautilus", "/santos", "/daytona", "/day-date"]) {
    const response = await render(`/en${path}`);
    assert.equal(response.status, 200, path);
    const html = (await response.text()).replace(/<!-- -->/g, "");
    assert.match(html, /<div lang="en"/);
    assert.ok(html.includes(`href="https://decantsleo.online/en${path}"`), `canonical ${path}`);
    assert.match(html, /hrefLang="es-MX"/i);
    const body = html.slice(html.indexOf('<div lang="en"')).replace(/<script[\s\S]*?<\/script>/g, "");
    const words = body.match(/[^<>"]*\b(?:Acero|Esfera|Correa|Caja|Extensible|Bisel|combinaciones|Enviar|Siguiente|entrega|Hola|quiero|reloj|relojes|pesos mexicanos|Movimiento|Precio|Resumen)\b[^<>"]*/g) ?? [];
    assert.deepEqual(words, [], `español en /en${path}`);
    assert.match(html, /coming soon/);
    assert.doesNotMatch(body, /\$\s?\d|\d\s?(?:pesos|MXN|USD)|50% deposit|price-line|card-price/, `precio en /en${path}`);
  }
  const es = await (await render("/gmt")).text();
  assert.match(es, /hrefLang="en"/i);
  assert.match(es, /Mod GMT y Submariner en Tijuana/);
  const shared = await (await render("/en?arma=nautilus.naut-26.naut-29.naut-16")).text();
  assert.match(shared, /My custom Nautilus style build/);
});
