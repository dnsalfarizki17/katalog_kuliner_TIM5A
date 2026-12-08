import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { AuthedImage, Loading, Notice, PredictionResult, ProvenanceChain, StatusBadge } from "../components";
import { sendMint, waitForReceipt, watchAssetInWallet, WalletError, short, getExplorerTxUrl, ROLE_WALLETS, isExpectedRoleWallet } from "../wallet";
import { useWallet } from "../WalletContext";

const ACTION = {
  start_review: "Mulai ditinjau",
  approve: "Disetujui",
  reject: "Ditolak",
  request_revision: "Minta revisi",
  correct_category: "Kategori dikoreksi",
  publish_prepared: "Penerbitan disiapkan (IPFS)",
  publish_aborted: "Penerbitan dibatalkan sebelum transaksi",
  tx_confirmed: "Transaksi terkonfirmasi di blockchain",
  tx_reverted: "Transaksi revert pada blockchain",
  tx_failed: "Transaksi gagal",
  publish_retry: "Dipersiapkan ulang untuk penerbitan",
};

export default function CuratorReview() {
  const { id } = useParams();
  const { isConnected, address, chainId, isCurator, isWrongNetwork, switchNetwork, expectedChainId } = useWallet();
  const [d, setD] = useState(null);
  const [cats, setCats] = useState(null);
  const [err, setErr] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState("");
  const [note, setNote] = useState("");
  const [pub, setPub] = useState(null); // { phase: 'ipfs'|'wallet'|'confirming'|'published'|'failed'|'aborted', message, txHash }
  const statusWatch = useRef({ active: false, timer: null });

  const load = () => api(`/api/curation/dishes/${id}`).then((value) => { setD(value); return value; });
  useEffect(() => {
    load().catch((e) => setErr(e.message));
    api("/api/categories", { auth: false }).then(setCats).catch(() => { });
  }, [id]);
  useEffect(() => () => {
    statusWatch.current.active = false;
    if (statusWatch.current.timer) clearTimeout(statusWatch.current.timer);
  }, []);

  const act = async (label, action, body = {}) => {
    setBusy(label); setErr(""); setOk("");
    try {
      const r = await api(`/api/curation/dishes/${id}/${action}`, { method: "POST", body });
      setD(r);
      setOk(`Tindakan '${label}' berhasil dicatat.`);
      setNote("");
    } catch (e) { setErr(e.message); }
    finally { setBusy(""); }
  };

  const correct = (slug) => act("cat", "category", { category_slug: slug });

  const stopWatching = () => {
    statusWatch.current.active = false;
    if (statusWatch.current.timer) clearTimeout(statusWatch.current.timer);
    statusWatch.current.timer = null;
  };

  const watch = () => {
    if (statusWatch.current.active) return;
    statusWatch.current.active = true;
    setPub((current) => current || { phase: "confirming", message: "Memeriksa status transaksi…" });

    const poll = async () => {
      statusWatch.current.timer = null;
      if (!statusWatch.current.active) return;
      try {
        const s = await api(`/api/curation/dishes/${id}/publish/status`);
        if (!statusWatch.current.active) return;
        if (s.dish_status === "published" || s.tx_status === "confirmed") {
          stopWatching();
          setPub({ phase: "published", message: "Transaksi terkonfirmasi di jaringan. Membuka permintaan Import NFT ke MetaMask…", txHash: s.tx_hash });
          const updated = await load().catch((e) => {
            setErr(`Status on-chain terkonfirmasi, tetapi detail karya gagal dimuat: ${e.message}`);
            return null;
          });
          if (updated?.asset?.token_id != null && updated?.asset?.contract_address) {
            await watchAssetInWallet({
              contractAddress: updated.asset.contract_address,
              tokenId: updated.asset.token_id,
            });
          }
          return;
        }
        if (s.dish_status === "failed") {
          stopWatching();
          setPub({ phase: "failed", message: s.detail || "Transaksi gagal diverifikasi." });
          await load().catch((e) => setErr(`Transaksi gagal; detail karya tidak dapat dimuat: ${e.message}`));
          return;
        }
        if (s.dish_status !== "publishing") {
          stopWatching();
          setPub({ phase: "aborted", message: `Penerbitan tidak lagi berlangsung (status: ${s.dish_status}).` });
          await load().catch((e) => setErr(`Status berubah, tetapi detail karya gagal dimuat: ${e.message}`));
          return;
        }
        if (s.tx_status === "prepared" && !s.tx_hash) {
          stopWatching();
          await load().catch((e) => setErr(`Status persiapan ditemukan, tetapi detail karya gagal dimuat: ${e.message}`));
          setPub(null);
          return;
        }

        const message = s.state === "not_found"
          ? "Hash transaksi belum ditemukan pada jaringan. Pemeriksaan akan dicoba lagi."
          : s.detail || "Transaksi menunggu konfirmasi jaringan. Pemeriksaan akan dicoba lagi.";
        setPub((current) => ({
          ...current,
          phase: "confirming",
          state: s.state,
          chainId: s.tx_chain_id || latestTx?.chain_id || current?.chainId,
          txHash: s.tx_hash || current?.txHash,
          message,
        }));
      } catch (e) {
        if (!statusWatch.current.active) return;
        setPub((current) => ({
          ...current,
          phase: "confirming",
          state: null,
          message: `Status belum dapat diperiksa: ${e.message}. Akan mencoba lagi otomatis.`,
        }));
      }
      if (statusWatch.current.active) {
        statusWatch.current.timer = setTimeout(poll, 5000);
      }
    };
    void poll();
  };

  const recoverPrepared = async () => {
    stopWatching();
    setBusy("recover");
    setErr("");
    setOk("");
    try {
      const result = await api(`/api/curation/dishes/${id}/publish/abort`, {
        method: "POST",
        body: { reason: "wallet_disconnected", detail: "Persiapan dipulihkan dari dashboard kurator sebelum transaksi dikirim." },
      });
      setD(result);
      setPub({ phase: "aborted", message: "Persiapan yang belum mengirim transaksi dibatalkan. Karya kembali siap diterbitkan." });
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy("");
    }
  };

  const recoverNotFound = async () => {
    setBusy("recover");
    setErr("");
    try {
      const result = await api(`/api/curation/dishes/${id}/publish/recover-not-found`, { method: "POST" });
      setD(result);
      setPub({ phase: "failed", state: "not_found", message: "Hash tidak ditemukan dan kontrak lokal belum menerbitkan karya ini. Anda dapat menyiapkan mint baru." });
    } catch (e) {
      setErr(e.message);
    } finally {
      setBusy("");
    }
  };

  // Alur publikasi: IPFS -> wallet kurator menandatangani -> backend memverifikasi dari RPC.
  const publish = async () => {
    setErr("");
    setOk("");
    if (!isConnected || !isExpectedRoleWallet("curator", address)) {
      setErr(
        `Penerbitan (minting) NFT hanya dapat dilakukan jika MetaMask terhubung dengan akun Kurator (${ROLE_WALLETS.curator}).`
      );
      return;
    }
    setPub({ phase: "ipfs", message: "Menyimpan foto dan metadata ke IPFS…" });

    let prep;
    try {
      prep = await api(`/api/curation/dishes/${id}/publish/prepare`, { method: "POST" });
    } catch (e) {
      setPub(null);
      setErr(e.message);
      return;
    }

    await load();
    setPub({ phase: "wallet", message: "Menunggu persetujuan di wallet Anda…" });

    let txHash;
    try {
      txHash = await sendMint({
        contractAddress: prep.contract_address,
        chainId: prep.chain_id,
        expectedSigner: prep.expected_signer,
        creator: prep.mint.creator,
        workId: prep.mint.work_id,
        tokenUri: prep.mint.token_uri,
      });
    } catch (e) {
      const reason =
        e instanceof WalletError
          ? e.code === "wrong_account"
            ? "other"
            : e.code === "no_wallet"
              ? "wallet_disconnected"
              : e.code
          : "other";
      let abortFailedMsg = "";
      try {
        await api(`/api/curation/dishes/${id}/publish/abort`, {
          method: "POST",
          body: { reason, detail: e.message },
        });
      } catch (abortErr) {
        abortFailedMsg = abortErr?.message || "Permintaan pembatalan ke server gagal.";
      }
      await load().catch(() => { });
      if (abortFailedMsg) {
        setErr(
          `Transaksi wallet gagal/dibatalkan (${e.message}), tetapi pembatalan status ke server gagal (${abortFailedMsg}). ` +
          `Status karya masih tertahan di 'publishing' dan perlu dibatalkan manual.`
        );
        setPub(null);
        watch();
        return;
      }
      const phase = e?.code === "insufficient_funds" ? "insufficient_funds" : "aborted";
      setPub({ phase, message: e.message, code: e?.code });
      return;
    }

    setPub({ phase: "confirming", message: "Transaksi terkirim. Menunggu konfirmasi jaringan…", txHash });
    await waitForReceipt(txHash).catch(() => null);
    try {
      let r;
      try {
        r = await api(`/api/curation/dishes/${id}/publish/submit-tx`, {
          method: "POST",
          body: { tx_hash: txHash },
        });
      } catch (firstSubmitErr) {
        // Coba ulang sekali setelah jeda singkat bila terjadi timeout jaringan / propagasi RPC
        await new Promise((resolve) => setTimeout(resolve, 2500));
        r = await api(`/api/curation/dishes/${id}/publish/submit-tx`, {
          method: "POST",
          body: { tx_hash: txHash },
        }).catch(() => {
          throw firstSubmitErr;
        });
      }
      setD(r.dish);
      if (r.dish_status === "publishing") {
        setPub({
          phase: "confirming",
          message: "Transaksi belum terkonfirmasi. Memeriksa berkala…",
          txHash,
        });
        watch();
      } else {
        setPub({
          phase: r.dish_status,
          message:
            r.dish_status === "published"
              ? "Transaksi terkonfirmasi di jaringan. Membuka permintaan Import NFT ke MetaMask…"
              : r.detail || "Penerbitan gagal.",
          txHash,
        });
        if (r.dish_status === "published" && r.dish?.asset?.token_id != null) {
          await watchAssetInWallet({
            contractAddress: r.dish.asset.contract_address || prep.contract_address,
            tokenId: r.dish.asset.token_id,
          });
        }
      }
    } catch (e) {
      setPub({
        phase: "confirming",
        message: `Transaksi terkirim (${txHash.slice(0, 10)}…) tetapi verifikasi belum berhasil: ${e.message}. Memeriksa berkala…`,
        txHash,
      });
      watch();
    }
  };

  if (err && !d) return <div className="wrap section"><Notice kind="error">{err}</Notice></div>;
  if (!d) return <div className="wrap section"><Loading what="karya" /></div>;
  const primary = d.images.find((i) => i.is_primary) || d.images[0];
  const pred = (k) => [...d.predictions].reverse().find((p) => p.model_kind === k);
  const gemini = pred("gemini"), cnn = pred("cnn"), svm = pred("svm");
  const modelPredictions = gemini
    ? [["Gemini Vision", gemini]]
    : [["CNN lama", cnn], ["SVM lama", svm]].filter(([, prediction]) => prediction);
  const catName = Object.fromEntries((cats?.categories || []).map((c) => [c.slug, c.name]));
  const canReview = ["submitted", "reviewing"].includes(d.status);
  const latestTx = d.transactions[d.transactions.length - 1];

  return (
    <div className="wrap section">
      <p><Link to="/kurator">Kembali ke daftar</Link></p>
      <div className="row">
        <span className="catalog-no">{d.work_id}</span>
        {d.is_demo && <span className="badge demo">DEMO</span>}
        <StatusBadge status={d.status} label={d.status_label} />
      </div>
      <h1 style={{ fontSize: "clamp(1.8rem,4vw,2.8rem)" }}>{d.name}</h1>
      <ProvenanceChain dish={d} />
      <Notice kind="error">{err}</Notice>
      <Notice kind="ok">{ok}</Notice>

      <div className="two" style={{ alignItems: "start" }}>
        <div className="stack">
          <div className="detail-photo">{primary && <AuthedImage src={primary.url} alt={`Foto ${d.name}`} />}</div>
          <section className="panel">
            <h2>Hasil AI</h2>
            {!modelPredictions.length && (
              <p className="muted" data-testid="no-ai">Belum ada hasil Gemini Vision.</p>
            )}
            {modelPredictions.map(([n, p]) => (
              <div className="pred" key={n}>
                <div>
                  <strong>{n}</strong>
                  {p.service_mode === "mock" && <span className="badge demo" style={{ marginLeft: ".4rem" }}>MOCK</span>}
                  {p.service_mode === "synthetic_test" && <span className="badge demo" style={{ marginLeft: ".4rem" }}>SMOKE TEST</span>}
                  <PredictionResult prediction={p} categories={catName} />
                </div>
                <span>{Math.round((p.confidence || 0) * 100)}%</span>
              </div>
            ))}
            <p className="small muted">Saran AI tidak mengikat. Kategori final ditentukan manusia.</p>
            <label htmlFor="kc">Kategori final</label>
            <select id="kc" value={d.category?.slug || ""} disabled={!canReview || busy === "cat"} onChange={(e) => correct(e.target.value)}>
              <option value="" disabled>Pilih</option>
              {(cats?.categories || []).map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
            </select>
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
            <ul className="plain">
              {d.facts.map((f) => (
                <li key={f.id}>
                  <strong>{f.kind}</strong>: {f.text}
                  <div className="small muted">Sumber: {f.source || <strong style={{ color: "var(--sambal)" }}>belum dicantumkan</strong>}</div>
                </li>
              ))}
            </ul>
            <h3 style={{ marginTop: "1rem" }}>Cerita{d.story_ai_assisted && " (dibantu AI)"}</h3>
            <div className="story">{d.story || <span className="muted">Belum ada cerita.</span>}</div>
            {d.stories.length > 0 && <p className="small muted">{d.stories.length} versi draf AI tersimpan lengkap dengan prompt dan versi model.</p>}
          </section>

          {canReview && (
            <section className="panel" aria-labelledby="h-keputusan">
              <h2 id="h-keputusan">Keputusan kurasi</h2>
              {d.status === "submitted" && <button className="btn" disabled={!!busy} onClick={() => act("start", "start-review")}>Mulai tinjau</button>}
              {d.status === "reviewing" && (
                <>
                  <div className="field">
                    <label htmlFor="note">Catatan untuk kreator</label>
                    <textarea id="note" value={note} onChange={(e) => setNote(e.target.value)} />
                    <div className="hint">Wajib untuk revisi dan penolakan.</div>
                  </div>
                  <div className="row">
                    <button className="btn kunyit" disabled={!!busy} onClick={() => act("approve", "approve", { note })}>Setujui</button>
                    <button className="btn ghost" disabled={!!busy} onClick={() => act("rev", "request-revision", { note })}>Minta revisi</button>
                    <button className="btn danger" disabled={!!busy} onClick={() => act("rej", "reject", { note })}>Tolak</button>
                  </div>
                </>
              )}
            </section>
          )}
          {d.curator_note && <Notice>Catatan kurator: {d.curator_note}</Notice>}

          {["approved", "publishing", "failed", "published"].includes(d.status) && (
            <section className="panel" aria-labelledby="h-terbit" data-testid="publish-panel">
              <h2 id="h-terbit">Penerbitan token</h2>

              {/* Status Otorisasi Wallet Kurator */}
              {isConnected && (
                <div style={{ background: "var(--paper)", padding: "0.6rem 0.8rem", borderRadius: "6px", marginBottom: "0.8rem", fontSize: "0.85rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span>Wallet Aktif: <strong className="mono">{short(address)}</strong></span>
                    {isCurator ? (
                      <span className="badge approved" style={{ fontSize: "0.75rem" }}>✓ CURATOR_ROLE</span>
                    ) : (
                      <span className="badge failed" style={{ fontSize: "0.75rem" }}>Bukan Kurator On-Chain</span>
                    )}
                  </div>
                  {isWrongNetwork && (
                    <div style={{ marginTop: "0.4rem", color: "var(--sambal)" }}>
                      Perhatian: Wallet berada di jaringan yang salah.{" "}
                      <button className="btn sm ghost" onClick={() => switchNetwork(expectedChainId)} style={{ padding: "0.1rem 0.4rem" }}>
                        Pindah ke #{expectedChainId}
                      </button>
                    </div>
                  )}
                </div>
              )}

              {d.status === "approved" && (
                <>
                  <p>
                    Foto dan metadata akan disimpan ke IPFS. Wallet kurator menandatangani transaksi, sedangkan token ERC-721 diterbitkan ke alamat wallet kreator yang sudah diverifikasi. Status menjadi “Diterbitkan” setelah jaringan mengonfirmasi.
                  </p>
                  {(!isConnected || !isExpectedRoleWallet("curator", address)) && (
                    <Notice kind="warn">
                      Penerbitan NFT wajib menggunakan MetaMask akun Kurator (<span className="mono">{ROLE_WALLETS.curator}</span>).
                      {isConnected ? (
                        <> Saat ini terhubung ke <span className="mono">{address}</span>.</>
                      ) : (
                        <> Saat ini MetaMask belum terhubung.</>
                      )}
                    </Notice>
                  )}
                  <button
                    className="btn kunyit"
                    onClick={publish}
                    disabled={
                      !isConnected ||
                      !isExpectedRoleWallet("curator", address) ||
                      (!!pub && !["aborted", "failed", "insufficient_funds"].includes(pub.phase))
                    }
                  >
                    Terbitkan sebagai token
                  </button>
                </>
              )}

              {d.status === "failed" && (
                <>
                  <Notice kind="error">
                    Penerbitan gagal dan tidak ada token yang diterbitkan: {d.transactions[d.transactions.length - 1]?.error || "transaksi tidak berhasil"}.
                  </Notice>
                  <button className="btn" onClick={() => act("retry", "publish/retry")}>
                    Kembalikan ke Disetujui untuk coba lagi
                  </button>
                </>
              )}

              {d.status === "published" && d.asset && (
                <>
                  <Notice kind="ok">
                    Token #{d.asset.token_id} diterbitkan dan terkonfirmasi ke wallet kreator. Untuk menambahkannya di MetaMask, pemilik wallet perlu membuka halaman verifikasi dari browser yang terhubung ke wallet tersebut.
                  </Notice>
                  <div className="row" style={{ marginTop: "0.5rem", flexWrap: "wrap", gap: "0.5rem" }}>
                    <Link className="btn" to={`/verifikasi/${d.work_id}`}>
                      Buka halaman verifikasi
                    </Link>
                    {d.asset.mint_tx_hash && getExplorerTxUrl(d.asset.chain_id, d.asset.mint_tx_hash) && (
                      <a
                        className="btn ghost"
                        href={getExplorerTxUrl(d.asset.chain_id, d.asset.mint_tx_hash)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Lihat di Etherscan ↗
                      </a>
                    )}
                  </div>
                </>
              )}

              {pub && d.status !== "published" && (
                <Notice
                  kind={
                    pub.phase === "insufficient_funds" || pub.phase === "failed"
                      ? "error"
                      : pub.phase === "aborted"
                        ? "warn"
                        : pub.phase === "published"
                          ? "ok"
                          : ""
                  }
                  data-testid="publish-msg"
                >
                  {pub.message}
                  {pub.code === "insufficient_funds" && (
                    <div style={{ marginTop: "0.5rem" }}>
                      <a
                        href="https://sepoliafaucet.com"
                        target="_blank"
                        rel="noreferrer"
                        className="btn sm ghost"
                        style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem" }}
                      >
                        Buka Sepolia Faucet ↗
                      </a>
                    </div>
                  )}
                  {pub.txHash && (
                    <div className="mono small" style={{ marginTop: "0.3rem" }}>
                      Tx Hash: {pub.txHash}
                      {getExplorerTxUrl(chainId, pub.txHash) && (
                        <span> · <a href={getExplorerTxUrl(chainId, pub.txHash)} target="_blank" rel="noreferrer">Etherscan ↗</a></span>
                      )}
                    </div>
                  )}
                  {pub.state === "not_found" && (pub.chainId === 31337 || latestTx?.chain_id === 31337) && (
                    <div style={{ marginTop: "0.7rem" }}>
                      <p className="small">Pemulihan hanya untuk Hardhat lokal. Backend akan memastikan hash tidak ditemukan dan ID karya belum terbit pada kontrak sebelum status dapat dicoba ulang.</p>
                      <button className="btn sm ghost" disabled={!!busy} onClick={recoverNotFound}>
                        Pulihkan transaksi lokal yang tidak ditemukan
                      </button>
                    </div>
                  )}
                  {d.status === "publishing" && (!latestTx || !latestTx.tx_hash) && (
                    <div style={{ marginTop: "0.7rem" }}>
                      <button className="btn sm ghost" disabled={!!busy} onClick={recoverPrepared}>
                        Batalkan persiapan yang terhenti
                      </button>
                    </div>
                  )}
                </Notice>
              )}

              {d.status === "publishing" && !pub && (
                <div className="stack">
                  <Notice>
                    {latestTx?.status === "prepared" && !latestTx.tx_hash
                      ? "Persiapan ditemukan, tetapi belum ada hash transaksi dari MetaMask."
                      : "Penerbitan sedang berlangsung. Periksa kembali status receipt di jaringan."}
                  </Notice>
                  {latestTx?.status === "prepared" && !latestTx.tx_hash ? (
                    <button className="btn ghost sm" disabled={!!busy} onClick={recoverPrepared}>
                      Batalkan persiapan yang terhenti
                    </button>
                  ) : (
                    <button className="btn ghost sm" onClick={watch}>Periksa status sekarang</button>
                  )}
                </div>
              )}

              {d.transactions.length > 0 && (
                <details style={{ marginTop: "0.8rem" }}>
                  <summary>Riwayat transaksi ({d.transactions.length})</summary>
                  <ul className="plain">
                    {d.transactions.map((t) => (
                      <li key={t.id} className="small">
                        #{t.id} {t.status}
                        {t.tx_hash && (
                          <>
                            {" · "}
                            <span className="mono">{t.tx_hash}</span>
                            {getExplorerTxUrl(t.chain_id, t.tx_hash) && (
                              <span> (<a href={getExplorerTxUrl(t.chain_id, t.tx_hash)} target="_blank" rel="noreferrer">Etherscan ↗</a>)</span>
                            )}
                          </>
                        )}
                        {t.error && <> · {t.error}</>}
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </section>
          )}

          {d.reviews.length > 0 && (
            <section className="panel">
              <h2>Riwayat kurasi</h2>
              <ul className="plain">
                {[...d.reviews].reverse().map((r) => (
                  <li key={r.id} className="small">
                    <strong>{ACTION[r.action] || r.action}</strong> oleh {r.reviewer}
                    {r.note && <>: {r.note}</>}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
