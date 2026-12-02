import segno
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from . import logic
from .forms import RegisterForm
from .models import Halte, ItemPesanan, Kantin, Menu, PesanChat, Pesanan, Rating, Shuttle, User

# Template chat cepat (dari rancangan)
CHAT_CEPAT = ['Kurangi pedas', 'Tanpa bawang', 'Tolong cepat']


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Akun berhasil dibuat.')
            return redirect('menu')
    else:
        form = RegisterForm()
    return render(request, 'utilitas/register.html', {'form': form})


def _wajib_peran(request, peran):
    """Kembalikan None kalau user boleh, atau redirect kalau tidak."""
    if request.user.peran != peran:
        messages.error(request, 'Halaman ini tidak tersedia untuk peran kamu.')
        return redirect('menu')
    return None


def _boleh_lihat_pesanan(user, pesanan):
    return pesanan.user_id == user.pk or pesanan.kantin.owner_id == user.pk


# ---------- Mahasiswa: menu, pesan, pembayaran, batal, refund, rating ----------

@login_required
def dashboard(request):
    """Halaman utama sesuai sketsa: cuaca di atas, lalu kotak Kantin dan Shuttle."""
    return render(request, 'utilitas/dashboard.html', {'cuaca': logic.cuaca_tiruan()})


@login_required
def profil(request):
    return render(request, 'utilitas/profil.html')


@login_required
def menu_list(request):
    if request.user.peran == User.Peran.PENJUAL:
        return redirect('pesanan_kantin')

    kantin_list = Kantin.objects.filter(buka=True).prefetch_related('menu').order_by('nama')
    draft_list = (
        Pesanan.objects.filter(user=request.user, status=Pesanan.Status.DRAFT)
        .select_related('kantin')
        .prefetch_related('items__menu')
    )
    pesanan_aktif = (
        Pesanan.objects.filter(user=request.user)
        .exclude(status__in=[Pesanan.Status.DRAFT, Pesanan.Status.SELESAI])
        .select_related('kantin')
        .prefetch_related('items__menu')
    )
    pesanan_selesai = (
        Pesanan.objects.filter(user=request.user, status=Pesanan.Status.SELESAI, rating__isnull=True)
        .select_related('kantin')
    )
    return render(request, 'utilitas/menu_list.html', {
        'kantin_list': kantin_list,
        'draft_list': draft_list,
        'pesanan_aktif': pesanan_aktif,
        'pesanan_selesai': pesanan_selesai,
        'cuaca': logic.cuaca_tiruan(),
    })


@login_required
@require_POST
def pesan(request, kantin_id):
    redirect_lain = _wajib_peran(request, User.Peran.MAHASISWA)
    if redirect_lain:
        return redirect_lain

    kantin = get_object_or_404(Kantin, pk=kantin_id, buka=True)

    pilihan = []
    for menu in kantin.menu.filter(tersedia=True, stok__gt=0):
        try:
            jumlah = int(request.POST.get(f'qty_{menu.id}', 0) or 0)
        except ValueError:
            jumlah = 0
        if jumlah > 0:
            pilihan.append((menu, jumlah))

    if not pilihan:
        messages.error(request, 'Pilih minimal satu menu.')
        return redirect('menu')

    # Pesanan dibuat sebagai draft dulu, belum terkirim ke penjual
    pesanan = Pesanan.objects.create(user=request.user, kantin=kantin)
    for menu, jumlah in pilihan:
        ItemPesanan.objects.create(pesanan=pesanan, menu=menu, jumlah=jumlah)

    messages.success(request, f'Draft pesanan #{pesanan.pk} dibuat. Kirim untuk diproses penjual.')
    return redirect('menu')


@login_required
@require_POST
def kirim_pesanan(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.MAHASISWA)
    if redirect_lain:
        return redirect_lain

    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, user=request.user, status=Pesanan.Status.DRAFT)

    # Cek dan kurangi stok sekaligus. Kalau salah satu menu kurang, semua dibatalkan.
    with transaction.atomic():
        for item in pesanan.items.select_related('menu'):
            menu = Menu.objects.select_for_update().get(pk=item.menu_id)
            if not menu.tersedia or menu.stok < item.jumlah:
                messages.error(request, f'Stok {menu.nama} tidak cukup (sisa {menu.stok}).')
                return redirect('menu')
        for item in pesanan.items.all():
            Menu.objects.filter(pk=item.menu_id).update(stok=F('stok') - item.jumlah)

        pesanan.status = Pesanan.Status.MENUNGGU
        pesanan.save(update_fields=['status'])

    messages.success(request, f'Pesanan #{pesanan.pk} dikirim. Silakan bayar lewat QR di bawah.')
    return redirect('pesanan_detail', pesanan_id=pesanan.pk)


