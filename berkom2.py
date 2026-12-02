#ShuKanCa ITB
#WI1102 Berkom Kelompok 12 K37
import random
#Data dan Konstanta Shuttle 
KECEPATAN_SHUTTLE = 5      # m/s rata rata
WAKTU_BERHENTI = 30        # detik, untuk setiap halte yang dilewati
AMBANG_HAMPIR_TIBA = 60    # detik, di bawah ini notifikasi "hampir tiba" dikirim
KAPASITAS_SHUTTLE = 30     # jumlah maksimum
INTERVAL_UPDATE = 30       # detik pembaruan data shuttle
PANJANG_RUTE = 2500        # meter

#Halte: (x,y) = koordinat peta (m), rute = posisi halte di sepanjang rute
HALTE = [
    {"nama": "Halte A", "x": -255, "y": 0,    "rute": 0},
    {"nama": "Halte B", "x": 0,    "y": 158,  "rute": 600},
    {"nama": "Halte C", "x": 430,  "y": 0,    "rute": 1500},
    {"nama": "Halte D", "x": -200, "y": -100, "rute": 2200},
]

#Cuaca simulasi: (kondisi, suhu)
KONDISI_CUACA = [("Cerah", 31), ("Berawan", 26), ("Hujan ringan", 22), ("Hujan lebat", 20)]

#Akun penjual, user login memakai email ITB.
AKUN_PENJUAL = [
    {"username": "kantin_a", "password": "a123", "id_kantin": 1},
    {"username": "kantin_b", "password": "b123", "id_kantin": 2},
]
DOMAIN_ITB = ["itb.ac.id", "mahasiswa.itb.ac.id"]

#Template chat
CHAT_PENGGUNA = [
    "Saya sedang otw kantin.",
    "Mohon dibuat tidak pedas.",
    "Saya terlambat sedikit, mohon ditahan.",
]
CHAT_PENJUAL = [
    "Pesanan sedang dimasak.",
    "Maaf, ada menu yang habis. Mohon pilih menu lain.",
    "Pesanan sudah siap, silakan diambil.",
]

#Status pesanan dan refund
MENUNGGU = "Menunggu konfirmasi"
DIMASAK = "Dimasak"
SIAP = "Siap diambil"
SELESAI = "Selesai"
DITOLAK = "Ditolak"
DIBATALKAN = "Dibatalkan"
REFUND_MENUNGGU = "Menunggu persetujuan"
REFUND_SETUJU = "Disetujui"
REFUND_TOLAK = "Ditolak"

def buat_shuttle():
    #Posisi shuttle = jarak (m) sepanjang rute, jumlah_hp = HP yang terdeteksi di shuttle.
    return [
        {"nama": "S1", "posisi": 2020, "jumlah_hp": 27, "sisa_berhenti": 0},
        {"nama": "S2", "posisi": 150,  "jumlah_hp": 18, "sisa_berhenti": 0},
        {"nama": "S3", "posisi": 1300, "jumlah_hp": 9,  "sisa_berhenti": 0},
    ]
def buat_kantin():
    return [
        {"id": 1, "nama": "Kantin A", "rata_masak": 3, "cadangan": 2, "rating": [4, 5, 4],
         "menu": [
             {"nama": "Nasi Ayam Geprek", "harga": 15000, "stok": 20},
             {"nama": "Es Teh",           "harga": 5000,  "stok": 30},
             {"nama": "Mie Goreng",       "harga": 12000, "stok": 10},
         ]},
        {"id": 2, "nama": "Kantin B", "rata_masak": 4, "cadangan": 3, "rating": [],
         "menu": [
             {"nama": "Nasi Goreng", "harga": 13000, "stok": 15},
             {"nama": "Soto Ayam",   "harga": 14000, "stok": 12},
             {"nama": "Jus Jeruk",   "harga": 8000,  "stok": 20},
         ]},
    ]
