// Klien REST. Token JWT disimpan di localStorage (risiko XSS dicatat di dokumentasi; masa berlaku token dibatasi di backend).
const KEY = "kkl_token";
export const getToken = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
export const setToken = (t) => { try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY); } catch { /* storage tidak tersedia */ } };

export class ApiError extends Error {
  constructor(status, detail) {
    const msg = typeof detail === "string" ? detail : detail?.message || (Array.isArray(detail) ? detail.map((d) => d.msg).join("; ") : "Terjadi kesalahan.");
    super(msg);
    this.status = status;
    this.detail = detail;
    this.code = detail?.code;
    this.errors = detail?.errors;
  }
}

export async function api(path, { method = "GET", body, form, auth = true } = {}) {
  const headers = {};
  const t = getToken();
  if (auth && t) headers.Authorization = `Bearer ${t}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  let res;
  try { res = await fetch(path, { method, headers, body: payload }); }
  catch { throw new ApiError(0, "Server tidak dapat dihubungi. Periksa koneksi lalu coba lagi."); }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, data.detail ?? "Terjadi kesalahan.");
  return data;
}

// Gambar draf memerlukan Authorization, sehingga diambil sebagai blob.
// Jika token di browser sudah kedaluwarsa/tidak valid pada gambar publik, coba ulang tanpa Authorization.
export async function fetchImageBlobUrl(url) {
  const t = getToken();
  let res = await fetch(url, {
    headers: t ? { Authorization: `Bearer ${t}` } : {},
    cache: "no-store",
  });
  if (!res.ok && t) {
    res = await fetch(url, { cache: "no-store" });
  }
  if (!res.ok) throw new ApiError(res.status, "Gambar tidak dapat dimuat.");
  return URL.createObjectURL(await res.blob());
}
