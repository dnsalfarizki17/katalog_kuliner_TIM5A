import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { AuthedImage, Loading, Notice, PredictionResult, StatusBadge } from "../components";
import { useWallet } from "../WalletContext";
import { ROLE_WALLETS, isExpectedRoleWallet } from "../wallet";

const EMPTY = {
  name: "", origin_region: "", category_slug: "", story: "", license_code: "", permission_note: "",
  contributor_name: "", contributor_role: "", public_consent: false,
  sources: [{ citation: "", url: "", source_type: "" }], facts: [{ kind: "bahan", text: "", source_index: 0 }],
};
const KINDS = ["bahan", "ciri-khas", "asal-usul", "penyajian", "lainnya"];

function toForm(d) {
  const sources = d.sources.length ? d.sources.map((s) => ({ citation: s.citation, url: s.url || "", source_type: s.source_type || "" })) : EMPTY.sources;
  const idx = (id) => { const i = d.sources.findIndex((s) => s.id === id); return i >= 0 ? i : null; };
  return {
    name: d.name, origin_region: d.origin_region || "", category_slug: d.category?.slug || "", story: d.story || "",
    license_code: d.license?.code || "", permission_note: d.license?.permission_note || "",
    contributor_name: d.contributor?.name || "", contributor_role: d.contributor?.role_description || "", public_consent: !!d.contributor?.public_consent,
    sources, facts: d.facts.length ? d.facts.map((f) => ({ kind: f.kind, text: f.text, source_index: idx(f.source_id) })) : EMPTY.facts,
  };
}

// Membersihkan baris kosong dan memetakan ulang indeks sumber agar tetap benar.
function toPayload(f) {
  const map = new Map(); const sources = [];
  f.sources.forEach((s, i) => { if (s.citation.trim()) { map.set(i, sources.length); sources.push({ citation: s.citation.trim(), url: s.url.trim() || null, source_type: s.source_type || null }); } });
  const facts = f.facts.filter((x) => x.text.trim()).map((x) => ({ kind: x.kind, text: x.text.trim(), source_index: x.source_index !== null && map.has(Number(x.source_index)) ? map.get(Number(x.source_index)) : null }));
  return { ...f, category_slug: f.category_slug || null, license_code: f.license_code || null, origin_region: f.origin_region || null, story: f.story || null, permission_note: f.permission_note || null, contributor_name: f.contributor_name || null, contributor_role: f.contributor_role || null, sources, facts };
}