SHUTTLE = buat_shuttle()
KANTIN = buat_kantin()
PESANAN = []        #daftar semua pesanan
NOTIFIKASI = []     #daftar notif user dan kantin
def muat_data_awal():
    #Mengembalikan semua data ke kondisi awal.
    global SHUTTLE, KANTIN, PESANAN, NOTIFIKASI
    SHUTTLE = buat_shuttle()
    KANTIN = buat_kantin()
    PESANAN = []
    NOTIFIKASI = []
def garis(judul):
    print(judul)
def minta_pilihan(pesan, minimum, maksimum):
    #Mengulang sampai user memasukkan angka bulat dalam rentang
    while True:
        teks = input(pesan).strip()
        if teks.isdigit() and minimum <= int(teks) <= maksimum:
            return int(teks)
        print(f"  Masukan tidak valid. Pilih angka {minimum}-{maksimum}.")
def minta_lokasi():
    #Lokasi HP pengguna pada peta (m)
    print("Masukkan lokasi dalam meter, contoh: -100 250 (Enter = 0 0)")
    while True:
        teks = input("Lokasi x y: ").strip()
        if teks == "":
            return 0, 0
        bagian = teks.split()
        if len(bagian) == 2:
            try:
                return float(bagian[0]), float(bagian[1])
            except ValueError:
                pass
        print("  Format salah. Contoh: -100 250")
def format_rupiah(angka):
    return "Rp" + f"{angka:,}".replace(",", ".")
def format_waktu(detik):
    menit = detik // 60
    sisa = detik % 60
    if menit == 0:
        return f"{sisa} dtk"
    return f"{menit} mnt {sisa} dtk"
def kirim_notifikasi(untuk, isi):
    NOTIFIKASI.append({"untuk": untuk, "isi": isi, "dibaca": False})
def jumlah_notifikasi_baru(untuk):
    jumlah = 0
    for n in NOTIFIKASI:
        if n["untuk"] == untuk and not n["dibaca"]:
            jumlah += 1
    return jumlah
def tampilkan_notifikasi(untuk):
    ada = False
    for n in NOTIFIKASI:
        if n["untuk"] == untuk:
            tanda = "(baru)" if not n["dibaca"] else "      "
            print(f"  [NOTIF] {tanda} {n['isi']}")
            n["dibaca"] = True
            ada = True
    if not ada:
        print("  Belum ada notifikasi.")
def kode_penerima(id_kantin):
    return f"kantin-{id_kantin}"

#Modul Acc
def email_itb_valid(email):
    bagian = email.split("@")
    return len(bagian) == 2 and bagian[0] != "" and bagian[1] in DOMAIN_ITB
def login_pengguna():
    #SSO: cukup memasukkan email ITB yang formatnya valid
    #@itb.ac.id saya simulasikan untuk non mahasiswa karena saya tidak tahu dosen menggunakan format apa
    while True:
        email = input("Email ITB (0 = batal): ").strip().lower()
        if email == "0":
            return None
        if email_itb_valid(email):
            return email
        print("  Email harus berakhiran @itb.ac.id atau @mahasiswa.itb.ac.id")
def login_penjual():
    #Penjual punya akun sendiri, diberi 3 kali kesempatan dengan password akun yang sudah saya tentukan
    print("(akun contoh: kantin_a / a123 atau kantin_b / b123)")
    for percobaan in range(3):
        username = input("Username: ").strip()
        password = input("Password: ").strip()
        for akun in AKUN_PENJUAL:
            if akun["username"] == username and akun["password"] == password:
                return akun
        print(f"  Username/password salah ({percobaan + 1}/3).")
    return None
#Modul Shuttle
def jarak_lurus(x1, y1, x2, y2):
    return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5
def cari_halte_terdekat(x, y):
    #Hitung jarak lokasi pengguna ke setiap halte, ambil yang terkecil
    terdekat = HALTE[0]
    jarak_terkecil = jarak_lurus(x, y, terdekat["x"], terdekat["y"])
    for h in HALTE:
        jarak = jarak_lurus(x, y, h["x"], h["y"])
        if jarak < jarak_terkecil:
            terdekat = h
            jarak_terkecil = jarak
    return terdekat, jarak_terkecil
