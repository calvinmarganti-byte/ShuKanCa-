"""
Logika inti (algoritma) untuk Web Utilitas ITB Jatinangor.

Berisi perhitungan yang sengaja dipisah dari views supaya mudah dibaca dan dijelaskan:
- estimasi selesai pesanan
- shuttle: perbarui data (berjalan, naik/turun penumpang), posisi, dan estimasi tiba
- halte terdekat (jarak haversine)
- tingkat keramaian shuttle
- cuaca (data tiruan, tanpa API)
"""
import json
import math
import time
import urllib.request

from django.core.cache import cache

from .models import ItemPesanan, Pesanan

KECEPATAN_SHUTTLE_MPS = 20 / 3.6  # sekitar 20 km/jam, dipakai menghitung waktu tempuh tiap segmen
DURASI_MINIMAL_DETIK = 20  # supaya segmen yang sangat pendek tetap butuh waktu
HAMPIR_TIBA_DETIK = 120  # di bawah ini dianggap "hampir tiba" dan memicu notifikasi
RATA_WAKTU_MASAK_DEFAULT = 10  # menit, dipakai kalau belum ada item aktif


def estimasi_selesai_menit(pesanan):
    """Jumlah pesanan aktif di kantin x rata-rata waktu masak + waktu cadangan."""
    aktif = Pesanan.objects.filter(
        kantin=pesanan.kantin,
        status__in=[Pesanan.Status.DITERIMA, Pesanan.Status.DIMASAK],
    )
    jumlah_aktif = aktif.count()

    waktu_masak = [
        item.menu.waktu_masak
        for item in ItemPesanan.objects.filter(pesanan__in=aktif).select_related('menu')
    ]
    rata_rata = sum(waktu_masak) / len(waktu_masak) if waktu_masak else RATA_WAKTU_MASAK_DEFAULT

    return round(jumlah_aktif * rata_rata + pesanan.kantin.waktu_cadangan)


def jarak_meter(lat1, lng1, lat2, lng2):
    """Jarak antara dua koordinat (rumus haversine), dalam meter."""
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def halte_terdekat(lat, lng, halte_list):
    return min(halte_list, key=lambda h: jarak_meter(lat, lng, h.lat, h.lng))


# ---------- Shuttle ----------
# Setiap shuttle menyimpan keadaannya sendiri: di halte mana, sudah berapa jauh ke halte
# berikutnya, dan berapa penumpangnya. Keadaan ini diperbarui setiap kali data diminta
# (langkah "Perbarui data" di alur), dengan menghitung waktu yang sudah berlalu.

def durasi_segmen(halte_list):
    """Waktu tempuh tiap segmen (halte ke halte berikutnya), dari jarak sebenarnya."""
    n = len(halte_list)
    return [
        max(DURASI_MINIMAL_DETIK, jarak_meter(a.lat, a.lng, b.lat, b.lng) / KECEPATAN_SHUTTLE_MPS)
        for a, b in ((halte_list[i], halte_list[(i + 1) % n]) for i in range(n))
    ]


def perbarui_shuttle(shuttle, halte_list, sekarang=None):
    """
    Maju sesuai waktu yang berlalu sejak terakhir diperbarui.
    Setiap kali tiba di halte, penumpang turun lalu naik, lalu keadaan disimpan.
    """
    sekarang = time.time() if sekarang is None else sekarang
    n = len(halte_list)
    durasi = durasi_segmen(halte_list)

    if shuttle.diperbarui_pada == 0:
        # Shuttle baru: anggap mulai dari halte pertamanya
        shuttle.diperbarui_pada = sekarang

    # Waktu yang sudah dijalani di segmen sekarang + waktu sejak update terakhir.
    # max(0, ...) menjaga kalau jam server mundur atau data update berada di masa depan.
    berlalu = max(0, sekarang - shuttle.diperbarui_pada)
    sisa = berlalu + shuttle.progres * durasi[shuttle.halte_index]

    # Lewati segmen satu per satu sampai waktu sisa habis di dalam satu segmen
    while sisa >= durasi[shuttle.halte_index]:
        sisa -= durasi[shuttle.halte_index]
        shuttle.halte_index = (shuttle.halte_index + 1) % n
        shuttle.penumpang = aturan_naik_turun(shuttle.penumpang, shuttle.halte_index, shuttle.kapasitas)

    shuttle.progres = sisa / durasi[shuttle.halte_index]
    shuttle.diperbarui_pada = sekarang
    shuttle.save(update_fields=['halte_index', 'progres', 'penumpang', 'diperbarui_pada'])
    return shuttle


