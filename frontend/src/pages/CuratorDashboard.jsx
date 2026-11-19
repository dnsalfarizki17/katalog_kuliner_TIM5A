import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { AuthedImage, Loading, Notice, StatusBadge } from "../components";
import WalletPanel from "../WalletPanel";

const FILTERS = [["", "Semua"], ["submitted", "Diajukan"], ["reviewing", "Ditinjau"], ["approved", "Siap terbit"], ["publishing", "Sedang terbit"], ["published", "Diterbitkan"], ["failed", "Gagal"], ["revision", "Revisi"], ["rejected", "Ditolak"]];

export default function CuratorDashboard() {
  const [rows, setRows] = useState(null);
  const [status, setStatus] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => { setRows(null); api(`/api/curation/queue${status ? `?status=${status}` : ""}`).then(setRows).catch((e) => setErr(e.message)); }, [status]);
  return (
    <div className="wrap section">
      <h1 style={{ fontSize: "clamp(2rem,5vw,3rem)" }}>Dashboard kurator</h1>
      <WalletPanel purpose="Wallet kurator menandatangani transaksi penerbitan. Hubungkan dan verifikasi akun yang memiliki peran kurator pada kontrak." />
      <h2 style={{ marginTop: "2rem" }}>Daftar pengajuan</h2>
      <div className="filters" role="group" aria-label="Filter status">
        {FILTERS.map(([v, l]) => <button key={v} className="chip" aria-pressed={status === v} onClick={() => setStatus(v)}>{l}</button>)}
      </div>
      <Notice kind="error">{err}</Notice>
      {!rows && !err && <Loading what="antrean" />}
      {rows && rows.length === 0 && <p className="muted" data-testid="empty-queue">Tidak ada pengajuan pada filter ini.</p>}
      {rows && rows.length > 0 && (
        <table className="tbl">
          <thead><tr><th>Foto</th><th>Karya</th><th>Kategori</th><th>Status</th></tr></thead>
          <tbody>{rows.map((d) => (
            <tr key={d.id} data-testid="queue-row">
              <td>{d.image_url ? <AuthedImage className="thumb" src={d.image_url} alt={`Foto ${d.name}`} /> : <div className="thumb" />}</td>
              <td><span className="catalog-no">{d.work_id}</span> {d.is_demo && <span className="badge demo">DEMO</span>}<br /><Link to={`/kurator/karya/${d.id}`}>{d.name}</Link></td>
              <td>{d.category?.name || "-"}</td>
              <td><StatusBadge status={d.status} label={d.status_label} /></td>
            </tr>))}</tbody>
        </table>
      )}
    </div>
  );
}