def jarak_rute(posisi, halte):
    #Jarak shuttle ke halte sepanjang rute
    return (halte["rute"] - posisi) % PANJANG_RUTE
def hitung_halte_dilewati(posisi, halte_tujuan):
    #Banyak halte lain yang akan dilewati shuttle sebelum sampai di halte tujuan
    jarak_tujuan = jarak_rute(posisi, halte_tujuan)
    jumlah = 0
    for h in HALTE:
        if 0 < jarak_rute(posisi, h) < jarak_tujuan:
            jumlah += 1
    return jumlah
def estimasi_tiba(shuttle, halte):
    #estimasi (s) = jarak rute / kecepatan + halte dilewati x waktu berhenti
    jarak = jarak_rute(shuttle["posisi"], halte)
    dilewati = hitung_halte_dilewati(shuttle["posisi"], halte)
    return round(jarak / KECEPATAN_SHUTTLE + dilewati * WAKTU_BERHENTI + shuttle["sisa_berhenti"])
def cari_shuttle_tercepat(halte):
    terbaik = SHUTTLE[0]
    eta_terbaik = estimasi_tiba(terbaik, halte)
    for s in SHUTTLE:
        eta = estimasi_tiba(s, halte)
        if eta < eta_terbaik:
            terbaik = s
            eta_terbaik = eta
    return terbaik, eta_terbaik
def hitung_keramaian(shuttle):
    #kapasitas shuttle: <40% Sepi, 40-80% Sedang, >80% Penuh
    persen = shuttle["jumlah_hp"] / KAPASITAS_SHUTTLE * 100
    if persen < 40:
        status = "Sepi"
    elif persen <= 80:
        status = "Sedang"
    else:
        status = "Penuh"
    return round(persen), status
def gerakkan_shuttle(shuttle, detik):
    #Simulasi gerak shuttle per detik; berhenti WAKTU_BERHENTI detik di setiap halte
    for _ in range(detik):
        if shuttle["sisa_berhenti"] > 0:
            shuttle["sisa_berhenti"] -= 1
        else:
            lama = shuttle["posisi"]
            shuttle["posisi"] = (lama + KECEPATAN_SHUTTLE) % PANJANG_RUTE
            for h in HALTE:
                maju = (h["rute"] - lama) % PANJANG_RUTE
                if 0 < maju <= KECEPATAN_SHUTTLE:      # melewati/mencapai halte
                    shuttle["posisi"] = h["rute"]
                    shuttle["sisa_berhenti"] = WAKTU_BERHENTI
def tampilkan_info_shuttle(x, y, tampilkan_semua=False):
    halte, jarak = cari_halte_terdekat(x, y)
    print(f"Lokasi Anda    : ({x:g}, {y:g})")
    if tampilkan_semua:
        for h in HALTE:
            print(f"  jarak ke {h['nama']}: {round(jarak_lurus(x, y, h['x'], h['y']))} m")
    print(f"Halte terdekat : {halte['nama']} ({round(jarak)} m)")
    if tampilkan_semua:
        for s in SHUTTLE:
            print(f"  {s['nama']}: tiba dalam {format_waktu(estimasi_tiba(s, halte))}")
    shuttle, eta = cari_shuttle_tercepat(halte)
    persen, status = hitung_keramaian(shuttle)
    print(f"Shuttle tercepat: {shuttle['nama']}, tiba dalam {format_waktu(eta)}")
    print(f"Keramaian       : {shuttle['jumlah_hp']} dari {KAPASITAS_SHUTTLE} HP = {persen}% ({status})")
def pantau_shuttle(email, x, y):
    #Perbarui data berkala sampai shuttle hampir tiba, lalu kirim notifikasi
    halte, jarak = cari_halte_terdekat(x, y)
    print(f"Memantau shuttle ke {halte['nama']} (pembaruan tiap {INTERVAL_UPDATE} detik simulasi)")
    waktu = 0
    while True:
        shuttle, eta = cari_shuttle_tercepat(halte)
        persen, status = hitung_keramaian(shuttle)
        print(f"  t+{waktu:>3} dtk | {shuttle['nama']} tiba dalam {format_waktu(eta):<10} | {persen}% ({status})")
        if eta <= AMBANG_HAMPIR_TIBA:
            pesan = f"{shuttle['nama']} hampir tiba di {halte['nama']} ({format_waktu(eta)})."
            kirim_notifikasi(email, pesan)
            print("  >> " + pesan)
            break
        for s in SHUTTLE:
            gerakkan_shuttle(s, INTERVAL_UPDATE)
        waktu += INTERVAL_UPDATE