def aturan_naik_turun(penumpang, indeks_halte, kapasitas):
    """
    Aturan sederhana di tiap halte:
    - sekitar seperempat penumpang turun,
    - naik 2 sampai 5 orang tergantung halte (pola berulang di rute),
    - tidak boleh melebihi kapasitas dan tidak boleh di bawah nol.
    """
    turun = penumpang // 4
    naik = 2 + indeks_halte % 4
    return max(0, min(kapasitas, penumpang - turun + naik))


def posisi_shuttle(shuttle, halte_list):
    """Koordinat shuttle dari keadaannya sekarang (di antara dua halte)."""
    n = len(halte_list)
    a = halte_list[shuttle.halte_index]
    b = halte_list[(shuttle.halte_index + 1) % n]
    p = shuttle.progres
    return {
        'lat': a.lat + (b.lat - a.lat) * p,
        'lng': a.lng + (b.lng - a.lng) * p,
        'halte_berikutnya': (shuttle.halte_index + 1) % n,
        'progres': p,
    }


def eta_ke_halte(shuttle, indeks_target, halte_list):
    """Detik sampai shuttle tiba di halte target: sisa segmen sekarang + segmen-segmen di depannya."""
    n = len(halte_list)
    durasi = durasi_segmen(halte_list)
    eta = (1 - shuttle.progres) * durasi[shuttle.halte_index]
    i = (shuttle.halte_index + 1) % n
    while i != indeks_target:
        eta += durasi[i]
        i = (i + 1) % n
    return round(eta)


def keramaian(shuttle):
    """Status keramaian dari jumlah penumpang: sepi (<40%), sedang (<80%), penuh."""
    rasio = shuttle.penumpang / shuttle.kapasitas
    if rasio < 0.4:
        status = 'sepi'
    elif rasio < 0.8:
        status = 'sedang'
    else:
        status = 'penuh'
    return {'jumlah': shuttle.penumpang, 'status': status}


LOKASI_ITB_JATINANGOR = (-6.9275, 107.7695)  # perkiraan pusat kampus
CUACA_CACHE_DETIK = 900  # data cuaca diambil ulang tiap 15 menit

KONDISI_CUACA = {
    0: 'Cerah',
    1: 'Cerah berawan',
    2: 'Berawan',
    3: 'Berawan tebal',
    45: 'Berkabut',
    48: 'Berkabut',
    51: 'Gerimis',
    53: 'Gerimis',
    55: 'Gerimis',
    61: 'Hujan ringan',
    63: 'Hujan',
    65: 'Hujan lebat',
    80: 'Hujan lokal',
    81: 'Hujan lokal',
    82: 'Hujan lebat',
    95: 'Badai petir',
    96: 'Badai petir',
    99: 'Badai petir',
}


def ambil_cuaca():
    """
    Cuaca dari Open-Meteo (gratis, tanpa API key). Hasilnya disimpan di cache 15 menit.
    Kalau gagal diambil (misal tidak ada internet), dipakai data tiruan.
    """
    data = cache.get('cuaca_itb')
    if data:
        return data
    try:
        lat, lng = LOKASI_ITB_JATINANGOR
        url = (
            'https://api.open-meteo.com/v1/forecast'
            f'?latitude={lat}&longitude={lng}'
            '&current=temperature_2m,weather_code'
            '&hourly=precipitation_probability'
            '&forecast_days=1&timezone=Asia%2FJakarta'
        )
        with urllib.request.urlopen(url, timeout=5) as respon:
            d = json.load(respon)
        waktu_sekarang = d['current']['time']
        jam = d['hourly']['time']
        idx = jam.index(waktu_sekarang) if waktu_sekarang in jam else 0
        peluang = d['hourly']['precipitation_probability'][idx]
        kode = d['current']['weather_code']
        data = {
            'kondisi': KONDISI_CUACA.get(kode, 'Tidak diketahui'),
            'suhu_c': round(d['current']['temperature_2m']),
            'peluang_hujan': peluang,
            'saran': (
                'Bawa payung, peluang hujan tinggi.' if peluang >= 50
                else 'Aman tanpa payung. Bawa payung jika peluang hujan di atas 50%.'
            ),
        }
        cache.set('cuaca_itb', data, CUACA_CACHE_DETIK)
        return data
    except Exception:
        return cuaca_tiruan()


def cuaca_tiruan():
    """Data cuaca tiruan, dipakai hanya kalau API cuaca tidak bisa diakses."""
    return {
        'kondisi': 'Cerah berawan',
        'suhu_c': 29,
        'peluang_hujan': 20,
        'saran': 'Aman tanpa payung. Bawa payung jika peluang hujan di atas 50%.',
    }
