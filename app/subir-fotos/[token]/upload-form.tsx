"use client";

import { useRef, useState } from "react";

type Row = { name: string; state: "wait" | "up" | "ok" | "error"; pct: number; msg?: string };

function send(token: string, file: File, onProgress: (pct: number) => void) {
  return new Promise<{ ok: boolean; error?: string }>((resolve) => {
    const form = new FormData();
    form.append("file", file);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `/api/subir-fotos/${token}`);
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100));
    xhr.onload = () => {
      let body: { ok?: boolean; error?: string } = {};
      try {
        body = JSON.parse(xhr.responseText);
      } catch {}
      resolve(xhr.status >= 200 && xhr.status < 300 ? { ok: true } : { ok: false, error: body.error ?? "No se pudo subir." });
    };
    xhr.onerror = () => resolve({ ok: false, error: "Sin conexión. Intenta de nuevo." });
    xhr.send(form);
  });
}

export function UploadForm({ token }: { token: string }) {
  const input = useRef<HTMLInputElement>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [rows, setRows] = useState<Row[]>([]);
  const [busy, setBusy] = useState(false);

  const patch = (i: number, change: Partial<Row>) => setRows((r) => r.map((row, j) => (j === i ? { ...row, ...change } : row)));

  async function upload() {
    setBusy(true);
    const list = files;
    setRows(list.map((f) => ({ name: f.name, state: "wait", pct: 0 })));
    for (let i = 0; i < list.length; i++) {
      patch(i, { state: "up" });
      const res = await send(token, list[i], (pct) => patch(i, { pct }));
      patch(i, res.ok ? { state: "ok", pct: 100 } : { state: "error", msg: res.error });
    }
    setFiles([]);
    if (input.current) input.current.value = "";
    setBusy(false);
  }

  const done = rows.filter((r) => r.state === "ok").length;

  return (
    <div>
      <input
        ref={input}
        type="file"
        accept="image/*"
        multiple
        hidden
        onChange={(e) => {
          setFiles(Array.from(e.target.files ?? []));
          setRows([]);
        }}
      />
      <button className="btn btn--line" style={{ width: "100%" }} disabled={busy} onClick={() => input.current?.click()}>
        {files.length ? `${files.length} ${files.length === 1 ? "foto elegida" : "fotos elegidas"} · cambiar` : "Elegir fotos"}
      </button>
      <button className="btn btn--solid" style={{ width: "100%", marginTop: 12 }} disabled={busy || !files.length} onClick={upload}>
        {busy ? "Subiendo…" : "Subir fotos"}
      </button>

      {rows.length > 0 && (
        <ul style={{ listStyle: "none", padding: 0, margin: "24px 0 0", display: "grid", gap: 10 }}>
          {rows.map((row, i) => (
            <li key={i} style={{ border: "1px solid var(--line)", borderRadius: 10, padding: "10px 12px", fontSize: 14 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{row.name}</span>
                <span style={{ color: row.state === "error" ? "var(--red-soft)" : "var(--muted)" }}>
                  {row.state === "ok" ? "Listo" : row.state === "error" ? "Error" : row.state === "up" ? `${row.pct}%` : "En espera"}
                </span>
              </div>
              {row.state === "up" && (
                <div style={{ height: 3, background: "var(--steel)", borderRadius: 2, marginTop: 8 }}>
                  <div style={{ height: 3, width: `${row.pct}%`, background: "var(--red-soft)", borderRadius: 2 }} />
                </div>
              )}
              {row.msg && <p style={{ color: "var(--red-soft)", margin: "6px 0 0", fontSize: 13 }}>{row.msg}</p>}
            </li>
          ))}
        </ul>
      )}
      {!busy && done > 0 && (
        <p style={{ marginTop: 20, color: "var(--paper)" }}>
          {done} {done === 1 ? "foto subida" : "fotos subidas"}. Ya están en la tienda; puedes cerrar esta página o subir más.
        </p>
      )}
    </div>
  );
}
