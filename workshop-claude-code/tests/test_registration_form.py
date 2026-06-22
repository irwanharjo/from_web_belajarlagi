"""
Tes otomatis untuk form pendaftaran "Workshop Claude Code".

Cara jalan: tes ini membuka halaman sungguhan di browser (Chrome headless)
lalu mengisi/mengklik form seperti yang dilakukan pengguna asli.

Syarat sebelum menjalankan:
  1. Server backend harus aktif di http://localhost:8000
     (jalankan: python server.py di folder proyek ini)
  2. Library selenium sudah terpasang (pip install selenium)
  3. Google Chrome terpasang di komputer

Catatan: sejak tombol "Beli Tiket" tersambung ke API /api/daftar,
proses submit butuh waktu sepersekian detik untuk menunggu balasan
server. Karena itu beberapa pengecekan di bawah menggunakan
WebDriverWait, bukan langsung dicek detik itu juga.

Cara menjalankan:
  python -m unittest tests/test_registration_form.py -v
"""

import unittest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

URL = "http://localhost:8000"


def buat_browser():
    """Siapkan Chrome headless (tanpa jendela) untuk menjalankan tes."""
    opsi = Options()
    opsi.add_argument("--headless=new")
    opsi.add_argument("--window-size=1280,800")
    return webdriver.Chrome(options=opsi)


