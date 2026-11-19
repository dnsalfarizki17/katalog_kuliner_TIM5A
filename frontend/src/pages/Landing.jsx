import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { DishCard, Loading, Notice } from "../components";

export default function Landing() {
  const [items, setItems] = useState(null);
  const [cats, setCats] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    api("/api/gallery?page_size=6", { auth: false }).then((r) => setItems(r.items)).catch((e) => setErr(e.message));
    api("/api/categories", { auth: false }).then(setCats).catch(() => {});
  }, []);
  const strips = (items || []).filter((d) => d.image_url).slice(0, 5);
  return (
    <>
      <section className="hero">
        <div className="wrap hero-grid">
          <div>
            <h1>Setiap hidangan punya asal-usulnya.</h1>
            <p className="lead">Galeri kuliner lokal yang dikurasi manusia. Foto, cerita, sumber, dan lisensi tercatat bersama, lalu edisi digitalnya diterbitkan sebagai token yang bisa diperiksa siapa saja.</p>
            <div className="row">
              <Link className="btn kunyit" to="/galeri">Jelajahi galeri</Link>
              <Link className="btn ghost" to="/daftar">Ajukan hidangan</Link>
            </div>
          </div>
          {strips.length ? (
            <div className="strips" aria-label="Karya terbaru">
              {strips.map((d) => (
                <Link key={d.work_id} to={`/karya/${d.work_id}`} className="strip" title={d.name}>
                  <img src={d.image_url} alt={`Foto ${d.name}`} /><span className="tag">{d.work_id}</span>
                </Link>
              ))}
            </div>
          ) : (
            <div className="strips-empty"><p>{items ? "Belum ada karya yang disetujui kurator. Kreator dapat mengajukan hidangan pertama." : "Memuat karya…"}</p></div>
          )}
        </div>
      </section>

      <section className="section wrap" aria-labelledby="h-kategori">
        <h2 id="h-kategori">Pilih kategori</h2>
        {cats?.provisional && <Notice kind="warn">Nama kategori masih sementara sampai ditetapkan kelompok pengembang.</Notice>}
        <div className="filters">
          {(cats?.categories || []).map((c) => <Link key={c.slug} className="chip" to={`/galeri?kategori=${c.slug}`} style={{ textDecoration: "none" }}>{c.name}</Link>)}
        </div>
      </section>

      <section className="section wrap" aria-labelledby="h-koleksi">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h2 id="h-koleksi">Koleksi terbaru</h2>
          <Link to="/galeri">Lihat semua</Link>
        </div>
        <Notice kind="error">{err}</Notice>
        {!items && !err && <Loading what="koleksi" />}
        {items && items.length === 0 && <p className="muted">Koleksi masih kosong.</p>}
        <div className="grid">{(items || []).map((d) => <DishCard key={d.work_id} d={d} />)}</div>
      </section>

      <section className="section wrap" aria-labelledby="h-cara">
        <h2 id="h-cara">Bagaimana AI dan blockchain dipakai</h2>
        <div className="two">
          <div className="panel"><h3>AI membantu, manusia memutuskan</h3><p>Model gambar menyarankan kategori dari foto, dan model bahasa menyusun draf cerita hanya dari fakta yang sudah tercatat beserta sumbernya. Kreator dan kurator memeriksa keduanya. AI tidak menilai gizi, alergi, atau keamanan makanan.</p></div>
          <div className="panel"><h3>Blockchain mencatat penerbitan</h3><p>Setelah kurator menyetujui, berkas disimpan di IPFS dan token ERC-721 diterbitkan ke alamat kreator. Siapa pun dapat memeriksa token, pemilik, dan rujukan metadata di halaman verifikasi. Token tidak membuktikan hak cipta.</p></div>
        </div>
      </section>
    </>
  );
}
