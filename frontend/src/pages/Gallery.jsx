import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "../api";
import { DishCard, Loading, NFTDetailModal, Notice } from "../components";

export default function Gallery() {
  const [sp, setSp] = useSearchParams();
  const q = sp.get("q") || "", kategori = sp.get("kategori") || "", page = Number(sp.get("hal") || 1);
  const [text, setText] = useState(q);
  const [data, setData] = useState(null);
  const [cats, setCats] = useState(null);
  const [err, setErr] = useState("");
  const [selectedDish, setSelectedDish] = useState(null);
  const timer = useRef();

  useEffect(() => { api("/api/categories", { auth: false }).then(setCats).catch(() => { }); }, []);
  useEffect(() => {
    setData(null); setErr("");
    const p = new URLSearchParams({ page, page_size: 12 });
    if (q) p.set("q", q);
    if (kategori) p.set("category", kategori);
    api(`/api/gallery?${p}`, { auth: false }).then(setData).catch((e) => setErr(e.message));
  }, [q, kategori, page]);

  const update = (patch) => {
    const n = new URLSearchParams(sp);
    Object.entries(patch).forEach(([k, v]) => (v ? n.set(k, v) : n.delete(k)));
    setSp(n);
  };
  const onSearch = (v) => {
    setText(v);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => update({ q: v, hal: "" }), 350);
  };
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div className="wrap section">
      <h1 style={{ fontSize: "clamp(2rem,5vw,3.2rem)" }}>Galeri kuliner</h1>
      {cats?.provisional && <Notice kind="warn">Nama kategori masih sementara sampai ditetapkan kelompok pengembang.</Notice>}
      <div className="filters">
        <div style={{ flex: "1 1 260px" }}>
          <label htmlFor="cari" className="visually-hidden">Cari hidangan</label>
          <input id="cari" type="search" placeholder="Cari nama, daerah, ID karya, #TokenID, atau pemilik (0x…)" value={text} onChange={(e) => onSearch(e.target.value)} />
        </div>
        <button className="chip" aria-pressed={!kategori} onClick={() => update({ kategori: "", hal: "" })}>Semua</button>
        {(cats?.categories || []).map((c) => (
          <button key={c.slug} className="chip" aria-pressed={kategori === c.slug} onClick={() => update({ kategori: c.slug, hal: "" })}>{c.name}</button>
        ))}
      </div>
      <Notice kind="error">{err}</Notice>
      {!data && !err && <Loading what="galeri" />}
      {data && data.items.length === 0 && <p className="muted" data-testid="empty">Tidak ada karya yang cocok. Ubah kata kunci atau kategori.</p>}
      <div className="grid">{(data?.items || []).map((d) => <DishCard key={d.work_id} d={d} onQuickView={setSelectedDish} />)}</div>
      {selectedDish && <NFTDetailModal dish={selectedDish} onClose={() => setSelectedDish(null)} />}
      {data && data.total > data.page_size && (
        <nav className="pager" aria-label="Halaman">
          <button className="btn ghost sm" disabled={page <= 1} onClick={() => update({ hal: String(page - 1) })}>Sebelumnya</button>
          <span>Halaman {page} dari {pages}</span>
          <button className="btn ghost sm" disabled={page >= pages} onClick={() => update({ hal: String(page + 1) })}>Berikutnya</button>
        </nav>
      )}
    </div>
  );
}
