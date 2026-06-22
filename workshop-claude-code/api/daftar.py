"""
Endpoint produksi: POST /api/daftar  (Vercel Serverless Function)

Tugasnya sama seperti endpoint /api/daftar di server.py (yang dipakai untuk
pengembangan/tes lokal): menerima data pendaftaran, memvalidasi, menyimpannya,
lalu membalas dengan kode tiket unik.

Bedanya soal penyimpanan: di Vercel, filesystem bersifat read-only/sementara,
jadi TIDAK BISA menyimpan ke file lokal seperti data/pendaftaran.json. Data di
sini disimpan ke Upstash Redis lewat REST API-nya — disambungkan lewat integrasi
"Upstash for Redis" (atau "Vercel KV") di dashboard Vercel. Tanpa integrasi itu
tersambung, endpoint akan membalas error yang jelas, bukan diam-diam gagal simpan.

Catatan perawatan: aturan validasi di file ini sengaja dibuat berdiri sendiri
(tidak mengimpor dari server.py atau script.js) karena Vercel membundel setiap
fungsi di folder api/ secara terpisah. Kalau aturan harga/limit tiket diubah,
ubah juga di server.py dan script.js agar tetap konsisten.
"""

import json
import os
import re
import urllib.request
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler

HARGA_PER_TIKET = 50000
MIN_TIKET = 1
MAX_TIKET = 10
KUNCI_REDIS = "pendaftaran_workshop_claude_code"

POLA_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

# Mendukung dua nama variabel lingkungan, sesuai integrasi yang dipasang di Vercel:
# - Integrasi "Upstash for Redis" (Marketplace)  -> UPSTASH_REDIS_REST_URL / UPSTASH_REDIS_REST_TOKEN
# - Integrasi "Vercel KV" (nama lama)             -> KV_REST_API_URL / KV_REST_API_TOKEN
REDIS_URL = os.environ.get("UPSTASH_REDIS_REST_URL") or os.environ.get("KV_REST_API_URL")
REDIS_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN") or os.environ.get("KV_REST_API_TOKEN")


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


def buat_kode_tiket_unik():
    return "WCC-" + uuid.uuid4().hex[:8].upper()


def panggil_redis(*komando):
    """Kirim satu perintah ke Upstash Redis lewat REST API.
    Format: https://upstash.com/docs/redis/features/restapi"""
    permintaan = urllib.request.Request(
        REDIS_URL,
        data=json.dumps(list(komando)).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {REDIS_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(permintaan, timeout=8) as respon:
        hasil = json.loads(respon.read().decode("utf-8"))
    return hasil.get("result")


def baca_semua_pendaftaran():
    teks = panggil_redis("GET", KUNCI_REDIS)
    return json.loads(teks) if teks else []


def simpan_semua_pendaftaran(daftar):
    panggil_redis("SET", KUNCI_REDIS, json.dumps(daftar, ensure_ascii=False))


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if not REDIS_URL or not REDIS_TOKEN:
            self._kirim_json(500, {
                "sukses": False,
                "pesan": "Server belum tersambung ke database. Hubungi admin acara.",
            })
            return

        try:
            panjang = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(panjang))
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

        try:
            semua_pendaftaran = baca_semua_pendaftaran()
            semua_pendaftaran.append(catatan)
            simpan_semua_pendaftaran(semua_pendaftaran)
        except Exception:
            self._kirim_json(502, {
                "sukses": False,
                "pesan": "Gagal menyimpan ke database, silakan coba lagi.",
            })
            return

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
