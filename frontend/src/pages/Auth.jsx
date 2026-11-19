import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { Notice } from "../components";

function after(user, from, nav) {
  if (from) return nav(from, { replace: true });
  nav(user.role === "curator" ? "/kurator" : user.role === "creator" ? "/kreator" : "/galeri", { replace: true });
}

export function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const from = useLocation().state?.from;
  const [f, setF] = useState({ email: "", password: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr("");
    try { after(await login(f.email, f.password), from, nav); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <form className="wrap auth-box panel" onSubmit={submit}>
      <h1 style={{ fontSize: "2rem" }}>Masuk</h1>
      <Notice kind="error">{err}</Notice>
      <div className="field"><label htmlFor="email">Email</label><input id="email" type="email" autoComplete="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
      <div className="field"><label htmlFor="pw">Kata sandi</label><input id="pw" type="password" autoComplete="current-password" required value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></div>
      <button className="btn" disabled={busy}>Masuk</button>
      <p className="small" style={{ marginTop: "1rem" }}>Belum punya akun? <Link to="/daftar">Daftar sebagai kreator atau pengunjung</Link>. Akun kurator dibuat oleh admin.</p>
    </form>
  );
}

export function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ display_name: "", email: "", password: "", role: "creator" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr("");
    try { after(await register(f), null, nav); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <form className="wrap auth-box panel" onSubmit={submit}>
      <h1 style={{ fontSize: "2rem" }}>Daftar</h1>
      <Notice kind="error">{err}</Notice>
      <div className="field"><label htmlFor="dn">Nama tampilan</label><input id="dn" type="text" required minLength={2} value={f.display_name} onChange={(e) => setF({ ...f, display_name: e.target.value })} /></div>
      <div className="field"><label htmlFor="em">Email</label><input id="em" type="email" autoComplete="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
      <div className="field"><label htmlFor="pw2">Kata sandi</label><input id="pw2" type="password" autoComplete="new-password" required minLength={8} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /><div className="hint">Minimal 8 karakter.</div></div>
      <div className="field"><label htmlFor="role">Peran</label>
        <select id="role" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}>
          <option value="creator">Kreator (mengajukan karya)</option>
          <option value="visitor">Pengunjung (menjelajah dan memverifikasi)</option>
        </select></div>
      <button className="btn" disabled={busy}>Buat akun</button>
    </form>
  );
}