class TesFormPendaftaran(unittest.TestCase):
    """Satu skenario = satu metode tes, supaya hasil LULUS/GAGAL jelas per kasus."""

    def setUp(self):
        # Browser baru & halaman segar untuk setiap skenario, agar antar tes tidak saling pengaruh.
        self.browser = buat_browser()
        self.browser.get(URL)

    def tearDown(self):
        self.browser.quit()

    def isi_form(self, nama=None, email=None, jumlah_tiket=None):
        """Helper kecil: isi kolom form yang nilainya diberikan saja."""
        if nama is not None:
            kolom_nama = self.browser.find_element(By.ID, "nama")
            kolom_nama.clear()
            kolom_nama.send_keys(nama)

        if email is not None:
            kolom_email = self.browser.find_element(By.ID, "email")
            kolom_email.clear()
            kolom_email.send_keys(email)

        if jumlah_tiket is not None:
            kolom_tiket = self.browser.find_element(By.ID, "jumlah-tiket")
            kolom_tiket.clear()
            kolom_tiket.send_keys(str(jumlah_tiket))

    def klik_beli_tiket(self):
        self.browser.find_element(
            By.CSS_SELECTOR, "#registration-form button[type='submit']"
        ).click()

    def teks_pesan_sukses_tampil(self):
        elemen = self.browser.find_element(By.ID, "success-message")
        return "show" in elemen.get_attribute("class")

    def tunggu_pesan_sukses_muncul(self, batas_waktu=5):
        """Tunggu sampai server membalas dan pesan sukses tampil di layar."""
        WebDriverWait(self.browser, batas_waktu).until(
            lambda browser: self.teks_pesan_sukses_tampil()
        )

    # ---------- Skenario 1: Nama/Email kosong saat "Beli Tiket" diklik ----------
    def test_nama_dan_email_kosong_munculkan_peringatan(self):
        # Sengaja tidak mengisi Nama & Email, jumlah tiket dibiarkan default (1)
        self.klik_beli_tiket()

        error_nama = self.browser.find_element(By.ID, "error-nama").text
        error_email = self.browser.find_element(By.ID, "error-email").text

        self.assertNotEqual(error_nama, "", "Pesan error Nama harus muncul saat kosong")
        self.assertNotEqual(error_email, "", "Pesan error Email harus muncul saat kosong")
        self.assertFalse(
            self.teks_pesan_sukses_tampil(),
            "Pesan sukses TIDAK boleh muncul karena data belum valid",
        )

    # ---------- Skenario 2: Jumlah Tiket = 2 -> Total harga Rp100.000 ----------
    def test_total_harga_dua_tiket_seratus_ribu(self):
        self.isi_form(jumlah_tiket=2)

        total_harga = self.browser.find_element(By.ID, "total-harga").text
        self.assertEqual(total_harga, "Rp100.000")

    # ---------- Skenario 3: Format email salah -> pesan error jelas ----------
    def test_format_email_salah_munculkan_pesan_error(self):
        self.isi_form(nama="Budi Santoso", email="abc", jumlah_tiket=1)
        self.klik_beli_tiket()

        error_email = self.browser.find_element(By.ID, "error-email").text
        self.assertEqual(error_email, "Masukkan alamat email yang valid.")
        self.assertFalse(
            self.teks_pesan_sukses_tampil(),
            "Pesan sukses TIDAK boleh muncul karena email tidak valid",
        )

    # ---------- Skenario 4: Semua data benar -> konfirmasi berhasil ----------
    def test_data_lengkap_dan_benar_munculkan_konfirmasi_sukses(self):
        self.isi_form(nama="Budi Santoso", email="budi@email.com", jumlah_tiket=3)
        self.klik_beli_tiket()

        # Beri waktu untuk server membalas lewat API /api/daftar
        self.tunggu_pesan_sukses_muncul()

        kode_tiket = self.browser.find_element(By.ID, "kode-tiket").text
        self.assertTrue(
            kode_tiket.startswith("WCC-"),
            "Server harus mengembalikan kode tiket unik (format WCC-XXXX)",
        )

    # ---------- Skenario: klik "Lihat E-Tiket Saya" -> halaman e-tiket sesuai data ----------
    def test_halaman_e_tiket_menampilkan_data_dan_qr_yang_benar(self):
        self.isi_form(nama="Citra Wulandari", email="citra@email.com", jumlah_tiket=2)
        self.klik_beli_tiket()
        self.tunggu_pesan_sukses_muncul()

        kode_tiket_di_form = self.browser.find_element(By.ID, "kode-tiket").text

        link_tiket = self.browser.find_element(By.ID, "link-lihat-tiket")
        self.browser.get(link_tiket.get_attribute("href"))

        # Data di kartu e-tiket harus sama dengan yang baru saja didaftarkan
        self.assertEqual(
            self.browser.find_element(By.ID, "tiket-nama").text, "Citra Wulandari"
        )
        self.assertEqual(
            self.browser.find_element(By.ID, "tiket-jumlah").text, "2 tiket"
        )
        self.assertEqual(
            self.browser.find_element(By.ID, "tiket-kode").text, kode_tiket_di_form
        )

        # Gambar QR harus mengarah ke api.qrserver.com dan membawa kode tiket yang sama
        src_gambar_qr = self.browser.find_element(By.ID, "tiket-qr-img").get_attribute(
            "src"
        )
        self.assertIn("api.qrserver.com", src_gambar_qr)
        self.assertIn(kode_tiket_di_form, src_gambar_qr)

    # ---------- Skenario 5 (iseng): Jumlah Tiket diisi angka MINUS ----------
    def test_jumlah_tiket_minus_ditolak_dengan_pesan_ramah(self):
        self.isi_form(nama="Budi Santoso", email="budi@email.com", jumlah_tiket=-5)

        # Total harga tidak boleh ikut jadi minus/aneh, harus tampil Rp0
        total_harga = self.browser.find_element(By.ID, "total-harga").text
        self.assertEqual(total_harga, "Rp0")

        self.klik_beli_tiket()
        error_tiket = self.browser.find_element(By.ID, "error-tiket").text
        self.assertNotEqual(error_tiket, "", "Harus ada pesan error untuk angka minus")
        self.assertFalse(
            self.teks_pesan_sukses_tampil(),
            "Pesan sukses TIDAK boleh muncul untuk jumlah tiket minus",
        )

    # ---------- Skenario 6 (iseng): Jumlah Tiket diisi HURUF ----------
    def test_jumlah_tiket_huruf_ditolak_dengan_pesan_ramah(self):
        self.isi_form(nama="Budi Santoso", email="budi@email.com")
        kolom_tiket = self.browser.find_element(By.ID, "jumlah-tiket")
        kolom_tiket.clear()
        kolom_tiket.send_keys("abc")

        # Kolom number di browser menolak huruf, jadi nilainya tetap kosong
        nilai_setelah_diketik = kolom_tiket.get_attribute("value")
        self.assertEqual(
            nilai_setelah_diketik,
            "",
            "Browser seharusnya tidak menerima huruf di kolom angka",
        )

        self.klik_beli_tiket()
        error_tiket = self.browser.find_element(By.ID, "error-tiket").text
        self.assertNotEqual(error_tiket, "", "Harus ada pesan error saat tiket diisi huruf")
        self.assertFalse(self.teks_pesan_sukses_tampil())

    # ---------- Skenario 7 (iseng): Jumlah Tiket diisi angka SANGAT BESAR ----------
    def test_jumlah_tiket_sangat_besar_ditolak_dengan_pesan_ramah(self):
        self.isi_form(
            nama="Budi Santoso", email="budi@email.com", jumlah_tiket=999999999
        )

        total_harga = self.browser.find_element(By.ID, "total-harga").text
        self.assertEqual(
            total_harga,
            "Rp0",
            "Total harga tidak boleh ikut menghitung jumlah tiket yang tidak wajar",
        )

        self.klik_beli_tiket()
        error_tiket = self.browser.find_element(By.ID, "error-tiket").text
        self.assertNotEqual(
            error_tiket, "", "Harus ada pesan error untuk jumlah tiket yang kelewat besar"
        )
        self.assertFalse(
            self.teks_pesan_sukses_tampil(),
            "Pesan sukses TIDAK boleh muncul untuk jumlah tiket tidak wajar",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
