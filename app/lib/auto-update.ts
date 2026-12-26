/**
 * Auto-publicación (solo servidor).
 *
 * En producción el contenedor clona la rama, compila y arranca. Este vigilante revisa
 * cada 3 minutos si hay un commit nuevo en GitHub; si lo hay, lo compila en una carpeta
 * temporal y, solo si compila bien, termina el proceso para que Docker reinicie el
 * contenedor con el código nuevo. Si la compilación falla, se queda la versión actual.
 *
 * Solo corre con .git en el cwd, RENDERS_DIR definido y fuera de las pruebas.
 * Estado en `${RENDERS_DIR}/auto-update/status.json`.
 */

const REPO_URL = "https://github.com/Ramonrojo10/decants-leo.git";
const BRANCH = "rediseno-armador";
const CHECK_EVERY_MS = 3 * 60 * 1000;
const FIRST_CHECK_MS = 30 * 1000;
const BUILD_TIMEOUT_MS = 15 * 60 * 1000;
const GIT_TIMEOUT_MS = 30 * 1000;
const TAIL_LINES = 40;
const TAIL_BYTES = 4096;

export type UpdateState = "idle" | "building" | "failed" | "restarting";

export type UpdateStatus = {
  running: string | null;
  remote: string | null;
  lastCheck: string | null;
  state: UpdateState;
  lastFailed: string | null;
  errorTail: string;
  startedAt: string;
  updatedAt: string;
};

function env(name: string) {
  const value = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env?.[name];
  return value && value.trim() ? value.trim() : undefined;
}

const sh = () => import("node:child_process");
const fsp = () => import("node:fs/promises");
const pathMod = () => import("node:path");
const osMod = () => import("node:os");

/** Decisión pura: ¿hay que probar un build del commit remoto? */
export function shouldTrial(running: string | null, remote: string | null, lastFailed: string | null, busy: boolean) {
  if (busy || !running || !remote) return false;
  if (remote === running) return false;
  if (remote === lastFailed) return false;
  return true;
}

export function tail(text: string, lines = TAIL_LINES, bytes = TAIL_BYTES) {
  const out = text.split("\n").slice(-lines).join("\n");
  return out.length > bytes ? out.slice(out.length - bytes) : out;
}

export function statusPath() {
  const dir = env("RENDERS_DIR")!.replace(/\/+$/, "");
  return `${dir}/auto-update/status.json`;
}

export async function readStatus(): Promise<UpdateStatus | null> {
  const renders = env("RENDERS_DIR");
  if (!renders) return null;
  try {
    return JSON.parse(await (await fsp()).readFile(statusPath(), "utf8")) as UpdateStatus;
  } catch {
    return null;
  }
}

type Holder = { started?: boolean; sha?: string | null; startedAt?: string };
const holder = (): Holder => {
  const g = globalThis as { __decantsAutoUpdate?: Holder };
  return (g.__decantsAutoUpdate ??= { startedAt: new Date().toISOString() });
};

export function startedAt() {
  return holder().startedAt ?? new Date().toISOString();
}

async function run(cmd: string, args: string[], opts: { cwd?: string; timeout: number }) {
  const { execFile } = await sh();
  return new Promise<{ code: number; out: string }>((resolve) => {
    try {
      execFile(
        cmd,
        args,
        { cwd: opts.cwd, timeout: opts.timeout, maxBuffer: 32 * 1024 * 1024, env: { ...process.env, CI: "1" } },
        (err, stdout, stderr) => {
          const out = `${stdout ?? ""}${stderr ?? ""}`;
          const code = err ? (typeof (err as { code?: unknown }).code === "number" ? ((err as { code: number }).code) : 1) : 0;
          resolve({ code, out: err && !out ? String(err.message) : out });
        },
      );
    } catch (e) {
      resolve({ code: 1, out: String(e) });
    }
  });
}

/** SHA del commit que está corriendo (cacheado). null si no se puede saber. */
export async function runningSha(): Promise<string | null> {
  const h = holder();
  if (h.sha) return h.sha;
  try {
    const r = await run("git", ["rev-parse", "HEAD"], { timeout: GIT_TIMEOUT_MS });
    const sha = r.out.trim();
    if (r.code === 0 && /^[0-9a-f]{40}$/.test(sha)) {
      h.sha = sha;
      return sha;
    }
  } catch {}
  return null;
}

async function remoteSha(): Promise<string | null> {
  const r = await run("git", ["ls-remote", REPO_URL, `refs/heads/${BRANCH}`], { timeout: GIT_TIMEOUT_MS });
  const sha = r.out.trim().split(/\s+/)[0];
  return r.code === 0 && /^[0-9a-f]{40}$/.test(sha) ? sha : null;
}

