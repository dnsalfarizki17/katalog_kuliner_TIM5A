import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { AuthedImage, Loading, Notice, ProvenanceChain, StatusBadge } from "../components";
import { sendMint, WalletError } from "../wallet";

const ACTION = {
  submitted: "Diajukan kreator", start_review: "Mulai ditinjau", approve: "Disetujui", request_revision: "Revisi diminta", reject: "Ditolak",
  correct_category: "Kategori dikoreksi", publish_prepared: "Penerbitan disiapkan (IPFS)", publish_aborted: "Penerbitan dibatalkan sebelum transaksi",
  publish_retry: "Dicoba ulang", tx_confirmed: "Transaksi terkonfirmasi", tx_reverted: "Transaksi gagal (revert)", tx_pending: "Transaksi menunggu konfirmasi",
  tx_failed: "Transaksi tidak cocok/gagal", tx_wrong_network: "Jaringan salah",
};

export default function CuratorReview() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const [cats, setCats] = useState(null);
  const [note, setNote] = useState("");
  const [err, setErr] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState("");
  const [pub, setPub] = useState(null); // {phase, message}
  const poll = useRef(null);

  const load = useCallback(async () => { const x = await api(`/api/curation/dishes/${id}`); setD(x); return x; }, [id]);
  useEffect(() => { load().catch((e) => setErr(e.message)); api("/api/categories", { auth: false }).then(setCats); return () => clearInterval(poll.current); }, [load]);

  const act = async (key, path, body) => {
    setBusy(key); setErr(""); setOk("");
    try { const x = await api(`/api/curation/dishes/${id}/${path}`, { method: "POST", body: body ?? {} }); setD(x); setOk("Tersimpan."); setNote(""); }
    catch (e) { setErr(e.message); } finally { setBusy(""); }
  };
  const correct = async (slug) => {
    setBusy("cat"); setErr("");
    try { await api(`/api/dishes/${id}/category`, { method: "POST", body: { category_slug: slug } }); await load(); setOk("Kategori dikoreksi dan dicatat."); }
    catch (e) { setErr(e.message); } finally { setBusy(""); }
  };

  const watch = () => {
    clearInterval(poll.current);
    let n = 0;
    poll.current = setInterval(async () => {
      n += 1;
      try {
        const s = await api(`/api/curation/dishes/${id}/publish/status`);
        if (s.dish_status !== "publishing") { clearInterval(poll.current); const x = await load(); setPub({ phase: x.status, message: x.status === "published" ? "Transaksi terkonfirmasi." : "Penerbitan gagal." }); }
      } catch (e) { setPub({ phase: "waiting", message: `Belum dapat memeriksa jaringan: ${e.message}` }); }
      if (n > 40) { clearInterval(poll.current); setPub({ phase: "waiting", message: "Konfirmasi belum diterima. Muat ulang halaman nanti untuk memeriksa kembali." }); }
    }, 3000);
  };

  // Alur publikasi: IPFS -> wallet kurator menandatangani -> backend memverifikasi dari RPC.
  const publish = async () => {
    setErr(""); setOk(""); setPub({ phase: "ipfs", message: "Menyimpan foto dan metadata ke IPFS…" });
    let prep;
    try { prep = await api(`/api/curation/dishes/${id}/publish/prepare`, { method: "POST" }); }
    catch (e) { setPub(null); setErr(e.message); return; }
    await load();
    setPub({ phase: "wallet", message: "Menunggu persetujuan di wallet Anda…" });
    let txHash;
    try {
      txHash = await sendMint({ contractAddress: prep.contract_address, chainId: prep.chain_id, expectedSigner: prep.expected_signer, creator: prep.mint.creator, workId: prep.mint.work_id, tokenUri: prep.mint.token_uri });
    } catch (e) {
      const reason = e instanceof WalletError ? (e.code === "wrong_account" ? "other" : e.code === "no_wallet" ? "wallet_disconnected" : e.code) : "other";
      try { await api(`/api/curation/dishes/${id}/publish/abort`, { method: "POST", body: { reason, detail: e.message } }); } catch { /* status ditinjau ulang di bawah */ }
      await load().catch(() => {});
      setPub({ phase: "aborted", message: e.message });
      return;
    }
    setPub({ phase: "confirming", message: "Transaksi terkirim. Menunggu konfirmasi jaringan…" });
    try {
      const r = await api(`/api/curation/dishes/${id}/publish/submit-tx`, { method: "POST", body: { tx_hash: txHash } });
      setD(r.dish);
      if (r.dish_status === "publishing") { setPub({ phase: "confirming", message: "Transaksi belum terkonfirmasi. Memeriksa berkala…" }); watch(); }
      else setPub({ phase: r.dish_status, message: r.dish_status === "published" ? "Transaksi terkonfirmasi di jaringan." : r.detail || "Penerbitan gagal." });
    } catch (e) { setPub({ phase: "confirming", message: `Transaksi terkirim (${txHash.slice(0, 10)}…) tetapi verifikasi belum berhasil: ${e.message}. Memeriksa berkala…` }); watch(); }
  };

  if (err && !d) return <div className="wrap section"><Notice kind="error">{err}</Notice></div>;
  if (!d) return <div className="wrap section"><Loading what="karya" /></div>;
  const primary = d.images.find((i) => i.is_primary) || d.images[0];
  const pred = (k) => [...d.predictions].reverse().find((p) => p.model_kind === k);
  const catName = Object.fromEntries((cats?.categories || []).map((c) => [c.slug, c.name]));
  const canReview = ["submitted", "reviewing"].includes(d.status);

  return (
    <div className="wrap section">
      <p><Link to="/kurator">Kembali ke daftar</Link></p>
      <div className="row"><span className="catalog-no">{d.work_id}</span>{d.is_demo && <span className="badge demo">DEMO</span>}<StatusBadge status={d.status} label={d.status_label} /></div>
      <h1 style={{ fontSize: "clamp(1.8rem,4vw,2.8rem)" }}>{d.name}</h1>
      <ProvenanceChain dish={d} />
      <Notice kind="error">{err}</Notice>
      <Notice kind="ok">{ok}</Notice>

      <div className="two" style={{ alignItems: "start" }}>
        <div className="stack">
          <div className="detail-photo">{primary && <AuthedImage src={primary.url} alt={`Foto ${d.name}`} />}</div>
          <section className="panel">
            <h2>Hasil AI</h2>
            {!pred("cnn") && !pred("svm") && <p className="muted" data-testid="no-ai">Belum ada hasil klasifikasi (model AI belum dijalankan atau tidak tersedia).</p>}
            {[["CNN (utama)", pred("cnn")], ["SVM (pembanding)", pred("svm")]].map(([n, p]) => p && (
              <div className="pred" key={n}><span><strong>{n}</strong>: {catName[p.predicted_slug] || p.predicted_slug}{p.service_mode === "mock" && <span className="badge demo" style={{ marginLeft: ".4rem" }}>MOCK</span>}</span><span>{Math.round((p.confidence || 0) * 100)}%</span></div>))}
            <p className="small muted">Saran AI tidak mengikat. Kategori final ditentukan manusia.</p>
            <label htmlFor="kc">Kategori final</label>
            <select id="kc" value={d.category?.slug || ""} disabled={!canReview || busy === "cat"} onChange={(e) => correct(e.target.value)}>
              <option value="" disabled>Pilih</option>{(cats?.categories || []).map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}</select>
          </section>
        </div>

        <div className="stack">
          <section className="panel">
            <h2>Informasi karya</h2>
            <dl className="facts">
              <dt>Asal daerah</dt><dd>{d.origin_region || "-"}</dd>
              <dt>Kreator</dt><dd>{d.creator_display_name}</dd>
              <dt>Kontributor</dt><dd>{d.contributor?.name || "-"} {d.contributor && !d.contributor.public_consent && <span className="badge prov">nama tidak dipublikasikan</span>}</dd>
              <dt>Lisensi</dt><dd>{d.license?.name || <strong>belum dipilih</strong>}</dd>
              <dt>Catatan izin</dt><dd>{d.license?.permission_note || "-"}</dd>
            </dl>
            <h3 style={{ marginTop: "1rem" }}>Fakta dan sumber</h3>
            <ul className="plain">{d.facts.map((f) => <li key={f.id}><strong>{f.kind}</strong>: {f.text}<div className="small muted">Sumber: {f.source || <strong style={{ color: "var(--sambal)" }}>belum dicantumkan</strong>}</div></li>)}</ul>
            <h3 style={{ marginTop: "1rem" }}>Cerita{d.story_ai_assisted && " (dibantu AI)"}</h3>
            <div className="story">{d.story || <span className="muted">Belum ada cerita.</span>}</div>
            {d.stories.length > 0 && <p className="small muted">{d.stories.length} versi draf AI tersimpan lengkap dengan prompt dan versi model.</p>}
          </section>

          {canReview && (
            <section className="panel" aria-labelledby="h-keputusan">
              <h2 id="h-keputusan">Keputusan kurasi</h2>
              {d.status === "submitted" && <button className="btn" disabled={!!busy} onClick={() => act("start", "start-review")}>Mulai tinjau</button>}
              {d.status === "reviewing" && (<>
                <div className="field"><label htmlFor="note">Catatan untuk kreator</label><textarea id="note" value={note} onChange={(e) => setNote(e.target.value)} /><div className="hint">Wajib untuk revisi dan penolakan.</div></div>
                <div className="row">
                  <button className="btn kunyit" disabled={!!busy} onClick={() => act("approve", "approve", { note })}>Setujui</button>
                  <button className="btn ghost" disabled={!!busy} onClick={() => act("rev", "request-revision", { note })}>Minta revisi</button>
                  <button className="btn danger" disabled={!!busy} onClick={() => act("rej", "reject", { note })}>Tolak</button>
                </div></>)}
            </section>)}
          {d.curator_note && <Notice>Catatan kurator: {d.curator_note}</Notice>}

          {["approved", "publishing", "failed", "published"].includes(d.status) && (
            <section className="panel" aria-labelledby="h-terbit" data-testid="publish-panel">
              <h2 id="h-terbit">Penerbitan token</h2>
              {d.status === "approved" && (<>
                <p>Foto dan metadata akan disimpan ke IPFS, lalu Anda menandatangani transaksi mint di wallet kurator. Status baru menjadi “Diterbitkan” setelah jaringan mengonfirmasi.</p>
                <button className="btn kunyit" onClick={publish} disabled={!!pub && !["aborted", "failed"].includes(pub.phase)}>Terbitkan sebagai token</button></>)}
              {d.status === "failed" && (<>
                <Notice kind="error">Penerbitan gagal dan tidak ada token yang diterbitkan: {d.transactions[d.transactions.length - 1]?.error || "transaksi tidak berhasil"}.</Notice>
                <button className="btn" onClick={() => act("retry", "publish/retry")}>Kembalikan ke Disetujui untuk coba lagi</button></>)}
              {d.status === "published" && d.asset && <><Notice kind="ok">Token #{d.asset.token_id} diterbitkan dan terkonfirmasi.</Notice><Link className="btn" to={`/verifikasi/${d.work_id}`}>Buka halaman verifikasi</Link></>}
              {pub && d.status !== "published" && <Notice kind={pub.phase === "aborted" ? "warn" : pub.phase === "failed" ? "error" : pub.phase === "published" ? "ok" : ""} data-testid="publish-msg">{pub.message}</Notice>}
              {d.status === "publishing" && !pub && <Notice>Penerbitan sedang berlangsung. <button className="btn ghost sm" onClick={watch}>Periksa status</button></Notice>}
              {d.transactions.length > 0 && (
                <details><summary>Riwayat transaksi</summary>
                  <ul className="plain">{d.transactions.map((t) => <li key={t.id} className="small">#{t.id} {t.status}{t.tx_hash && <> · <span className="mono">{t.tx_hash}</span></>}{t.error && <> · {t.error}</>}</li>)}</ul></details>)}
            </section>)}

          {d.reviews.length > 0 && (
            <section className="panel"><h2>Riwayat kurasi</h2>
              <ul className="plain">{[...d.reviews].reverse().map((r) => <li key={r.id} className="small"><strong>{ACTION[r.action] || r.action}</strong> oleh {r.reviewer}{r.note && <>: {r.note}</>}</li>)}</ul></section>)}
        </div>
      </div>
    </div>
  );
}
