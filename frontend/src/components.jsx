import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "./auth";
import { fetchImageBlobUrl } from "./api";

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

export function Notice({ kind = "", children, ...rest }) {
  if (!children) return null;
  return <div className={`notice ${kind}`} role={kind === "error" ? "alert" : "status"} {...rest}>{children}</div>;
}

// Gambar yang mungkin memerlukan Authorization (draf). Publik tetap lewat blob agar satu jalur kode.
export function AuthedImage({ src, alt, className }) {
  const [url, setUrl] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let alive = true, obj;
    if (!src) return;
    fetchImageBlobUrl(src).then((u) => { obj = u; if (alive) setUrl(u); else URL.revokeObjectURL(u); }).catch(() => alive && setFailed(true));
    return () => { alive = false; if (obj) URL.revokeObjectURL(obj); };
  }, [src]);
  if (failed || !src) return <div className={className} role="img" aria-label={alt || "Gambar tidak tersedia"} style={{ background: "var(--line)", aspectRatio: "4/3" }} />;
  return url ? <img className={className} src={url} alt={alt || ""} /> : <div className={className} style={{ background: "var(--line)", aspectRatio: "4/3" }} aria-hidden="true" />;
}

export function DishCard({ d }) {
  return (
    <Link to={`/karya/${d.work_id}`} className="dish-card" data-testid="dish-card">
      <div className="ph">{d.image_url ? <img loading="lazy" src={d.image_url} alt={`Foto ${d.name}`} /> : null}</div>
      <div className="body">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <span className="catalog-no">{d.work_id}</span>
          <span className="row" style={{ gap: ".35rem" }}>
            {d.is_demo && <span className="badge demo">DEMO</span>}
            <StatusBadge status={d.status} label={d.status === "published" ? "Diterbitkan" : d.status === "approved" ? "Terkurasi" : d.status_label} />
          </span>
        </div>
        <h3 style={{ margin: ".5rem 0 .15rem" }}>{d.name}</h3>
        <div className="cat">{d.category ? d.category.name : "Tanpa kategori"}</div>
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