async function enabled() {
  if (!env("RENDERS_DIR")) return false;
  if (env("NODE_ENV") === "test" || env("NODE_TEST_CONTEXT") || env("VITEST")) return false;
  try {
    await (await fsp()).access(`${process.cwd()}/.git`);
    return true;
  } catch {
    return false;
  }
}

async function writeStatus(patch: Partial<UpdateStatus>) {
  try {
    const f = await fsp();
    const file = statusPath();
    await f.mkdir(file.replace(/\/[^/]+$/, ""), { recursive: true });
    const prev = (await readStatus()) ?? {
      running: null,
      remote: null,
      lastCheck: null,
      state: "idle" as UpdateState,
      lastFailed: null,
      errorTail: "",
      startedAt: startedAt(),
      updatedAt: "",
    };
    const next: UpdateStatus = { ...prev, ...patch, updatedAt: new Date().toISOString() };
    const tmp = `${file}.${Date.now()}.tmp`;
    await f.writeFile(tmp, JSON.stringify(next, null, 2));
    await f.rename(tmp, file);
  } catch (e) {
    console.error("[auto-update] no se pudo escribir el estado:", e);
  }
}

async function trialBuild(): Promise<{ ok: boolean; out: string }> {
  const [f, path, os] = await Promise.all([fsp(), pathMod(), osMod()]);
  const dir = await f.mkdtemp(path.join(os.tmpdir(), "decants-trial-"));
  const target = path.join(dir, "app");
  let out = "";
  try {
    const steps: [string, string[], string | undefined][] = [
      ["git", ["clone", "--depth", "1", "--branch", BRANCH, REPO_URL, target], undefined],
      ["nice", ["-n", "10", "npm", "ci", "--no-audit", "--no-fund"], target],
      ["nice", ["-n", "10", "npm", "run", "build"], target],
    ];
    for (const [cmd, args, cwd] of steps) {
      let r = await run(cmd, args, { cwd, timeout: BUILD_TIMEOUT_MS });
      if (r.code !== 0 && cmd === "nice" && /nice/i.test(r.out) && /not found|No such file/i.test(r.out)) {
        r = await run(args[2], args.slice(3), { cwd, timeout: BUILD_TIMEOUT_MS });
      }
      out = tail(`${out}\n$ ${args.join(" ")}\n${r.out}`, 200, 64 * 1024);
      if (r.code !== 0) return { ok: false, out };
    }
    return { ok: true, out };
  } finally {
    await f.rm(dir, { recursive: true, force: true }).catch(() => {});
  }
}

let busy = false;

async function check() {
  if (busy) return;
  busy = true;
  try {
    const running = await runningSha();
    const remote = await remoteSha();
    const prev = await readStatus();
    const lastFailed = prev?.lastFailed ?? null;
    await writeStatus({ running, remote, lastCheck: new Date().toISOString(), state: prev?.state === "failed" ? "failed" : "idle" });
    if (!shouldTrial(running, remote, lastFailed, false)) return;

    console.log(`[auto-update] commit nuevo ${remote}; probando build…`);
    await writeStatus({ state: "building", remote });
    const result = await trialBuild();
    if (!result.ok) {
      console.error(`[auto-update] el build de ${remote} falló; se conserva ${running}`);
      await writeStatus({ state: "failed", lastFailed: remote, errorTail: tail(result.out) });
      return;
    }
    const still = await remoteSha();
    if (still !== remote) {
      console.log("[auto-update] la rama cambió durante el build; se revisa de nuevo después");
      await writeStatus({ state: "idle" });
      return;
    }
    console.log(`[auto-update] build OK de ${remote}; reiniciando para publicar`);
    await writeStatus({ state: "restarting", errorTail: "" });
    setTimeout(() => process.exit(0), 2000);
  } catch (e) {
    console.error("[auto-update] error:", e);
  } finally {
    busy = false;
  }
}

export function startAutoUpdate() {
  try {
    const h = holder();
    if (h.started) return;
    h.started = true;
    void (async () => {
      try {
        if (!(await enabled())) return;
        await runningSha();
        console.log("[auto-update] vigilando la rama", BRANCH);
        const first = setTimeout(() => void check(), FIRST_CHECK_MS);
        const timer = setInterval(() => void check(), CHECK_EVERY_MS);
        (first as { unref?: () => void }).unref?.();
        (timer as { unref?: () => void }).unref?.();
      } catch (e) {
        console.error("[auto-update] no pudo iniciar:", e);
      }
    })();
  } catch (e) {
    console.error("[auto-update] no pudo iniciar:", e);
  }
}