#Modul Cuaca
def tampilkan_cuaca():
    kondisi, suhu = random.choice(KONDISI_CUACA)
    print(f"Cuaca area ITB (simulasi): {kondisi}, {suhu}°C")
    if "Hujan" in kondisi:
        print("  Saran: bawa payung/jas hujan; menunggu shuttle terasa lebih lama.")
    elif suhu >= 30:
        print("  Saran: berteduh di halte dan bawa air minum.")
    else:
        print("  Cuaca nyaman untuk berjalan ke halte.")

#Modul Kantin
def cari_kantin(id_kantin):
    for k in KANTIN:
        if k["id"] == id_kantin:
            return k
    return None
def hitung_rata_rating(kantin):
    if len(kantin["rating"]) == 0:
        return 0.0
    total = 0
    for r in kantin["rating"]:
        total += r
    return total / len(kantin["rating"])
def teks_rating(kantin):
    if len(kantin["rating"]) == 0:
        return "belum ada rating"
    return f"{hitung_rata_rating(kantin):.1f}/5 ({len(kantin['rating'])} ulasan)"
def tampilkan_menu(kantin):
    print(f"\nMenu {kantin['nama']} - rating {teks_rating(kantin)}")
    for i in range(len(kantin["menu"])):
        m = kantin["menu"][i]
        sisa = "HABIS" if m["stok"] == 0 else f"stok {m['stok']}"
        print(f"  {i + 1}. {m['nama']:<18} {format_rupiah(m['harga']):>9}  ({sisa})")
def isi_keranjang(kantin):
    #Pengguna memilih menu dan jumlah; stok dicek agar tidak melebihi persediaan
    keranjang = []
    while True:
        tampilkan_menu(kantin)
        nomor = minta_pilihan("Pilih nomor menu (0 = selesai): ", 0, len(kantin["menu"]))
        if nomor == 0:
            break
        menu = kantin["menu"][nomor - 1]
        sudah = 0
        for item in keranjang:
            if item["nama"] == menu["nama"]:
                sudah = item["jumlah"]
        sisa_stok = menu["stok"] - sudah
        if sisa_stok == 0:
            print("  Maaf, stok menu ini habis.")
            continue
        jumlah = minta_pilihan(f"Jumlah {menu['nama']} (1-{sisa_stok}): ", 1, sisa_stok)
        if sudah > 0:
            for item in keranjang:
                if item["nama"] == menu["nama"]:
                    item["jumlah"] += jumlah
        else:
            keranjang.append({"nama": menu["nama"], "harga": menu["harga"], "jumlah": jumlah})
        print(f"  + {jumlah} {menu['nama']} masuk keranjang.")
    return keranjang
def hitung_tagihan(item):
    #Jumlahkan harga x jumlah untuk setiap item
    total = 0
    for it in item:
        total += it["harga"] * it["jumlah"]
    return total
def buat_qr(isi):
    #QR pola acak yang tetap untuk isi yang sama
    acak = random.Random(isi)
    ukuran = 15
    print("  +" + "-" * (2 * ukuran) + "+")
    for _ in range(ukuran):
        baris = ""
        for _ in range(ukuran):
            baris += acak.choice(["##", "  "])
        print("  |" + baris + "|")
    print("  +" + "-" * (2 * ukuran) + "+")
    print(f"  Isi QR: {isi}")
def hitung_estimasi_selesai(jumlah_diproses, rata_masak, cadangan):
    #Estimasi (m) = pesanan diproses x rata-rata waktu masak + waktu cadangan
    return jumlah_diproses * rata_masak + cadangan
