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
  const sensoryTags = Array.isArray(analysis.sensory_tags) ? analysis.sensory_tags : [];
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
      {sensoryTags.length > 0 && (
        <div className="row" style={{ gap: ".35rem", marginTop: ".35rem" }} aria-label="Atribut sensorik">
          {sensoryTags.map((tag) => (
            <span key={tag} className="sensory-tag">#{tag}</span>
          ))}
        </div>
      )}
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

function shortAddr(addr) {
  if (!addr || addr.length < 12) return addr || "";
  return `${addr.slice(0, 6)}…${addr.slice(-4)}`;
}

function formatDateId(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleDateString("id-ID", { day: "numeric", month: "short", year: "numeric" });
  } catch {
    return "";
  }
}

export function DishCard({ d, onQuickView }) {
  const mintedDate = formatDateId(d.minted_at);
  const content = (
    <>
      <div className="ph">
        {d.image_url ? <AuthedImage className="card-img" src={d.image_url} alt={`Foto ${d.name}`} /> : null}
        {d.token_id != null && <span className="token-pill">#{d.token_id}</span>}
      </div>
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
        <div className="row small muted" style={{ justifyContent: "space-between", marginTop: ".35rem", fontSize: ".78rem" }}>
          <span className="mono">{d.work_id}</span>
          {mintedDate && <span>{mintedDate}</span>}
        </div>
        <h3 style={{ margin: ".25rem 0 .15rem", lineHeight: 1.25 }}>{d.name}</h3>
        {d.origin_region && <div className="cat">{d.origin_region}</div>}
        {d.story_excerpt && <p className="excerpt small muted">{d.story_excerpt}</p>}
        {d.source_summary && <div className="small muted" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", marginTop: ".25rem" }}>Sumber: {d.source_summary}</div>}
        {(d.owner_address || d.license) && (
          <div className="card-meta-foot">
            <span className="mono small muted">{d.owner_address ? shortAddr(d.owner_address) : "—"}</span>
            {d.license?.code && <span className="badge" style={{ fontSize: ".72rem", padding: ".08rem .45rem" }}>{d.license.code}</span>}
          </div>
        )}
      </div>
    </>
  );

  if (onQuickView) {
    return (
      <div
        className="dish-card"
        data-testid="dish-card"
        role="button"
        tabIndex={0}
        style={{ cursor: "pointer", textAlign: "left" }}
        onClick={() => onQuickView(d)}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            onQuickView(d);
          }
        }}
      >
        {content}
      </div>
    );
  }

  return (
    <Link to={`/karya/${d.work_id}`} className="dish-card" data-testid="dish-card">
      {content}
    </Link>
  );
}

export function NFTDetailModal({ dish, onClose }) {
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!dish) return null;
  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="nft-modal-title"
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(15, 26, 51, 0.62)",
        display: "grid",
        placeItems: "center",
        zIndex: 9999,
        padding: "1rem",
        overflowY: "auto",
      }}
    >
      <div
        className="panel"
        onClick={(e) => e.stopPropagation()}
        style={{
          maxWidth: 760,
          width: "100%",
          background: "#fff",
          borderRadius: "10px",
          padding: "1.5rem",
          boxShadow: "0 16px 40px rgba(0,0,0,0.22)",
          maxHeight: "90vh",
          overflowY: "auto",
        }}
      >
        <div className="row" style={{ justifyContent: "space-between", alignItems: "flex-start", marginBottom: "1rem" }}>
          <div className="row" style={{ gap: ".5rem" }}>
            {dish.category && <span className="badge">{dish.category.name}</span>}
            {dish.token_id != null && <span className="catalog-no">Token #{dish.token_id}</span>}
            <StatusBadge status={dish.status} label={dish.status === "published" ? "Diterbitkan" : dish.status_label} />
          </div>
          <button type="button" className="btn ghost sm" onClick={onClose} aria-label="Tutup modal">×</button>
        </div>

        <div className="two" style={{ alignItems: "start" }}>
          <div>
            <div className="detail-photo" style={{ aspectRatio: "4/3" }}>
              {dish.image_url ? <AuthedImage src={dish.image_url} alt={`Foto ${dish.name}`} /> : null}
            </div>
          </div>
          <div className="stack" style={{ gap: ".6rem" }}>
            <h2 id="nft-modal-title" style={{ margin: 0 }}>{dish.name}</h2>
            <div className="small muted">Work ID: <span className="mono">{dish.work_id}</span></div>
            <dl className="facts small">
              <dt>Pemilik Hak Cipta</dt>
              <dd className="mono">{dish.owner_address || "-"}</dd>
              <dt>Lisensi IP</dt>
              <dd>{dish.license ? `${dish.license.name} (${dish.license.code})` : "-"}</dd>
              <dt>Sumber Tradisi</dt>
              <dd>{dish.source_summary || "-"}</dd>
              <dt>Asal Daerah</dt>
              <dd>{dish.origin_region || "-"}</dd>
            </dl>
          </div>
        </div>

        <div style={{ marginTop: "1rem", padding: ".85rem 1rem", background: "var(--paper)", borderRadius: "6px" }}>
          <div className="small muted" style={{ fontWeight: 700, marginBottom: ".35rem" }}>NARASI BUDAYA & FILOSOFI HIDANGAN</div>
          <p className="small" style={{ margin: 0, lineHeight: 1.65 }}>{dish.story || dish.story_excerpt || "Belum ada narasi."}</p>
        </div>

        {(dish.token_uri || dish.mint_tx_hash) && (
          <div style={{ marginTop: ".85rem", padding: ".75rem 1rem", background: "var(--kunyit-soft)", borderRadius: "6px" }}>
            <dl className="facts small">
              {dish.token_uri && (
                <>
                  <dt>Token URI</dt>
                  <dd className="mono">{dish.token_uri}</dd>
                </>
              )}
              {dish.mint_tx_hash && (
                <>
                  <dt>Mint Tx Hash</dt>
                  <dd className="mono">{dish.mint_tx_hash}</dd>
                </>
              )}
            </dl>
          </div>
        )}

        <div className="row" style={{ justifyContent: "flex-end", marginTop: "1.1rem", gap: ".6rem" }}>
          <Link className="btn ghost sm" to={`/verifikasi/${dish.work_id}`}>Verifikasi On-Chain</Link>
          <Link className="btn sm" to={`/karya/${dish.work_id}`}>Buka Halaman Karya</Link>
          <button type="button" className="btn ghost sm" onClick={onClose}>Tutup</button>
        </div>
      </div>
    </div>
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