export default function DishEditor() {
  const { id } = useParams();
  const nav = useNavigate();
  const [f, setF] = useState(EMPTY);
  const [dish, setDish] = useState(null);
  const [cats, setCats] = useState(null);
  const [lics, setLics] = useState([]);
  const [me, setMe] = useState(null);
  const [aiHealth, setAiHealth] = useState(null);
  const [err, setErr] = useState("");
  const [errs, setErrs] = useState([]);
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState("");
  const [localPreview, setLocalPreview] = useState(null); // { url, width, height, imageId, cacheBuster }
  const [activeImageId, setActiveImageId] = useState(null);
  const [imageVersion, setImageVersion] = useState(() => Date.now());
  const localPreviewUrlRef = useRef(null);
  const { address: walletAddress, isConnected: walletConnected } = useWallet();
  const isCreatorWalletValid = walletConnected && isExpectedRoleWallet("creator", walletAddress);
  const editable = !dish || ["draft", "revision"].includes(dish.status);
  const set = (k, v) => setF((p) => ({ ...p, [k]: v }));

  const clearLocalPreview = useCallback(() => {
    if (localPreviewUrlRef.current) {
      URL.revokeObjectURL(localPreviewUrlRef.current);
      localPreviewUrlRef.current = null;
    }
    setLocalPreview(null);
  }, []);

  useEffect(() => () => {
    if (localPreviewUrlRef.current) {
      URL.revokeObjectURL(localPreviewUrlRef.current);
      localPreviewUrlRef.current = null;
    }
  }, []);

  const load = useCallback(async (keepForm = false) => {
    const d = await api(`/api/me/dishes/${id}`);
    setDish(d);
    if (!keepForm) setF(toForm(d)); else setF((p) => ({ ...p, story: d.story || "" }));
  }, [id]);
  useEffect(() => {
    api("/api/categories", { auth: false }).then(setCats);
    api("/api/licenses", { auth: false }).then(setLics);
    api("/api/auth/me").then(setMe);
    api("/api/system/status", { auth: false }).then((r) => setAiHealth(r?.ai_service || { status: "unreachable" })).catch(() => setAiHealth({ status: "unreachable" }));
    if (id) load().catch((e) => setErr(e.message));
  }, [id, load]);

  const catName = useMemo(() => Object.fromEntries((cats?.categories || []).map((c) => [c.slug, c.name])), [cats]);
  const run = async (key, fn) => { setBusy(key); setErr(""); setErrs([]); setOk(""); try { await fn(); } catch (e) { setErr(e.message); setErrs(e.errors || []); } finally { setBusy(""); } };

  const save = () => run("save", async () => {
    const body = toPayload(f);
    if (!id) { const d = await api("/api/dishes", { method: "POST", body }); nav(`/kreator/karya/${d.id}`, { replace: true }); return; }
    const d = await api(`/api/dishes/${id}`, { method: "PUT", body }); setDish(d); setF(toForm(d)); setOk("Draf disimpan.");
  });
  const upload = (file) => run("upload", async () => {
    const objectUrl = URL.createObjectURL(file);
    if (localPreviewUrlRef.current) {
      URL.revokeObjectURL(localPreviewUrlRef.current);
    }
    localPreviewUrlRef.current = objectUrl;
    const cacheBuster = Date.now();
    setLocalPreview({ url: objectUrl, width: null, height: null, imageId: null, cacheBuster });

    const probe = new Image();
    probe.onload = () => {
      if (localPreviewUrlRef.current === objectUrl) {
        setLocalPreview((prev) => (prev ? { ...prev, width: probe.naturalWidth, height: probe.naturalHeight } : prev));
      }
    };
    probe.src = objectUrl;

    const fd = new FormData();
    fd.append("file", file);
    try {
      const uploaded = await api(`/api/dishes/${id}/images`, { method: "POST", form: fd });
      const ts = Date.now();
      setActiveImageId(uploaded.id);
      setImageVersion(ts);
      setLocalPreview((prev) => (
        prev && localPreviewUrlRef.current === objectUrl
          ? { ...prev, imageId: uploaded.id, width: uploaded.width, height: uploaded.height, serverUrl: `${uploaded.url}?t=${ts}`, cacheBuster: ts }
          : prev
      ));
      await load(true);
      setOk("Foto diunggah.");
    } catch (e) {
      if (localPreviewUrlRef.current === objectUrl) {
        clearLocalPreview();
      }
      throw e;
    }
  });
  const delImg = (iid) => run("delimg", async () => {
    await api(`/api/dishes/${id}/images/${iid}`, { method: "DELETE" });
    if (localPreview?.imageId === iid || activeImageId === iid || dish?.images?.find((i) => i.id === iid)?.is_primary) {
      clearLocalPreview();
      setActiveImageId(null);
    }
    setImageVersion(Date.now());
    await load(true);
  });
  const classify = () => run("classify", async () => {
    const targetImageId =
      activeImageId ||
      localPreview?.imageId ||
      dish?.images?.find((i) => i.is_primary)?.id ||
      dish?.images?.[0]?.id;
    const classifyUrl = targetImageId
      ? `/api/dishes/${id}/classify?image_id=${targetImageId}`
      : `/api/dishes/${id}/classify`;
    const res = await api(classifyUrl, { method: "POST" });
    await load(true);
    const pred = (res?.predictions || []).find((p) => p.model_kind === "gemini") || res?.predictions?.[0];
    const st = pred?.status || pred?.analysis?.status;
    if (st === "not_food" || st === "other_food" || st === "uncertain") {
      setErr("Gambar tersebut tidak sesuai dengan kategori");
    } else {
      setOk("Klasifikasi selesai. Hasil ini hanya saran.");
    }
  });
  const correct = (slug) => run("correct", async () => { await api(`/api/dishes/${id}/category`, { method: "POST", body: { category_slug: slug } }); await load(true); set("category_slug", slug); setOk("Kategori dikoreksi dan dicatat."); });
  const submit = () => run("submit", async () => {
    if (!walletConnected || !isExpectedRoleWallet("creator", walletAddress)) {
      throw new Error(
        ROLE_WALLETS.creator
          ? `Pengajuan makanan hanya dapat dilakukan jika MetaMask terhubung dengan akun Kreator (${ROLE_WALLETS.creator}).`
          : "Hubungkan MetaMask Anda terlebih dahulu untuk mengajukan makanan ke kurator."
      );
    }
    await api(`/api/dishes/${id}`, { method: "PUT", body: toPayload(f) });
    await api(`/api/dishes/${id}/submit`, { method: "POST" }); await load(); setOk("Karya diajukan ke kurator.");
  });

  if (id && !dish && !err) return <div className="wrap section"><Loading what="karya" /></div>;
  const lastPred = (k) => [...(dish?.predictions || [])].reverse().find((p) => p.model_kind === k);
  const gemini = lastPred("gemini"), cnn = lastPred("cnn"), svm = lastPred("svm");
  const primaryPrediction = gemini || cnn;
  const modelPredictions = gemini
    ? [["Gemini Vision", gemini]]
    : [["CNN Lokal (Fallback)", cnn], ["SVM Lokal (Fallback)", svm]].filter(([, prediction]) => prediction);

  return (
    <div className="wrap section">
      <div className="row"><h1 style={{ fontSize: "clamp(1.8rem,4vw,2.6rem)" }}>{id ? `Karya ${dish?.work_id || ""}` : "Ajukan hidangan baru"}</h1>{dish && <StatusBadge status={dish.status} label={dish.status_label} />}</div>
      {dish?.status === "revision" && <Notice kind="warn">Kurator meminta revisi: {dish.curator_note}</Notice>}
      {dish && !editable && <Notice>Karya berstatus “{dish.status_label}” dan tidak dapat diubah. Kurator yang akan memprosesnya.</Notice>}
      {me && !me.wallet_verified && <Notice kind="warn">Wallet belum diverifikasi. Hubungkan wallet di dashboard kreator sebelum mengajukan, karena token akan dikirim ke alamat tersebut.</Notice>}
      <Notice kind="error">{err}{errs.length > 0 && <ul>{errs.map((e) => <li key={e}>{e}</li>)}</ul>}</Notice>
      <Notice kind="ok">{ok}</Notice>

      <div className="two" style={{ alignItems: "start" }}>
        <form className="panel" onSubmit={(e) => { e.preventDefault(); save(); }} aria-label="Formulir karya">
          <fieldset disabled={!editable} style={{ border: 0, padding: 0, margin: 0 }}>
            <h2>Informasi hidangan</h2>
            <div className="field"><label htmlFor="name">Nama hidangan</label><input id="name" type="text" required minLength={2} value={f.name} onChange={(e) => set("name", e.target.value)} /></div>
            <div className="field"><label htmlFor="origin">Asal daerah</label><input id="origin" type="text" value={f.origin_region} onChange={(e) => set("origin_region", e.target.value)} /></div>
            <div className="field"><label htmlFor="cat">Kategori</label>
              <select id="cat" value={f.category_slug} onChange={(e) => set("category_slug", e.target.value)}>
                <option value="">Pilih kategori</option>
                {(cats?.categories || []).map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
              </select>
              {cats?.provisional && <div className="hint">Nama kategori masih sementara.</div>}
            </div>
            <div className="field"><label htmlFor="story">Cerita kuliner</label><textarea id="story" value={f.story} onChange={(e) => set("story", e.target.value)} /><div className="hint">Tulis sendiri atau terima draf dari AI di panel samping, lalu periksa.</div></div>

            <h2>Sumber informasi</h2>
            {f.sources.map((s, i) => (
              <div className="repeater" key={i}>
                <div className="field"><label htmlFor={`sc${i}`}>Rujukan sumber {i + 1}</label><input id={`sc${i}`} type="text" placeholder="Judul, narasumber, atau wawancara" value={s.citation} onChange={(e) => set("sources", f.sources.map((x, j) => (j === i ? { ...x, citation: e.target.value } : x)))} /></div>
                <div className="row">
                  <div className="grow"><label htmlFor={`su${i}`}>Tautan (opsional)</label><input id={`su${i}`} type="url" value={s.url} onChange={(e) => set("sources", f.sources.map((x, j) => (j === i ? { ...x, url: e.target.value } : x)))} /></div>
                  <div><label htmlFor={`st${i}`}>Jenis</label><select id={`st${i}`} value={s.source_type} onChange={(e) => set("sources", f.sources.map((x, j) => (j === i ? { ...x, source_type: e.target.value } : x)))}><option value="">-</option>{["buku", "web", "wawancara", "pengalaman-langsung"].map((t) => <option key={t}>{t}</option>)}</select></div>
                </div>
                {f.sources.length > 1 && <button type="button" className="btn ghost sm" onClick={() => set("sources", f.sources.filter((_, j) => j !== i))}>Hapus sumber</button>}
              </div>
            ))}
            <button type="button" className="btn ghost sm" onClick={() => set("sources", [...f.sources, { citation: "", url: "", source_type: "" }])}>Tambah sumber</button>

            <h2 style={{ marginTop: "1.5rem" }}>Bahan dan ciri khas</h2>
            <p className="hint">Setiap fakta harus merujuk ke satu sumber di atas. Fakta inilah satu-satunya konteks yang dipakai AI untuk draf cerita.</p>
            {f.facts.map((x, i) => (
              <div className="repeater" key={i}>
                <div className="row">
                  <div><label htmlFor={`fk${i}`}>Jenis</label><select id={`fk${i}`} value={x.kind} onChange={(e) => set("facts", f.facts.map((y, j) => (j === i ? { ...y, kind: e.target.value } : y)))}>{KINDS.map((k) => <option key={k}>{k}</option>)}</select></div>
                  <div className="grow"><label htmlFor={`ft${i}`}>Fakta {i + 1}</label><input id={`ft${i}`} type="text" value={x.text} onChange={(e) => set("facts", f.facts.map((y, j) => (j === i ? { ...y, text: e.target.value } : y)))} /></div>
                </div>
                <div className="field" style={{ marginTop: ".5rem" }}><label htmlFor={`fs${i}`}>Sumber fakta</label>
                  <select id={`fs${i}`} value={x.source_index ?? ""} onChange={(e) => set("facts", f.facts.map((y, j) => (j === i ? { ...y, source_index: e.target.value === "" ? null : Number(e.target.value) } : y)))}>
                    <option value="">Belum dipilih</option>
                    {f.sources.map((s, k) => <option key={k} value={k}>{s.citation.trim() ? `Sumber ${k + 1}: ${s.citation.slice(0, 50)}` : `Sumber ${k + 1} (kosong)`}</option>)}
                  </select></div>
                {f.facts.length > 1 && <button type="button" className="btn ghost sm" onClick={() => set("facts", f.facts.filter((_, j) => j !== i))}>Hapus fakta</button>}
              </div>
            ))}
            <button type="button" className="btn ghost sm" onClick={() => set("facts", [...f.facts, { kind: "bahan", text: "", source_index: f.sources.length ? 0 : null }])}>Tambah fakta</button>

            <h2 style={{ marginTop: "1.5rem" }}>Kontributor dan lisensi</h2>
            <div className="field"><label htmlFor="cn">Nama kontributor (atribusi)</label><input id="cn" type="text" value={f.contributor_name} onChange={(e) => set("contributor_name", e.target.value)} /></div>
            <div className="field"><label htmlFor="cr">Peran kontributor</label><input id="cr" type="text" placeholder="mis. fotografer, penutur cerita" value={f.contributor_role} onChange={(e) => set("contributor_role", e.target.value)} /></div>
            <label className="check field"><input type="checkbox" checked={f.public_consent} onChange={(e) => set("public_consent", e.target.checked)} /><span>Saya setuju nama kontributor ditampilkan publik pada galeri dan metadata IPFS. Tanpa persetujuan, nama tidak dipublikasikan.</span></label>
            <div className="field"><label htmlFor="lic">Lisensi / izin penggunaan</label>
              <select id="lic" value={f.license_code} onChange={(e) => set("license_code", e.target.value)}><option value="">Pilih lisensi</option>{lics.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}</select></div>
            <div className="field"><label htmlFor="pn">Catatan izin</label><textarea id="pn" style={{ minHeight: "4.5rem" }} value={f.permission_note} onChange={(e) => set("permission_note", e.target.value)} /><div className="hint">Wajib bila memilih “Izin tertulis dari pemilik karya”. Jangan menaruh data pribadi sensitif; isi ini dapat menjadi publik.</div></div>
            <button className="btn" disabled={busy === "save"}>{id ? "Simpan draf" : "Simpan dan lanjut unggah foto"}</button>
          </fieldset>
        </form>

        <div className="stack">
          {!id && <div className="panel"><p className="muted">Simpan draf terlebih dahulu untuk membuka unggah foto, klasifikasi AI, dan draf cerita.</p></div>}
          {id && dish && (
            <>
              <section className="panel" aria-labelledby="h-foto">
                <h2 id="h-foto">Foto</h2>
                <div className="row">
                  {(() => {
                    const serverImages = dish.images || [];
                    if (localPreview && !serverImages.length) {
                      return (
                        <div key="local-preview" style={{ width: 150 }} data-testid="photo-item">
                          <AuthedImage className="thumb" src={localPreview.url} alt="Foto hidangan" />
                          <div className="small">
                            Foto utama{localPreview.width && localPreview.height ? ` · ${localPreview.width}×${localPreview.height}` : ""}
                          </div>
                          {editable && (
                            <button
                              type="button"
                              className="btn ghost sm"
                              onClick={() => (localPreview.imageId ? delImg(localPreview.imageId) : clearLocalPreview())}
                            >
                              Hapus
                            </button>
                          )}
                        </div>
                      );
                    }
                    return serverImages
                      .filter((im) => !(localPreview?.imageId && !im.is_primary && im.id === localPreview.imageId))
                      .map((im) => {
                        const useLocal = Boolean(localPreview && im.is_primary);
                        const previewSrc = useLocal
                          ? (localPreview.url || localPreview.serverUrl)
                          : `${im.url}?t=${imageVersion}`;
                        const w = useLocal && localPreview.width ? localPreview.width : im.width;
                        const h = useLocal && localPreview.height ? localPreview.height : im.height;
                        const deleteTargetId = useLocal && localPreview.imageId ? localPreview.imageId : im.id;
                        return (
                          <div key={im.id} style={{ width: 150 }} data-testid="photo-item">
                            <AuthedImage className="thumb" src={previewSrc} alt="Foto hidangan" />
                            <div className="small">{im.is_primary ? "Foto utama" : "Tambahan"} · {w}×{h}</div>
                            {editable && <button type="button" className="btn ghost sm" onClick={() => delImg(deleteTargetId)}>Hapus</button>}
                          </div>
                        );
                      });
                  })()}
                </div>
                {editable && (
                  <div className="field" style={{ marginTop: "1rem" }}><label htmlFor="file">Unggah foto (JPEG, PNG, atau WebP, maks. 8 MB)</label>
                    <input id="file" type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => { const x = e.target.files[0]; e.target.value = ""; if (x) upload(x); }} />
                    <div className="hint">Metadata EXIF termasuk lokasi GPS dibuang otomatis karena foto dapat berakhir di IPFS publik.</div></div>)}
              </section>

              <section className="panel" aria-labelledby="h-ai">
                <div className="row" style={{ justifyContent: "space-between", alignItems: "center", marginBottom: ".4rem" }}>
                  <h2 id="h-ai" style={{ margin: 0 }}>Saran kategori dari AI</h2>
                  <div className="row" style={{ gap: ".35rem" }}>
                    {!aiHealth ? (
                      <span className="badge">Memeriksa AI…</span>
                    ) : aiHealth.gemini_vision ? (
                      <span className="badge approved">✓ Gemini Vision Siap</span>
                    ) : aiHealth.local_models?.available ? (
                      <span className="badge revision">⚡ Fallback Model Lokal Siap</span>
                    ) : (
                      <span className="badge failed">✕ AI Server Offline</span>
                    )}
                    {aiHealth?.local_models?.available && aiHealth?.gemini_vision && (
                      <span className="badge" title="Model CNN/SVM lokal siap sebagai cadangan">Fallback CNN/SVM Siap</span>
                    )}
                  </div>
                </div>
                <p className="hint">Gemini Vision menganalisis tampilan foto dengan cadangan otomatis model lokal (CNN/SVM) bila Gemini tidak tersedia. Hasil hanya saran visual, bukan kepastian atau penilaian gizi, alergi, maupun keamanan.</p>
                <button className="btn" disabled={!dish.images.length || busy === "classify" || !editable} onClick={classify}>Jalankan klasifikasi</button>
                {primaryPrediction && ["not_food", "other_food", "uncertain"].includes(primaryPrediction.status || primaryPrediction.analysis?.status) && (
                  <Notice kind="warn" style={{ marginTop: ".8rem" }}>Gambar tersebut tidak sesuai dengan kategori</Notice>
                )}
                {modelPredictions.map(([n, p]) => (
                  <div className="pred" key={n} data-testid={`pred-${n.slice(0, 3).toLowerCase()}`}>
                    <div><strong>{n}</strong>
                      {p.service_mode === "mock" && <span className="badge demo" style={{ marginLeft: ".4rem" }}>MOCK</span>}
                      {p.service_mode === "synthetic_test" && <span className="badge demo" style={{ marginLeft: ".4rem" }}>SMOKE TEST</span>}
                      <PredictionResult prediction={p} categories={catName} />
                      <div className="bar" aria-hidden="true"><span style={{ width: `${Math.round((p.confidence || 0) * 100)}%` }} /></div></div>
                    <div>{Math.round((p.confidence || 0) * 100)}%</div>
                  </div>))}
                {primaryPrediction && editable && (
                  <div className="row" style={{ marginTop: ".8rem" }}>
                    {primaryPrediction.predicted_slug && <button className="btn ghost sm" onClick={() => correct(primaryPrediction.predicted_slug)}>Gunakan saran {gemini ? "Gemini" : "CNN lama"}</button>}
                    <label htmlFor="corr" className="visually-hidden">Koreksi kategori</label>
                    <select id="corr" style={{ width: "auto" }} value="" onChange={(e) => e.target.value && correct(e.target.value)}><option value="">Koreksi manual…</option>{(cats?.categories || []).map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}</select>
                  </div>)}
                <p className="small muted">Kategori terpilih: <strong>{dish.category?.name || "belum dipilih"}</strong></p>
              </section>

              <StoryPanel dish={dish} editable={editable} reload={() => load(true)} setErr={setErr} />

              {editable && (
                <section className="panel" aria-labelledby="h-kirim">
                  <h2 id="h-kirim">Ajukan ke kurator</h2>
                  <p>Pastikan foto, kategori, cerita, sumber, lisensi, dan kontributor sudah lengkap. Kurator akan memeriksa sebelum karya diterbitkan.</p>
                  {!isCreatorWalletValid && (
                    <Notice kind="warn">
                      {ROLE_WALLETS.creator ? (
                        <>Pengajuan makanan wajib menggunakan MetaMask akun Kreator (<span className="mono">{ROLE_WALLETS.creator}</span>).</>
                      ) : (
                        <>Hubungkan dompet MetaMask yang bersih (EOA) untuk menerima sertifikat NFT karya.</>
                      )}
                      {walletConnected ? (
                        <> Saat ini terhubung ke <span className="mono">{walletAddress}</span>.</>
                      ) : (
                        <> Saat ini MetaMask belum terhubung.</>
                      )}
                    </Notice>
                  )}
                  <button className="btn kunyit" disabled={busy === "submit" || !isCreatorWalletValid} onClick={submit}>Ajukan ke kurator</button>
                </section>)}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function StoryPanel({ dish, editable, reload, setErr }) {
  const [instruction, setInstruction] = useState("");
  const [busy, setBusy] = useState(false);
  const [info, setInfo] = useState(null);
  const [edit, setEdit] = useState({});
  const generate = async () => {
    setBusy(true); setErr(""); setInfo(null);
    try { const r = await api(`/api/dishes/${dish.id}/story/generate`, { method: "POST", body: { instruction: instruction || null } }); setInfo(r); setInstruction(""); await reload(); }
    catch (e) { setInfo({ error: e.message, code: e.code }); } finally { setBusy(false); }
  };
  const accept = async (s) => {
    setBusy(true); setErr("");
    try { await api(`/api/dishes/${dish.id}/story/accept`, { method: "POST", body: { story_id: s.id, text: edit[s.id] ?? s.text } }); await reload(); }
    catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  return (
    <section className="panel" aria-labelledby="h-llm">
      <h2 id="h-llm">Draf cerita dengan AI</h2>
      <p className="hint">AI hanya memakai fakta dan sumber yang Anda isi. Draf belum menjadi cerita karya sampai Anda memeriksanya dan menekan “Terima”.</p>
      {editable && (<>
        <label htmlFor="ins">Arahan tambahan (opsional)</label>
        <input id="ins" type="text" placeholder="mis. buat lebih singkat" value={instruction} onChange={(e) => setInstruction(e.target.value)} />
        <button className="btn" style={{ marginTop: ".6rem" }} disabled={busy} onClick={generate}>Buat draf</button></>)}
      {info?.error && <Notice kind={info.code === "llm_not_configured" ? "warn" : "error"} data-testid="llm-msg">{info.error}</Notice>}
      {info?.kind === "refused" && <Notice kind="warn" data-testid="llm-refused">AI menolak: {info.text.replace("TIDAK_DIDUKUNG_KATALOG:", "").trim() || "permintaan tidak didukung fakta katalog."}</Notice>}
      <ul className="plain" style={{ marginTop: "1rem" }}>
        {[...dish.stories].reverse().map((s) => (
          <li key={s.id} data-testid="story-version">
            <div className="small muted">Versi {s.version} · {s.provider}/{s.model_name} · {s.status === "refused" ? "ditolak AI" : s.status === "accepted" ? "diterima" : s.status === "discarded" ? "digantikan" : "draf"}</div>
            {s.instruction && <div className="small">Arahan: {s.instruction}</div>}
            {s.status === "draft" && editable ? (<>
              <textarea aria-label={`Teks draf versi ${s.version}`} value={edit[s.id] ?? s.text} onChange={(e) => setEdit({ ...edit, [s.id]: e.target.value })} />
              <button className="btn kunyit sm" disabled={busy} onClick={() => accept(s)}>Terima setelah saya periksa</button></>) : <p className="small">{s.text.slice(0, 220)}{s.text.length > 220 ? "…" : ""}</p>}
          </li>))}
      </ul>
    </section>
  );
}