def jumlah_pesanan_diproses(id_kantin):
    jumlah = 0
    for p in PESANAN:
        if p["id_kantin"] == id_kantin and p["status"] == DIMASAK:
            jumlah += 1
    return jumlah
def kode_pesanan_berikutnya():
    return f"ORD{len(PESANAN) + 1:03d}"
def buat_pesanan(email, kantin, item):
    #Dipanggil setelah pembayaran QR berhasil. Status awal: menunggu konfirmasi kantin
    for it in item:
        for m in kantin["menu"]:
            if m["nama"] == it["nama"]:
                m["stok"] -= it["jumlah"]
    pesanan = {
        "kode": kode_pesanan_berikutnya(), "email": email, "id_kantin": kantin["id"],
        "item": item, "total": hitung_tagihan(item), "status": MENUNGGU,
        "estimasi": 0, "refund": "", "chat": [], "dirating": False,
    }
    PESANAN.append(pesanan)
    kirim_notifikasi(kode_penerima(kantin["id"]),
                     f"Pesanan baru {pesanan['kode']} ({format_rupiah(pesanan['total'])}) menunggu konfirmasi.")
    return pesanan
def kembalikan_stok(pesanan):
    kantin = cari_kantin(pesanan["id_kantin"])
    for it in pesanan["item"]:
        for m in kantin["menu"]:
            if m["nama"] == it["nama"]:
                m["stok"] += it["jumlah"]
def terima_pesanan(pesanan, kantin):
    if pesanan["status"] != MENUNGGU:
        return False
    pesanan["status"] = DIMASAK
    n = jumlah_pesanan_diproses(kantin["id"]) #sudah termasuk pesanan ini
    pesanan["estimasi"] = hitung_estimasi_selesai(n, kantin["rata_masak"], kantin["cadangan"])
    kirim_notifikasi(pesanan["email"],
                     f"Pesanan {pesanan['kode']} diterima {kantin['nama']}. Estimasi selesai {pesanan['estimasi']} menit.")
    return True
def tolak_pesanan(pesanan, kantin):
    #Jika kantin menolak, refund otomatis disetujui
    if pesanan["status"] != MENUNGGU:
        return False
    pesanan["status"] = DITOLAK
    pesanan["refund"] = REFUND_SETUJU
    kembalikan_stok(pesanan)
    kirim_notifikasi(pesanan["email"], f"Pesanan {pesanan['kode']} ditolak {kantin['nama']}. Dana dikembalikan.")
    return True
def tandai_siap(pesanan):
    if pesanan["status"] != DIMASAK:
        return False
    pesanan["status"] = SIAP
    kirim_notifikasi(pesanan["email"], f"Pesanan {pesanan['kode']} siap diambil di kantin.")
    return True
def tandai_selesai(pesanan):
    if pesanan["status"] != SIAP:
        return False
    pesanan["status"] = SELESAI
    return True
def batalkan_pesanan(pesanan):
    #Aturan: pesanan hanya dapat dibatalkan SEBELUM diterima kantin
    if pesanan["status"] != MENUNGGU:
        print(" Pesanan tidak dapat dibatalkan karena sudah diproses kantin.")
        return False
    pesanan["status"] = DIBATALKAN
    pesanan["refund"] = REFUND_MENUNGGU
    kembalikan_stok(pesanan)
    kirim_notifikasi(kode_penerima(pesanan["id_kantin"]),
                     f"Pesanan {pesanan['kode']} dibatalkan pengguna, menunggu keputusan refund.")
    print(" Pesanan dibatalkan. Refund menunggu persetujuan kantin.")
    return True
def putuskan_refund(pesanan, setuju):
    #Aturan: refund memerlukan persetujuan kantin
    if pesanan["refund"] != REFUND_MENUNGGU:
        return False
    pesanan["refund"] = REFUND_SETUJU if setuju else REFUND_TOLAK
    kirim_notifikasi(pesanan["email"], f"Refund pesanan {pesanan['kode']}: {pesanan['refund']}.")
    return True
