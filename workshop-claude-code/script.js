// =========================================================
// Workshop Claude Code — Logika Form Pendaftaran
// Tugas file ini: (1) hitung & tampilkan total harga tiket,
// (2) validasi input, (3) kirim data ke API /api/daftar lalu
//     tampilkan pesan sukses + kode tiket dari server.
// =========================================================

const URL_API_DAFTAR = "/api/daftar";

// ----- Konfigurasi -----
const HARGA_PER_TIKET = 50000; // harga tetap per tiket, dalam Rupiah
const MIN_TIKET = 1;
const MAX_TIKET = 10; // batas wajar agar tidak ada pembelian tiket dalam jumlah tidak masuk akal

// ----- Elemen form & status -----
const form = document.getElementById("registration-form");
const successMessage = document.getElementById("success-message");

const namaInput = document.getElementById("nama");
const emailInput = document.getElementById("email");
const tiketInput = document.getElementById("jumlah-tiket");
const totalHargaEl = document.getElementById("total-harga");

// ----- Elemen untuk menampilkan pesan error per kolom -----
const errorNama = document.getElementById("error-nama");
const errorEmail = document.getElementById("error-email");
const errorTiket = document.getElementById("error-tiket");
const errorSubmit = document.getElementById("error-submit");

const tombolBeliTiket = document.getElementById("btn-beli-tiket");
const kodeTiketEl = document.getElementById("kode-tiket");
const linkLihatTiket = document.getElementById("link-lihat-tiket");

// ----- Fungsi bantu -----

// Ubah angka biasa (mis. 100000) menjadi format Rupiah (mis. "Rp100.000")
function formatRupiah(angka) {
  return "Rp" + angka.toLocaleString("id-ID");
}

// Cek apakah teks email berbentuk wajar (ada "@" dan domain)
function isEmailValid(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

// Tampilkan/sembunyikan pesan error di bawah satu kolom input.
// message kosong ("") berarti kolom tersebut valid.
function setError(input, errorEl, message) {
  input.classList.toggle("invalid", Boolean(message));
  errorEl.textContent = message;
}

// Cek apakah teks jumlah tiket adalah angka bulat wajar (1-10).
// Sengaja menolak huruf, angka minus, angka desimal, dan angka raksasa.
function jumlahTiketValid(teks) {
  const angka = Number(teks);
  return (
    Number.isInteger(angka) && angka >= MIN_TIKET && angka <= MAX_TIKET
  );
}

// ----- Hitung & tampilkan total harga (Jumlah Tiket x Harga) -----
function updateTotalHarga() {
  // Kalau jumlah tiket belum valid (huruf/minus/kosong/terlalu besar),
  // tampilkan Rp0 saja — jangan tampilkan angka aneh seperti total negatif.
  const jumlahTiket = jumlahTiketValid(tiketInput.value)
    ? Number(tiketInput.value)
    : 0;
  const total = jumlahTiket * HARGA_PER_TIKET;
  totalHargaEl.textContent = formatRupiah(total);
}

tiketInput.addEventListener("input", updateTotalHarga);
updateTotalHarga(); // tampilkan total saat halaman pertama dibuka

// ----- Validasi seluruh form sebelum dianggap "Beli Tiket" -----
function validateForm() {
  const pesanErrorNama =
    namaInput.value.trim().length < 3 ? "Nama minimal 3 karakter." : "";

  const pesanErrorEmail = !isEmailValid(emailInput.value.trim())
    ? "Masukkan alamat email yang valid."
    : "";

  const pesanErrorTiket = !jumlahTiketValid(tiketInput.value)
    ? "Jumlah tiket harus berupa angka bulat antara 1 - 10."
    : "";

  setError(namaInput, errorNama, pesanErrorNama);
  setError(emailInput, errorEmail, pesanErrorEmail);
  setError(tiketInput, errorTiket, pesanErrorTiket);

  const semuaValid = !pesanErrorNama && !pesanErrorEmail && !pesanErrorTiket;
  return semuaValid;
}

// ----- Kirim data pendaftaran ke server (API /api/daftar) -----
async function daftarKeServer(nama, email, jumlahTiket) {
  const respon = await fetch(URL_API_DAFTAR, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nama, email, jumlahTiket }),
  });

  const hasil = await respon.json();

  if (!respon.ok || !hasil.sukses) {
    throw new Error(hasil.pesan || "Pendaftaran gagal, silakan coba lagi.");
  }

  return hasil; // berisi { kodeTiket, totalHarga }
}

// ----- Proses submit form: validasi, lalu kirim ke API -----
form.addEventListener("submit", async (event) => {
  event.preventDefault();

  successMessage.classList.remove("show");
  errorSubmit.textContent = "";

  if (!validateForm()) {
    return;
  }

  tombolBeliTiket.disabled = true; // cegah klik dobel selagi menunggu server

  try {
    const namaPendaftar = namaInput.value.trim();
    const jumlahTiket = Number(tiketInput.value);

    const hasil = await daftarKeServer(
      namaPendaftar,
      emailInput.value.trim(),
      jumlahTiket
    );

    kodeTiketEl.textContent = hasil.kodeTiket;

    // Siapkan tautan ke halaman e-tiket, bawa datanya lewat parameter URL
    const paramTiket = new URLSearchParams({
      kode: hasil.kodeTiket,
      nama: namaPendaftar,
      jumlah: jumlahTiket,
    });
    linkLihatTiket.href = `tiket.html?${paramTiket.toString()}`;

    successMessage.classList.add("show");
    form.reset();
    tiketInput.value = 1;
    updateTotalHarga(); // total harga ikut direset ke 1 tiket
  } catch (error) {
    errorSubmit.textContent =
      error.message || "Tidak bisa terhubung ke server. Coba lagi.";
  } finally {
    tombolBeliTiket.disabled = false;
  }
});