def _kembalikan_stok(pesanan):
    """Dipanggil saat pesanan dibatalkan atau ditolak, supaya stoknya kembali."""
    for item in pesanan.items.all():
        Menu.objects.filter(pk=item.menu_id).update(stok=F('stok') + item.jumlah)


@login_required
def receipt(request, pesanan_id):
    pesanan = get_object_or_404(
        Pesanan.objects.select_related('kantin', 'user').prefetch_related('items__menu'),
        pk=pesanan_id,
    )
    if not _boleh_lihat_pesanan(request.user, pesanan):
        messages.error(request, 'Pesanan ini bukan milik kamu.')
        return redirect('menu')
    return render(request, 'utilitas/receipt.html', {'pesanan': pesanan, 'total': pesanan.total})


@login_required
def pesanan_detail(request, pesanan_id):
    pesanan = get_object_or_404(
        Pesanan.objects.select_related('kantin', 'user').prefetch_related('items__menu'),
        pk=pesanan_id,
    )
    if not _boleh_lihat_pesanan(request.user, pesanan):
        messages.error(request, 'Pesanan ini bukan milik kamu.')
        return redirect('menu')

    total = pesanan.total
    # QR dinamis: isinya mengikuti total pesanan (simulasi tagihan, tanpa payment gateway)
    qr = segno.make(f'KANTIN:{pesanan.kantin_id}|PESANAN:{pesanan.pk}|TOTAL:{total}', error='m')

    return render(request, 'utilitas/pesanan_detail.html', {
        'pesanan': pesanan,
        'total': total,
        'qr_svg': mark_safe(qr.svg_inline(scale=4)),
        'estimasi_menit': logic.estimasi_selesai_menit(pesanan),
        'chat': pesanan.chat.select_related('pengirim').all(),
        'chat_cepat': CHAT_CEPAT,
        'adalah_mahasiswa': request.user.peran == User.Peran.MAHASISWA,
        'refund_status_choices': Pesanan.Refund.choices,
    })


@login_required
@require_POST
def bayar_simulasi(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.MAHASISWA)
    if redirect_lain:
        return redirect_lain
    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, user=request.user)
    pesanan.dibayar = True
    pesanan.save(update_fields=['dibayar'])
    messages.success(request, 'Pembayaran simulasi tercatat.')
    return redirect('pesanan_detail', pesanan_id=pesanan.pk)


@login_required
@require_POST
def batalkan_pesanan(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.MAHASISWA)
    if redirect_lain:
        return redirect_lain
    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, user=request.user)
    if pesanan.bisa_dibatalkan:
        pesanan.status = Pesanan.Status.DIBATALKAN
        pesanan.save(update_fields=['status'])
        _kembalikan_stok(pesanan)
        messages.success(request, 'Pesanan dibatalkan.')
    else:
        messages.error(request, 'Pesanan hanya bisa dibatalkan sebelum kantin menerimanya.')
    return redirect('pesanan_detail', pesanan_id=pesanan.pk)


@login_required
@require_POST
def minta_refund(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.MAHASISWA)
    if redirect_lain:
        return redirect_lain
    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, user=request.user)
    boleh = pesanan.dibayar and pesanan.status in [Pesanan.Status.DIBATALKAN, Pesanan.Status.DITOLAK]
    if boleh and pesanan.refund_status == Pesanan.Refund.TIDAK_ADA:
        pesanan.refund_status = Pesanan.Refund.DIMINTA
        pesanan.save(update_fields=['refund_status'])
        messages.success(request, 'Permintaan refund dikirim ke kantin.')
    else:
        messages.error(request, 'Refund hanya bisa diminta untuk pesanan yang sudah dibayar lalu dibatalkan atau ditolak.')
    return redirect('pesanan_detail', pesanan_id=pesanan.pk)