def kirim_chat(pesanan, dari, teks):
    pesanan["chat"].append({"dari": dari, "teks": teks})
    if dari == "Pengguna":
        penerima = kode_penerima(pesanan["id_kantin"])
    else:
        penerima = pesanan["email"]
    kirim_notifikasi(penerima, f"Chat baru pada {pesanan['kode']}: {teks}")
def pilih_template_chat(daftar):
    for i in range(len(daftar)):
        print(f"  {i + 1}. {daftar[i]}")
    nomor = minta_pilihan("Pilih template (0 = batal): ", 0, len(daftar))
    if nomor == 0:
        return None
    return daftar[nomor - 1]
def beri_rating(pesanan, kantin):
    if pesanan["status"] != SELESAI or pesanan["dirating"]:
        print("  Rating hanya bisa diberikan satu kali untuk pesanan yang sudah selesai.")
        return
    nilai = minta_pilihan("Rating kantin (1-5): ", 1, 5)
    kantin["rating"].append(nilai)
    pesanan["dirating"] = True
    print("  Terima kasih atas penilaian Anda.")
def tampilkan_detail_pesanan(pesanan):
    kantin = cari_kantin(pesanan["id_kantin"])
    print(f"\nPesanan {pesanan['kode']} - {kantin['nama']} - {pesanan['email']}")
    for it in pesanan["item"]:
        print(f"  {it['jumlah']} x {it['nama']} @ {format_rupiah(it['harga'])}")
    print(f"  Total   : {format_rupiah(pesanan['total'])}")
    print(f"  Status  : {pesanan['status']}")
    if pesanan["status"] == DIMASAK:
        print(f"  Estimasi selesai: {pesanan['estimasi']} menit sejak diterima")
    if pesanan["refund"] != "":
        print(f"  Refund  : {pesanan['refund']}")
    for c in pesanan["chat"]:
        print(f"  Chat [{c['dari']}]: {c['teks']}")
def pesanan_pengguna(email):
    hasil = []
    for p in PESANAN:
        if p["email"] == email:
            hasil.append(p)
    return hasil
def pesanan_kantin(id_kantin):
    hasil = []
    for p in PESANAN:
        if p["id_kantin"] == id_kantin:
            hasil.append(p)
    return hasil
def tampilkan_daftar_pesanan(daftar):
    for i in range(len(daftar)):
        p = daftar[i]
        refund = f" | refund: {p['refund']}" if p["refund"] != "" else ""
        print(f"  {i + 1}. {p['kode']} | {format_rupiah(p['total'])} | {p['status']}{refund}")
def pesan_makanan(email):
    garis("PESAN MAKANAN")
    for i in range(len(KANTIN)):
        k = KANTIN[i]
        print(f"{i + 1}. {k['nama']} - rating {teks_rating(k)} - antrean {jumlah_pesanan_diproses(k['id'])} pesanan")
    nomor = minta_pilihan("Pilih kantin (0 = kembali): ", 0, len(KANTIN))
    if nomor == 0:
        return
    kantin = KANTIN[nomor - 1]
    keranjang = isi_keranjang(kantin)
    if len(keranjang) == 0:
        print("Keranjang kosong.")
        return
    total = hitung_tagihan(keranjang)
    perkiraan = hitung_estimasi_selesai(jumlah_pesanan_diproses(kantin["id"]) + 1,
    kantin["rata_masak"], kantin["cadangan"])
    print("\nRingkasan pesanan:")
    for it in keranjang:
        print(f"  {it['jumlah']} x {it['nama']} @ {format_rupiah(it['harga'])}")
    print(f"Total tagihan    : {format_rupiah(total)}")
    print(f"Perkiraan selesai: {perkiraan} menit (pasti setelah kantin menerima)")
    kode = kode_pesanan_berikutnya()
    print("\nScan QR berikut untuk membayar:")
    buat_qr(f"SHUKANCA|{kode}|{total}")
    if minta_pilihan("1 = pembayaran berhasil, 0 = batal: ", 0, 1) == 1:
        pesanan = buat_pesanan(email, kantin, keranjang)
        print(f"Pembayaran berhasil. Pesanan {pesanan['kode']} dikirim ke {kantin['nama']}.")
    else:
        print("Pembayaran dibatalkan, pesanan tidak dibuat.")
