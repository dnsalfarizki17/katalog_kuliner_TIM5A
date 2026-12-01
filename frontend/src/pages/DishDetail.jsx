import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { AuthedImage, Loading, Notice, ProvenanceChain, StatusBadge } from "../components";

export default function DishDetail() {
  const { workId } = useParams();
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { setD(null); setErr(""); api(`/api/gallery/${workId}`).then(setD).catch((e) => setErr(e.status === 404 ? "Karya tidak ditemukan atau belum dipublikasikan." : e.message)); }, [workId]);
  if (err) return <div className="wrap section"><Notice kind="error">{err}</Notice><Link to="/galeri">Kembali ke galeri</Link></div>;
  if (!d) return <div className="wrap section"><Loading what="karya" /></div>;
  const primary = d.images.find((i) => i.is_primary) || d.images[0];
  return (
    <article className="wrap section">
      <div className="row" style={{ marginBottom: ".5rem" }}>
        <span className="catalog-no">{d.work_id}</span>
        {d.is_demo && <span className="badge demo">DEMO</span>}
        <StatusBadge status={d.status} label={d.status_label} />
      </div>
      <h1 style={{ fontSize: "clamp(2rem,5vw,3.4rem)" }} data-testid="dish-name">{d.name}</h1>
      {d.is_demo && <Notice kind="warn">Entri contoh untuk pengembangan. Gambar dan isinya bukan data kuliner nyata.</Notice>}
      <ProvenanceChain dish={d} />
      <div className="detail-grid">
        <div>
          <div className="detail-photo">{primary && <AuthedImage src={primary.url} alt={`Foto ${d.name}`} />}</div>
          {d.images.length > 1 && <p className="small muted" style={{ marginTop: ".5rem" }}>{d.images.length} foto tercatat.</p>}
        </div>
        <div className="stack">
          <dl className="facts">
            <dt>Kategori</dt><dd>{d.category ? <>{d.category.name}{d.category.is_provisional && <span className="badge prov" style={{ marginLeft: ".4rem" }}>sementara</span>}</> : "-"}</dd>
            <dt>Asal daerah</dt><dd>{d.origin_region || "-"}</dd>
            <dt>Kontributor</dt><dd>{d.contributor?.name || "Nama tidak ditampilkan"}</dd>
            <dt>Lisensi</dt><dd>{d.license ? (d.license.url ? <a href={d.license.url} target="_blank" rel="noreferrer">{d.license.name}</a> : d.license.name) : "-"}</dd>
            {d.license?.permission_note && (<><dt>Catatan izin</dt><dd>{d.license.permission_note}</dd></>)}
          </dl>
          <h2 style={{ marginTop: "1.5rem" }}>Cerita kuliner</h2>
          <div className="story">{d.story ? d.story.split(/\n{2,}/).map((p, i) => <p key={i}>{p}</p>) : <p className="muted">Belum ada cerita.</p>}</div>
          <Notice>{d.ai?.disclosure}{d.story_ai_assisted && " Cerita ini disusun dengan bantuan AI dan sudah ditinjau manusia."}</Notice>
        </div>
      </div>

      <section className="section" aria-labelledby="h-fakta">
        <div className="two">
          <div>
            <h2 id="h-fakta">Bahan dan ciri khas</h2>
            {d.facts.length === 0 ? <p className="muted">Belum ada fakta tercatat.</p> : (
              <ul className="plain">{d.facts.map((f) => <li key={f.id}><strong>{f.kind}</strong>: {f.text}<div className="small muted">Sumber: {f.source || "belum dicantumkan"}</div></li>)}</ul>
            )}
          </div>
          <div>
            <h2>Sumber informasi</h2>
            {d.sources.length === 0 ? <p className="muted">Belum ada sumber.</p> : (
              <ul className="plain">{d.sources.map((s) => <li key={s.id}>{s.url ? <a href={s.url} target="_blank" rel="noreferrer">{s.citation}</a> : s.citation}{s.source_type && <span className="small muted"> ({s.source_type})</span>}</li>)}</ul>
            )}
          </div>
        </div>
      </section>

      <section className="panel" aria-labelledby="h-bukti">
        <h2 id="h-bukti">Bukti penerbitan</h2>
        {d.asset ? (
          <>
            <p>Token ERC-721 #{d.asset.token_id} diterbitkan dan terkonfirmasi pada jaringan chainId {d.asset.chain_id}.</p>
            <div className="row" style={{ flexWrap: "wrap", gap: "0.5rem" }}>
              <Link className="btn" to={`/verifikasi/${d.work_id}`}>Periksa di halaman verifikasi</Link>
              {d.asset.mint_tx_hash && d.asset.chain_id === 11155111 && (
                <a className="btn ghost" href={`https://sepolia.etherscan.io/tx/${d.asset.mint_tx_hash}`} target="_blank" rel="noreferrer">
                  Lihat di Etherscan ↗
                </a>
              )}
            </div>
          </>
        ) : (
          <p className="muted">{d.status === "publishing" ? "Penerbitan sedang berlangsung dan belum terkonfirmasi jaringan." : "Karya ini sudah terkurasi tetapi belum diterbitkan sebagai token. Belum ada bukti blockchain."}</p>
        )}
      </section>
    </article>
  );
}
