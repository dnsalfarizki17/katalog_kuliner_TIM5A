import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { AuthedImage, Loading, Notice, StatusBadge } from "../components";
import WalletPanel from "../WalletPanel";

export default function CreatorDashboard() {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api("/api/me/dishes").then(setRows).catch((e) => setErr(e.message)); }, []);
  return (
    <div className="wrap section">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h1 style={{ fontSize: "clamp(2rem,5vw,3rem)" }}>Dashboard kreator</h1>
        <Link className="btn kunyit" to="/kreator/karya/baru">Ajukan hidangan baru</Link>
      </div>
      <WalletPanel purpose="Token karya Anda akan diterbitkan ke alamat wallet ini. Verifikasi wallet diperlukan sebelum mengajukan karya." />
      <h2 style={{ marginTop: "2rem" }}>Riwayat pengajuan</h2>
      <Notice kind="error">{err}</Notice>
      {!rows && !err && <Loading what="riwayat" />}
      {rows && rows.length === 0 && <p className="muted" data-testid="empty-mine">Belum ada pengajuan. Mulai dengan mengajukan hidangan pertama Anda.</p>}
      {rows && rows.length > 0 && (
        <table className="tbl">
          <thead><tr><th>Foto</th><th>Karya</th><th>Status</th><th>Catatan kurator</th></tr></thead>
          <tbody>
            {rows.map((d) => (
              <tr key={d.id} data-testid="mine-row">
                <td>{d.image_url ? <AuthedImage className="thumb" src={d.image_url} alt={`Foto ${d.name}`} /> : <div className="thumb" />}</td>
                <td><span className="catalog-no">{d.work_id}</span><br /><Link to={`/kreator/karya/${d.id}`}>{d.name}</Link></td>
                <td>
                  <StatusBadge
                    status={d.status}
                    label={
                      d.status === "publishing"
                        ? "Proses minting (belum terbit)"
                        : d.status === "approved"
                          ? "Disetujui (belum diterbitkan)"
                          : d.status_label
                    }
                  />
                </td>
                <td>{d.curator_note || <span className="muted">-</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
