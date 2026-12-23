import type { Metadata } from "next";
import { findUploadToken, readCatalog } from "../../lib/catalog-store";
import { UploadForm } from "./upload-form";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Subir fotos",
  robots: { index: false, follow: false },
};

const shell = {
  minHeight: "100svh",
  display: "grid",
  placeItems: "center",
  padding: "32px 20px",
  background: "var(--ink)",
  color: "var(--paper)",
} as const;

export default async function UploadPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params;
  const entry = await findUploadToken(token);
  const product = entry ? (await readCatalog()).find((p) => p.id === entry.productId) : null;

  if (!entry || !product)
    return (
      <main style={shell}>
        <div style={{ maxWidth: 420, textAlign: "center" }}>
          <h1 style={{ fontFamily: "var(--font-editorial), serif", fontWeight: 400, fontSize: 30, margin: "0 0 12px" }}>Este enlace venció</h1>
          <p style={{ color: "var(--muted)" }}>Pídele a Claude que cree un enlace nuevo para subir las fotos.</p>
        </div>
      </main>
    );

  return (
    <main style={shell}>
      <div style={{ width: "100%", maxWidth: 460 }}>
        <p style={{ color: "var(--muted)", fontSize: 13, letterSpacing: "0.14em", textTransform: "uppercase", margin: "0 0 10px" }}>Decants Leo · Fotos</p>
        <h1 style={{ fontFamily: "var(--font-editorial), serif", fontWeight: 400, fontSize: 32, lineHeight: 1.15, margin: "0 0 8px" }}>{product.name}</h1>
        <p style={{ color: "var(--muted)", margin: "0 0 24px" }}>
          Elige las fotos de tu galería o toma nuevas. {entry.asMain ? "La primera será la foto principal." : "Se agregan a la pieza."}
        </p>
        <UploadForm token={token} />
      </div>
    </main>
  );
}
