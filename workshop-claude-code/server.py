"""
Server "API sendiri" untuk Workshop Claude Code.

Server ini punya dua tugas:
  1. Menyajikan halaman web (index.html, style.css, script.js) seperti server biasa.
  2. Menyediakan endpoint API: POST /api/daftar
     - Menerima data pendaftaran (nama, email, jumlahTiket) dari form.
     - Memvalidasi ulang data di sisi server (tidak hanya percaya validasi di browser).
     - Menyimpan data ke file lokal data/pendaftaran.json.
     - Mengembalikan kode tiket unik sebagai tanda pendaftaran berhasil.

Tidak ada layanan luar/API key yang dipakai — semua berjalan di komputer ini saja.

Cara menjalankan:
  python server.py
Lalu buka: http://localhost:8000
"""

import http.server
import json
import os
import re
import socketserver
import uuid
from datetime import datetime

PORT = 8000
FOLDER_PROYEK = os.path.dirname(os.path.abspath(__file__))
FILE_DATA = os.path.join(FOLDER_PROYEK, "data", "pendaftaran.json")
HARGA_PER_TIKET = 50000
MIN_TIKET = 1
MAX_TIKET = 10

POLA_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


# ----- Penyimpanan data (file JSON lokal, tidak butuh database) -----

def baca_semua_pendaftaran():
    if not os.path.exists(FILE_DATA):
        return []
    with open(FILE_DATA, "r", encoding="utf-8") as f:
        return json.load(f)


def simpan_semua_pendaftaran(daftar):
    os.makedirs(os.path.dirname(FILE_DATA), exist_ok=True)
    with open(FILE_DATA, "w", encoding="utf-8") as f:
        json.dump(daftar, f, ensure_ascii=False, indent=2)


def buat_kode_tiket_unik():
    return "WCC-" + uuid.uuid4().hex[:8].upper()


# ----- Validasi data pendaftaran (sama aturannya dengan validasi di script.js) -----

def validasi_pendaftaran(nama, email, jumlah_tiket_mentah):
    if len(nama) < 3:
        return "Nama minimal 3 karakter."

    if not POLA_EMAIL.match(email):
        return "Masukkan alamat email yang valid."

    try:
        jumlah_tiket = int(jumlah_tiket_mentah)
        bilangan_bulat = float(jumlah_tiket_mentah) == jumlah_tiket
    except (TypeError, ValueError):
        return "Jumlah tiket harus berupa angka bulat antara 1 - 10."

    if not bilangan_bulat or jumlah_tiket < MIN_TIKET or jumlah_tiket > MAX_TIKET:
        return "Jumlah tiket harus berupa angka bulat antara 1 - 10."

    return None


# ----- Server: gabungan file statis (GET) + endpoint API (POST) -----

class HandlerWorkshop(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/api/daftar":
            self._tangani_daftar()
        else:
            self._kirim_json(404, {"sukses": False, "pesan": "Endpoint tidak ditemukan."})

    def _tangani_daftar(self):
        try:
            panjang = int(self.headers.get("Content-Length", 0))
            body_mentah = self.rfile.read(panjang)
            payload = json.loads(body_mentah)
        except (ValueError, json.JSONDecodeError):
            self._kirim_json(400, {"sukses": False, "pesan": "Data yang dikirim tidak valid."})
            return

        nama = str(payload.get("nama", "")).strip()
        email = str(payload.get("email", "")).strip()
        jumlah_tiket_mentah = payload.get("jumlahTiket")

        pesan_error = validasi_pendaftaran(nama, email, jumlah_tiket_mentah)
        if pesan_error:
            self._kirim_json(400, {"sukses": False, "pesan": pesan_error})
            return

        jumlah_tiket = int(jumlah_tiket_mentah)
        catatan = {
            "kodeTiket": buat_kode_tiket_unik(),
            "nama": nama,
            "email": email,
            "jumlahTiket": jumlah_tiket,
            "totalHarga": jumlah_tiket * HARGA_PER_TIKET,
            "waktuDaftar": datetime.now().isoformat(timespec="seconds"),
        }

        semua_pendaftaran = baca_semua_pendaftaran()
        semua_pendaftaran.append(catatan)
        simpan_semua_pendaftaran(semua_pendaftaran)

        self._kirim_json(200, {
            "sukses": True,
            "kodeTiket": catatan["kodeTiket"],
            "totalHarga": catatan["totalHarga"],
        })

    def _kirim_json(self, status_code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Log singkat di terminal, supaya tidak terlalu berisik
        print("[server]", format % args)


if __name__ == "__main__":
    os.chdir(FOLDER_PROYEK)
    with socketserver.TCPServer(("", PORT), HandlerWorkshop) as httpd:
        print(f"Server Workshop Claude Code berjalan di http://localhost:{PORT}")
        print(f"Data pendaftaran disimpan di: {FILE_DATA}")
        httpd.serve_forever()
