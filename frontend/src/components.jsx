import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "./auth";
import { fetchImageBlobUrl } from "./api";
import WalletButton from "./WalletButton";

export function Header() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  return (
    <header className="site-header">
      <div className="wrap">
        <Link to="/" className="brand"><span className="brand-mark" aria-hidden="true" />Katalog Kuliner Lokal</Link>
        <nav className="nav" aria-label="Navigasi utama">
          <NavLink to="/galeri">Galeri</NavLink>
          {user?.role === "creator" && <NavLink to="/kreator">Dashboard kreator</NavLink>}
          {user?.role === "curator" && <NavLink to="/kurator">Dashboard kurator</NavLink>}
          {user ? (
            <>
              <span className="muted small" data-testid="whoami">{user.display_name} ({{ creator: "kreator", curator: "kurator", visitor: "pengunjung" }[user.role]})</span>
              <button className="btn ghost sm" onClick={async () => { await logout(); nav("/"); }}>Keluar</button>
            </>
          ) : (
            <>
              <NavLink to="/masuk">Masuk</NavLink>
              <Link to="/daftar" className="btn sm">Daftar</Link>
            </>
          )}
          {user && ["creator", "curator"].includes(user.role) && <WalletButton />}
        </nav>
      </div>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="wrap cols">
        <div>
          <strong>Katalog Pengetahuan Kuliner Lokal Terpadu</strong>
          <p className="small">Galeri multimedia dan katalog pengetahuan. Bukan marketplace, bukan aplikasi resep, bukan sistem pembayaran.</p>
        </div>
        <div className="small">
          <p>Kelompok 7, Tema P7. Program Studi D4 Teknik Informatika Multimedia, Politeknik Negeri Samarinda.</p>
          <p>Token ERC-721 mencatat kepemilikan edisi digital dan rujukan metadata. Token tidak otomatis membuktikan hak cipta atau keaslian seluruh isi.</p>
        </div>
      </div>
    </footer>
  );
}

export function StatusBadge({ status, label }) {
  return <span className={`badge ${status}`} data-testid="status-badge">{label || status}</span>;
}

export function PredictionResult({ prediction, categories = {} }) {
  const probabilities = prediction.probabilities || {};
  const scores = Object.entries(probabilities).sort((a, b) => b[1] - a[1]);
  const candidate = prediction.candidate_slug || scores[0]?.[0] || prediction.predicted_slug;
  const analysis = prediction.analysis || {};
  const syntheticTest = prediction.service_mode === "synthetic_test" || prediction.status === "unverified";
  const notFood = analysis.is_food === false || prediction.status === "not_food";
  const otherFood = analysis.status === "other_food" || prediction.status === "other_food";
  const uncertain = prediction.status === "uncertain" || (!prediction.predicted_slug && !notFood && !otherFood);
  return (
    <div className="small">
      <div>
        {syntheticTest
          ? <strong>Hasil model sintetis — tidak berlaku untuk foto nyata</strong>
          : notFood
            ? <strong>Bukan makanan atau minuman</strong>
            : otherFood
              ? <strong>{analysis.food_name || "Makanan Nusantara lain"}</strong>
              : uncertain
                ? <strong>{analysis.food_name === "Tidak Dikenali" ? "Makanan tidak dikenali / foto kurang jelas" : "Kandidat belum meyakinkan"}</strong>
                : analysis.food_name || categories[prediction.predicted_slug] || prediction.predicted_slug}
      </div>
      {analysis.description && <div>{analysis.description}</div>}
      {analysis.estimated_calories && <div>Perkiraan kalori per porsi: {analysis.estimated_calories}</div>}
      {(uncertain || syntheticTest) && candidate && (
        <div>{syntheticTest ? "Label model lama (tidak tervalidasi):" : "Kandidat:"} {categories[candidate] || candidate}</div>
      )}
      {scores.length > 0 && (
        <ul className="plain" aria-label="Skor probabilitas semua kelas">
          {scores.map(([slug, score]) => <li key={slug}>{categories[slug] || slug}: {Math.round(score * 100)}%</li>)}
        </ul>
      )}
    </div>
  );
}

export function Notice({ kind = "", children, ...rest }) {
  if (!children) return null;
  return <div className={`notice ${kind}`} role={kind === "error" ? "alert" : "status"} {...rest}>{children}</div>;
}

function normalizeImageUrl(src) {
  if (!src) return "";
  if (src.startsWith("blob:") || src.startsWith("data:") || src.startsWith("/")) return src;
  try {
    const u = new URL(src);
    if (u.pathname.startsWith("/api/")) return `${u.pathname}${u.search}`;
  } catch {
    // biarkan apa adanya jika bukan URL penuh
  }
  return src;
}

