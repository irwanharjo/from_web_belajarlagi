// =========================================================
// Halaman E-Tiket — ambil data tiket dari parameter URL
// (dikirim dari index.html setelah pendaftaran berhasil),
// lalu tampilkan kartu e-tiket beserta gambar QR code-nya.
// =========================================================

// QR code dibuat lewat API gratis api.qrserver.com, tanpa API key.
const UKURAN_QR = 220;
const URL_API_QR = "https://api.qrserver.com/v1/create-qr-code/";

const params = new URLSearchParams(window.location.search);
const kodeTiket = params.get("kode");
const namaPendaftar = params.get("nama");
const jumlahTiket = params.get("jumlah");

const ticketCard = document.getElementById("ticket-card");
const notFoundEl = document.getElementById("ticket-not-found");

const dataLengkap = Boolean(kodeTiket && namaPendaftar && jumlahTiket);

if (!dataLengkap) {
  // Halaman dibuka langsung tanpa data (mis. dari bookmark lama) -> tampilkan pesan, bukan e-tiket kosong
  ticketCard.style.display = "none";
} else {
  notFoundEl.style.display = "none";

  document.getElementById("tiket-nama").textContent = namaPendaftar;
  document.getElementById("tiket-jumlah").textContent = `${jumlahTiket} tiket`;
  document.getElementById("tiket-kode").textContent = kodeTiket;

  const urlGambarQr =
    `${URL_API_QR}?size=${UKURAN_QR}x${UKURAN_QR}` +
    `&data=${encodeURIComponent(kodeTiket)}`;
  document.getElementById("tiket-qr-img").src = urlGambarQr;
}
