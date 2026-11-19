import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./auth";
import { Footer, Header, Loading } from "./components";
import Landing from "./pages/Landing";
import Gallery from "./pages/Gallery";
import DishDetail from "./pages/DishDetail";
import Verify from "./pages/Verify";
import { Login, Register } from "./pages/Auth";
import CreatorDashboard from "./pages/CreatorDashboard";
import DishEditor from "./pages/DishEditor";
import CuratorDashboard from "./pages/CuratorDashboard";
import CuratorReview from "./pages/CuratorReview";

// Pembatasan halaman hanya kenyamanan UI; otorisasi sebenarnya ditegakkan di backend.
function RequireRole({ role, children }) {
  const { user, ready } = useAuth();
  const loc = useLocation();
  if (!ready) return <div className="wrap section"><Loading what="sesi" /></div>;
  if (!user) return <Navigate to="/masuk" state={{ from: loc.pathname }} replace />;
  if (user.role !== role) return <div className="wrap section"><div className="notice error" role="alert">Halaman ini hanya untuk peran {role === "creator" ? "kreator" : "kurator"}.</div></div>;
  return children;
}

export default function App() {
  return (
    <>
      <a href="#utama" className="visually-hidden">Lompat ke konten</a>
      <Header />
      <main id="utama">
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/galeri" element={<Gallery />} />
          <Route path="/karya/:workId" element={<DishDetail />} />
          <Route path="/verifikasi/:workId" element={<Verify />} />
          <Route path="/masuk" element={<Login />} />
          <Route path="/daftar" element={<Register />} />
          <Route path="/kreator" element={<RequireRole role="creator"><CreatorDashboard /></RequireRole>} />
          <Route path="/kreator/karya/baru" element={<RequireRole role="creator"><DishEditor /></RequireRole>} />
          <Route path="/kreator/karya/:id" element={<RequireRole role="creator"><DishEditor /></RequireRole>} />
          <Route path="/kurator" element={<RequireRole role="curator"><CuratorDashboard /></RequireRole>} />
          <Route path="/kurator/karya/:id" element={<RequireRole role="curator"><CuratorReview /></RequireRole>} />
          <Route path="*" element={<div className="wrap section"><h1>Halaman tidak ditemukan</h1><p>Periksa alamat atau kembali ke galeri.</p></div>} />
        </Routes>
      </main>
      <Footer />
    </>
  );
}