@login_required
@require_POST
def beri_rating(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.MAHASISWA)
    if redirect_lain:
        return redirect_lain
    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, user=request.user, status=Pesanan.Status.SELESAI)
    try:
        nilai = int(request.POST.get('nilai', 0))
    except ValueError:
        nilai = 0
    if 1 <= nilai <= 5 and not hasattr(pesanan, 'rating'):
        Rating.objects.create(
            pesanan=pesanan,
            nilai=nilai,
            komentar=request.POST.get('komentar', '')[:300],
        )
        messages.success(request, 'Terima kasih atas penilaiannya.')
    else:
        messages.error(request, 'Nilai harus 1 sampai 5.')
    return redirect('menu')


# ---------- Chat per pesanan ----------

@login_required
@require_POST
def kirim_chat(request, pesanan_id):
    pesanan = get_object_or_404(Pesanan.objects.select_related('kantin'), pk=pesanan_id)
    if not _boleh_lihat_pesanan(request.user, pesanan):
        return redirect('menu')
    isi = request.POST.get('isi', '').strip()[:200]
    if isi:
        PesanChat.objects.create(pesanan=pesanan, pengirim=request.user, isi=isi)
    return redirect('pesanan_detail', pesanan_id=pesanan.pk)


# ---------- Penjual: pesanan, status, refund, menu, cadangan ----------

@login_required
def pesanan_kantin(request):
    redirect_lain = _wajib_peran(request, User.Peran.PENJUAL)
    if redirect_lain:
        return redirect_lain

    # Draft belum dikirim mahasiswa, jadi tidak ditampilkan ke penjual
    pesanan_list = (
        Pesanan.objects.filter(kantin__owner=request.user)
        .exclude(status=Pesanan.Status.DRAFT)
        .select_related('user', 'kantin')
        .prefetch_related('items__menu')
    )
    kantin_saya = Kantin.objects.filter(owner=request.user)
    menu_saya = Menu.objects.filter(kantin__owner=request.user)
    return render(request, 'utilitas/pesanan_kantin.html', {
        'pesanan_list': pesanan_list,
        'status_choices': [c for c in Pesanan.Status.choices if c[0] != Pesanan.Status.DRAFT],
        'kantin_saya': kantin_saya,
        'menu_saya': menu_saya,
    })


@login_required
@require_POST
def ubah_status(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.PENJUAL)
    if redirect_lain:
        return redirect_lain

    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, kantin__owner=request.user)
    status = request.POST.get('status')
    if status in Pesanan.Status.values and status != Pesanan.Status.DRAFT:
        # Pesanan yang ditolak mengembalikan stoknya, asal belum pernah ditolak sebelumnya
        if status == Pesanan.Status.DITOLAK and pesanan.status != Pesanan.Status.DITOLAK:
            _kembalikan_stok(pesanan)
        pesanan.status = status
        pesanan.save(update_fields=['status'])
        messages.success(request, f'Status pesanan #{pesanan.pk} diubah.')
    return redirect('pesanan_kantin')


@login_required
@require_POST
def atur_stok(request, menu_id):
    redirect_lain = _wajib_peran(request, User.Peran.PENJUAL)
    if redirect_lain:
        return redirect_lain
    menu = get_object_or_404(Menu, pk=menu_id, kantin__owner=request.user)
    try:
        menu.stok = max(0, int(request.POST.get('stok', 0)))
        menu.save(update_fields=['stok'])
        messages.success(request, f'Stok {menu.nama} jadi {menu.stok}.')
    except ValueError:
        messages.error(request, 'Stok harus angka.')
    return redirect('pesanan_kantin')


@login_required
@require_POST
def putuskan_refund(request, pesanan_id):
    redirect_lain = _wajib_peran(request, User.Peran.PENJUAL)
    if redirect_lain:
        return redirect_lain
    pesanan = get_object_or_404(Pesanan, pk=pesanan_id, kantin__owner=request.user)
    if pesanan.refund_status == Pesanan.Refund.DIMINTA:
        setuju = request.POST.get('setuju') == '1'
        pesanan.refund_status = Pesanan.Refund.DISETUJUI if setuju else Pesanan.Refund.DITOLAK
        pesanan.save(update_fields=['refund_status'])
        messages.success(request, f'Refund pesanan #{pesanan.pk} {pesanan.get_refund_status_display().lower()}.')
    return redirect('pesanan_kantin')