// Gambar yang mungkin memerlukan Authorization (draf). Publik tetap lewat blob agar satu jalur kode,
// dengan fallback langsung ke path relatif /api/images/... serta auto-retry jika terjadi gagal muat sementara.
export function AuthedImage({ src, alt, className }) {
  const normalized = normalizeImageUrl(src);
  const [url, setUrl] = useState(null);
  const [failed, setFailed] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const isDirectUrl = Boolean(normalized && (normalized.startsWith("blob:") || normalized.startsWith("data:")));

  useEffect(() => {
    let alive = true, obj;
    setFailed(false);
    setRetryCount(0);
    setUrl(null);
    if (!normalized || isDirectUrl) return;
    fetchImageBlobUrl(normalized)
      .then((u) => {
        obj = u;
        if (alive) setUrl(u);
        else URL.revokeObjectURL(u);
      })
      .catch(() => {
        if (alive) setUrl(normalized);
      });
    return () => {
      alive = false;
      if (obj) URL.revokeObjectURL(obj);
    };
  }, [normalized, isDirectUrl]);

  const handleImageError = () => {
    if (isDirectUrl) {
      setFailed(true);
      return;
    }
    if (retryCount < 2) {
      const nextRetry = retryCount + 1;
      setRetryCount(nextRetry);
      const sep = normalized.includes("?") ? "&" : "?";
      setUrl(`${normalized}${sep}t=${Date.now()}_${nextRetry}`);
    } else {
      setFailed(true);
    }
  };

  if (isDirectUrl) {
    return failed ? (
      <div className={className} role="img" aria-label={alt || "Gambar tidak tersedia"} style={{ background: "var(--line)", aspectRatio: "4/3", display: "grid", placeItems: "center", color: "var(--ink-soft)", fontSize: ".8rem" }}>
        Gambar tidak tersedia
      </div>
    ) : (
      <img className={className} src={normalized} alt={alt || ""} style={{ opacity: 1 }} onError={handleImageError} />
    );
  }
  if (failed || !normalized) {
    return (
      <div className={className} role="img" aria-label={alt || "Gambar tidak tersedia"} style={{ background: "var(--line)", aspectRatio: "4/3", display: "grid", placeItems: "center", color: "var(--ink-soft)", fontSize: ".8rem" }}>
        Gambar tidak tersedia
      </div>
    );
  }
  return url ? (
    <img
      className={className}
      src={url}
      alt={alt || ""}
      style={{ opacity: 1 }}
      onError={handleImageError}
    />
  ) : (
    <div className={className} style={{ background: "var(--line)", aspectRatio: "4/3" }} aria-hidden="true" />
  );
}

export function DishCard({ d }) {
  return (
    <Link to={`/karya/${d.work_id}`} className="dish-card" data-testid="dish-card">
      <div className="ph">{d.image_url ? <AuthedImage className="card-img" src={d.image_url} alt={`Foto ${d.name}`} /> : null}</div>
      <div className="body">
        <div className="row" style={{ justifyContent: "space-between", alignItems: "center", flexWrap: "nowrap", gap: ".5rem" }}>
          <span className="cat" style={{ fontWeight: 600, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{d.category ? d.category.name : "Tanpa kategori"}</span>
          <span className="row" style={{ gap: ".35rem", flexShrink: 0, flexWrap: "nowrap" }}>
            {d.is_demo && <span className="badge demo">DEMO</span>}
            <StatusBadge
              status={d.status}
              label={
                d.status === "published" && d.token_id != null
                  ? "Diterbitkan"
                  : d.status === "approved"
                    ? "Disetujui (belum terbit)"
                    : d.status === "publishing"
                      ? "Proses minting (belum terbit)"
                      : d.status_label
              }
            />
          </span>
        </div>
        <h3 style={{ margin: ".35rem 0 .1rem", lineHeight: 1.25 }}>{d.name}</h3>
        {d.origin_region && <div className="cat">{d.origin_region}</div>}
      </div>
    </Link>
  );
}

// Rantai bukti: setiap mata rantai hanya terisi bila buktinya benar-benar ada.
export function ProvenanceChain({ dish }) {
  const a = dish.asset;
  const st = dish.status;
  const curated = ["approved", "publishing", "published"].includes(st);
  const links = [
    { t: "Foto dan sumber", s: "done", d: dish.sources?.length ? `${dish.sources.length} sumber tercatat` : "Sumber belum ada" },
    { t: "Kurasi manusia", s: curated ? "done" : "wait", d: curated ? "Disetujui kurator" : "Belum disetujui" },
    { t: "Penyimpanan IPFS", s: dish.metadata_cid ? (st === "failed" ? "bad" : "done") : "wait", d: dish.metadata_cid ? "Metadata disiapkan" : "Belum disimpan" },
    { t: "Token ERC-721", s: a ? "done" : st === "failed" ? "bad" : st === "publishing" ? "wait" : "wait", d: a ? `Token #${a.token_id} terkonfirmasi` : st === "publishing" ? "Menunggu konfirmasi jaringan" : st === "failed" ? "Penerbitan gagal" : "Belum diterbitkan" },
  ];
  return (
    <div className="chain" data-testid="chain" aria-label="Rantai bukti karya">
      {links.map((l) => (
        <div key={l.t} className={`link ${l.s}`}><strong>{l.t}</strong><span className="muted">{l.d}</span></div>
      ))}
    </div>
  );
}

export function Loading({ what = "data" }) { return <p className="muted" role="status">Memuat {what}…</p>; }