def kelola_pesanan_saya(email):
    daftar = pesanan_pengguna(email)
    if len(daftar) == 0:
        print("Anda belum memiliki pesanan.")
        return
    tampilkan_daftar_pesanan(daftar)
    nomor = minta_pilihan("Pilih pesanan (0 = kembali): ", 0, len(daftar))
    if nomor == 0:
        return
    pesanan = daftar[nomor - 1]
    kantin = cari_kantin(pesanan["id_kantin"])
    tampilkan_detail_pesanan(pesanan)
    aksi = []
    if pesanan["status"] == MENUNGGU:
        aksi.append("Batalkan pesanan")
    if pesanan["status"] in (MENUNGGU, DIMASAK, SIAP):
        aksi.append("Kirim chat ke kantin (template)")
    if pesanan["status"] == SELESAI and not pesanan["dirating"]:
        aksi.append("Beri rating kantin")
    if len(aksi) == 0:
        return
    for i in range(len(aksi)):
        print(f"  {i + 1}. {aksi[i]}")
    pilih = minta_pilihan("Pilih aksi (0 = kembali): ", 0, len(aksi))
    if pilih == 0:
        return
    if aksi[pilih - 1] == "Batalkan pesanan":
        batalkan_pesanan(pesanan)
    elif aksi[pilih - 1].startswith("Kirim chat"):
        teks = pilih_template_chat(CHAT_PENGGUNA)
        if teks is not None:
            kirim_chat(pesanan, "Pengguna", teks)
            print("  Chat terkirim.")
    elif aksi[pilih - 1] == "Beri rating kantin":
        beri_rating(pesanan, kantin)
def kelola_pesanan_penjual(kantin):
    daftar = pesanan_kantin(kantin["id"])
    if len(daftar) == 0:
        print("Belum ada pesanan masuk.")
        return
    tampilkan_daftar_pesanan(daftar)
    nomor = minta_pilihan("Pilih pesanan (0 = kembali): ", 0, len(daftar))
    if nomor == 0:
        return
    pesanan = daftar[nomor - 1]
    tampilkan_detail_pesanan(pesanan)
    aksi = []
    if pesanan["status"] == MENUNGGU:
        aksi = ["Terima pesanan", "Tolak pesanan"]
    elif pesanan["status"] == DIMASAK:
        aksi = ["Tandai siap diambil"]
    elif pesanan["status"] == SIAP:
        aksi = ["Tandai sudah diambil"]
    if pesanan["refund"] == REFUND_MENUNGGU:
        aksi = aksi + ["Setujui refund", "Tolak refund"]
    if pesanan["status"] in (MENUNGGU, DIMASAK, SIAP):
        aksi.append("Kirim chat ke pengguna")
    if len(aksi) == 0:
        print("  Tidak ada aksi untuk pesanan ini.")
        return
    for i in range(len(aksi)):
        print(f"  {i + 1}. {aksi[i]}")
    pilih = minta_pilihan("Pilih aksi (0 = kembali): ", 0, len(aksi))
    if pilih == 0:
        return
    label = aksi[pilih - 1]
    if label == "Terima pesanan":
        terima_pesanan(pesanan, kantin)
        print(f"  Pesanan diterima. Estimasi selesai {pesanan['estimasi']} menit.")
    elif label == "Tolak pesanan":
        tolak_pesanan(pesanan, kantin)
        print("  Pesanan ditolak.")
    elif label == "Tandai siap diambil":
        tandai_siap(pesanan)
        print("  Status: siap diambil. Pengguna diberi notifikasi.")
    elif label == "Tandai sudah diambil":
        tandai_selesai(pesanan)
        print("  Status: selesai.")
    elif label == "Setujui refund":
        putuskan_refund(pesanan, True)
        print("  Refund disetujui.")
    elif label == "Tolak refund":
        putuskan_refund(pesanan, False)
        print("  Refund ditolak.")
    else:
        teks = pilih_template_chat(CHAT_PENJUAL)
        if teks is not None:
            kirim_chat(pesanan, "Kantin", teks)
            print("  Chat terkirim.")