@login_required
@require_POST
def tandai_menu(request, menu_id):
    redirect_lain = _wajib_peran(request, User.Peran.PENJUAL)
    if redirect_lain:
        return redirect_lain
    menu = get_object_or_404(Menu, pk=menu_id, kantin__owner=request.user)
    menu.tersedia = not menu.tersedia
    menu.save(update_fields=['tersedia'])
    messages.success(request, f'{menu.nama} sekarang {"tersedia" if menu.tersedia else "habis"}.')
    return redirect('pesanan_kantin')


@login_required
@require_POST
def atur_cadangan(request, kantin_id):
    redirect_lain = _wajib_peran(request, User.Peran.PENJUAL)
    if redirect_lain:
        return redirect_lain
    kantin = get_object_or_404(Kantin, pk=kantin_id, owner=request.user)
    try:
        kantin.waktu_cadangan = max(0, min(60, int(request.POST.get('waktu_cadangan', 5))))
        kantin.save(update_fields=['waktu_cadangan'])
        messages.success(request, 'Waktu cadangan diperbarui.')
    except ValueError:
        messages.error(request, 'Masukkan angka menit.')
    return redirect('pesanan_kantin')


# ---------- Shuttle, peta, cuaca, dan status untuk notifikasi ----------

@login_required
def shuttle_page(request):
    return render(request, 'utilitas/shuttle.html', {'cuaca': logic.cuaca_tiruan()})


@login_required
def shuttle_data(request):
    halte_list = list(Halte.objects.all())
    if not halte_list:
        return JsonResponse({'halte': [], 'shuttle': [], 'terdekat': None})

    try:
        lat = float(request.GET.get('lat', halte_list[0].lat))
        lng = float(request.GET.get('lng', halte_list[0].lng))
    except ValueError:
        lat, lng = halte_list[0].lat, halte_list[0].lng

    halte_dekat = logic.halte_terdekat(lat, lng, halte_list)
    indeks_dekat = halte_list.index(halte_dekat)

    # Alur: Perbarui data -> hitung estimasi tiap shuttle -> tampilkan yang tercepat
    shuttle_info = []
    for shuttle in Shuttle.objects.all():
        logic.perbarui_shuttle(shuttle, halte_list)
        posisi = logic.posisi_shuttle(shuttle, halte_list)
        ramai = logic.keramaian(shuttle)
        eta = logic.eta_ke_halte(shuttle, indeks_dekat, halte_list)
        dari = halte_list[shuttle.halte_index]
        ke = halte_list[(shuttle.halte_index + 1) % len(halte_list)]
        shuttle_info.append({
            'nama': shuttle.nama,
            'lat': posisi['lat'],
            'lng': posisi['lng'],
            # Keadaan segmen sekarang, supaya browser bisa menggerakkan marker sendiri (live)
            'segmen': {
                'dari': {'lat': dari.lat, 'lng': dari.lng},
                'ke': {'lat': ke.lat, 'lng': ke.lng},
                'progres': shuttle.progres,
                'durasi_detik': logic.durasi_segmen(halte_list)[shuttle.halte_index],
            },
            'keramaian': ramai['status'],
            'penumpang': ramai['jumlah'],
            'kapasitas': shuttle.kapasitas,
            'eta_detik': eta,
            'hampir_tiba': eta <= logic.HAMPIR_TIBA_DETIK,
        })

    # Hanya satu shuttle yang diprediksi: yang paling cepat tiba di halte terdekat
    tercepat = min(shuttle_info, key=lambda s: s['eta_detik']) if shuttle_info else None
    for info in shuttle_info:
        info['tercepat'] = info is tercepat

    return JsonResponse({
        'halte': [{'nama': h.nama, 'lat': h.lat, 'lng': h.lng} for h in halte_list],
        'terdekat': {'nama': halte_dekat.nama, 'lat': halte_dekat.lat, 'lng': halte_dekat.lng},
        'shuttle': shuttle_info,
        'tercepat': tercepat,
    })


@login_required
def status_saya(request):
    """Dipanggil berkala dari halaman menu untuk notifikasi pesanan siap."""
    data = list(
        Pesanan.objects.filter(user=request.user)
        .exclude(status=Pesanan.Status.DRAFT)
        .values('pk', 'status')
    )
    return JsonResponse({'pesanan': data})
