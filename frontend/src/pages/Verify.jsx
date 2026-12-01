import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api";
import { Loading, Notice } from "../components";
import { watchAssetInWallet } from "../wallet";
import { useWallet } from "../WalletContext";

function Row({ k, children }) { return children ? (<><dt>{k}</dt><dd>{children}</dd></>) : null; }

export default function Verify() {
  const { workId } = useParams();
  const [v, setV] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [watchNotice, setWatchNotice] = useState("");
  const { address, chainId, isConnected } = useWallet();
  const load = (checkIpfs = false) => {
    setBusy(true);
    return api(`/api/verify/${workId}${checkIpfs ? "?check_ipfs=true" : ""}`, { auth: false }).then(setV).catch((e) => setErr(e.status === 404 ? "Karya tidak ditemukan." : e.message)).finally(() => setBusy(false));
  };
  useEffect(() => { setV(null); setErr(""); load(); /* eslint-disable-next-line */ }, [workId]);
  if (err) return <div className="wrap section"><Notice kind="error">{err}</Notice></div>;
  if (!v) return <div className="wrap section"><Loading what="data verifikasi" /></div>;
  const a = v.asset, on = v.onchain;
  const canWatchAsset = Boolean(
    isConnected &&
    address &&
    Number(chainId) === Number(a?.chain_id) &&
    on?.ok &&
    address.toLowerCase() === on.owner?.toLowerCase()
  );
  const addAsset = async () => {
    setWatchNotice("");
    const recognized = await watchAssetInWallet({ contractAddress: a.contract_address, tokenId: a.token_id });
    setWatchNotice(
      recognized
        ? "Permintaan diterima MetaMask. Ikuti prompt wallet; tampilan aset bergantung pada dukungan MetaMask."
        : "MetaMask tidak dapat menambahkan NFT otomatis. Di wallet pemilik, buka tab NFT > Impor NFT, lalu salin alamat kontrak dan Token ID dari data verifikasi di halaman ini."
    );
  };
  return (
    <div className="wrap section" style={{ maxWidth: 860 }}>
      <h1 style={{ fontSize: "clamp(2rem,5vw,3rem)" }}>Verifikasi aset digital</h1>
      <p><Link to={`/karya/${v.work_id}`}>{v.name}</Link> ({v.work_id}){v.is_demo && <span className="badge demo" style={{ marginLeft: ".5rem" }}>DEMO</span>}</p>
      {!v.published ? (
        <Notice kind="warn" data-testid="not-published">{v.message}</Notice>
      ) : (
        <>
          <Notice kind="ok">Transaksi penerbitan terkonfirmasi pada jaringan {a.chain_id}. Data di bawah berasal dari database katalog dan pembacaan langsung kontrak.</Notice>
          {on && !on.ok && <Notice kind="error">Pembacaan langsung dari blockchain gagal: {on.error || on.warning}. Data on-chain di bawah mungkin tidak terkini.</Notice>}
          {on?.ok && on.warning && <Notice kind="error">{on.warning}</Notice>}
          <dl className="facts panel" data-testid="verify-fields">
            <Row k="ID karya">{v.work_id}</Row>
            <Row k="Nama karya">{v.name}</Row>
            <Row k="Token ID">{String(a.token_id)}</Row>
            <Row k="Pemilik token saat ini">{on?.ok ? <span className="mono">{on.owner}</span> : "tidak dapat dibaca saat ini"}</Row>
            <Row k="Alamat kreator"><span className="mono">{a.creator_address}</span></Row>
            <Row k="Alamat Smart Contract"><span className="mono">{a.contract_address}</span></Row>
            <Row k="CID metadata IPFS"><span className="mono">{a.metadata_cid}</span></Row>
            <Row k="CID foto IPFS"><span className="mono">{a.image_cid}</span></Row>
            <Row k="Token URI"><span className="mono">{on?.ok ? on.token_uri : a.token_uri}</span></Row>
            <Row k="Chain ID">{String(a.chain_id)}</Row>
            <Row k="Status transaksi">Berhasil (terkonfirmasi di blok {a.block_number})</Row>
            <Row k="Transaction hash"><span className="mono">{a.mint_tx_hash}</span></Row>
            <Row k="GasUsed">{String(a.gas_used)}</Row>
            <Row k="Penerbit (kurator)"><span className="mono">{a.curator_address}</span></Row>
            <Row k="Tautan penjelajah blok">{a.explorer_tx_url ? <a href={a.explorer_tx_url} target="_blank" rel="noreferrer">Lihat transaksi</a> : <span className="muted">Penjelajah belum dikonfigurasi untuk jaringan ini (jaringan lokal tidak memilikinya).</span>}</Row>
          </dl>
          {canWatchAsset && a?.contract_address && a?.token_id && (
            <div style={{ margin: "-0.5rem 0 1rem" }}>
              <button
                type="button"
                className="btn sm ghost"
                onClick={addAsset}
                style={{ display: "inline-flex", alignItems: "center", gap: "0.45rem" }}
              >
                🦊 Pantau Token #{a.token_id} di MetaMask
              </button>
              {watchNotice && <p className="small muted" role="status">{watchNotice}</p>}
            </div>
          )}
          <div className="panel stack">
            <h2>Ketersediaan berkas IPFS</h2>
            {v.ipfs_provider?.dev_only && <Notice kind="warn">{v.ipfs_provider.warning}</Notice>}
            <p className="muted">CID tidak menjamin berkas selalu tersedia. Pemeriksaan ini mengambil metadata dan foto dari CID masing-masing dan membandingkannya dengan yang tercatat saat penerbitan.</p>
            <button className="btn" disabled={busy} onClick={() => load(true)}>Periksa berkas IPFS</button>
            {v.ipfs && (
              <div className="stack" data-testid="ipfs-result">
                <Notice kind={v.ipfs.overall === "ok" ? "ok" : "error"}>
                  {v.ipfs.overall === "ok" && "Metadata dan foto dapat diakses dan sama dengan yang tercatat saat penerbitan."}
                  {v.ipfs.overall === "changed" && "Ada berkas yang isinya tidak sama dengan yang tercatat saat penerbitan."}
                  {v.ipfs.overall === "unreachable" && "Ada berkas yang tidak dapat diakses lewat CID-nya."}
                  {v.ipfs.overall === "unknown" && "Status berkas tidak dapat dipastikan."}
                </Notice>
                <ul className="small">
                  {[["Metadata", v.ipfs.metadata], ["Foto", v.ipfs.image]].map(([label, o]) => (
                    <li key={label}>
                      {label}: {o.state === "ok" ? "sama dengan yang tercatat" : o.state === "changed" ? (o.warning || "isi berubah") : o.state === "unreachable" ? `tidak dapat diakses (${o.error})` : (o.error || "tidak diketahui")}
                      {" · "}
                      {o.pinned === true ? "dipin pada penyedia" : o.pinned === false ? "tidak dipin pada penyedia" : "status pin tidak diketahui"}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </>
      )}
      <p className="small muted">Token mencatat kepemilikan edisi digital dan rujukan metadata. Token tidak otomatis membuktikan hak cipta atau keaslian seluruh isi.</p>
    </div>
  );
}