def atur_waktu_masak(kantin):
    print(f"Saat ini: rata-rata masak {kantin['rata_masak']} menit, cadangan {kantin['cadangan']} menit.")
    kantin["rata_masak"] = minta_pilihan("Rata-rata waktu masak baru (1-60 menit): ", 1, 60)
    kantin["cadangan"] = minta_pilihan("Waktu cadangan baru (0-60 menit): ", 0, 60)
    print("  Pengaturan disimpan.")
def atur_stok(kantin):
    tampilkan_menu(kantin)
    nomor = minta_pilihan("Pilih menu yang diubah (0 = batal): ", 0, len(kantin["menu"]))
    if nomor == 0:
        return
    menu = kantin["menu"][nomor - 1]
    menu["stok"] = minta_pilihan(f"Stok baru {menu['nama']} (0-999): ", 0, 999)
    print("  Stok diperbarui.")

#Menu dan Program Utama
def menu_pengguna(email):
    x, y = 0, 0
    while True:
        garis(f"MENU PENGGUNA - {email}")
        print(f"Lokasi: ({x:g}, {y:g}) | Notifikasi baru: {jumlah_notifikasi_baru(email)}")
        print("1. Info halte & shuttle tercepat")
        print("2. Pantau shuttle (notifikasi hampir tiba)")
        print("3. Pesan makanan dari kantin")
        print("4. Pesanan saya")
        print("5. Cuaca area ITB")
        print("6. Notifikasi")
        print("7. Ubah lokasi saya")
        print("0. Logout")
        pilihan = minta_pilihan("Pilih: ", 0, 7)
        if pilihan == 1:
            tampilkan_info_shuttle(x, y)
            tampilkan_cuaca()
        elif pilihan == 2:
            pantau_shuttle(email, x, y)
        elif pilihan == 3:
            pesan_makanan(email)
        elif pilihan == 4:
            kelola_pesanan_saya(email)
        elif pilihan == 5:
            tampilkan_cuaca()
        elif pilihan == 6:
            tampilkan_notifikasi(email)
        elif pilihan == 7:
            x, y = minta_lokasi()
        else:
            break
def menu_penjual(akun):
    kantin = cari_kantin(akun["id_kantin"])
    untuk = kode_penerima(kantin["id"])
    while True:
        garis(f"DASHBOARD PENJUAL - {kantin['nama']}")
        print(f"Notifikasi baru: {jumlah_notifikasi_baru(untuk)} | "
              f"Pesanan diproses: {jumlah_pesanan_diproses(kantin['id'])} | Rating: {teks_rating(kantin)}")
        print("1. Daftar & kelola pesanan")
        print("2. Atur waktu masak & waktu cadangan")
        print("3. Atur stok menu")
        print("4. Notifikasi")
        print("0. Logout")
        pilihan = minta_pilihan("Pilih: ", 0, 4)
        if pilihan == 1:
            kelola_pesanan_penjual(kantin)
        elif pilihan == 2:
            atur_waktu_masak(kantin)
        elif pilihan == 3:
            atur_stok(kantin)
        elif pilihan == 4:
            tampilkan_notifikasi(untuk)
        else:
            break

def menu_utama():
    while True:
        garis("SHUKANCA ITB - Shuttle, Kantin, Cuaca")
        print("1. Masuk sebagai pengguna (email ITB)")
        print("2. Masuk sebagai penjual kantin")
        print("0. Keluar")
        pilihan = minta_pilihan("Pilih: ", 0, 2)
        if pilihan == 1:
            email = login_pengguna()
            if email is not None:
                menu_pengguna(email)
        elif pilihan == 2:
            akun = login_penjual()
            if akun is not None:
                menu_penjual(akun)
            else:
                print("Login gagal.")
        else:
            print("Terima kasih telah menggunakan ShuKanCa ITB.")
            break

if __name__ == "__main__":
        menu_utama()