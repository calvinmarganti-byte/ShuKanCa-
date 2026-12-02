from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


# Domain email yang diizinkan per peran. Penjual bebas username, asal berakhiran @gmail.com.
DOMAIN_WAJIB = {
    'mahasiswa': '@mahasiswa.itb.ac.id',
    'penjual': '@gmail.com',
}


class UserManager(BaseUserManager):
    use_in_migrations = True
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email wajib diisi')
        email = self.normalize_email(email)
        peran = extra_fields.get('peran', 'mahasiswa')
        if not email.endswith(DOMAIN_WAJIB[peran]):
            raise ValueError(f'Email {peran} harus berakhiran {DOMAIN_WAJIB[peran]}')
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    #penggunaan pernyataan "not" jauh lebih praktis daripada menggunakan pernyataan !=

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('peran', User.Peran.PENJUAL)
        return self.create_user(email, password, **extra_fields)
#Di bagian ini, sebuah model UserManager dibuat dengan ketentuan bahwa user harus memiliki 
#email ITB (@mahasiswa.itb.ac.id atau @itb.ac.id), sementara untuk penjual kantin, cukup @gmail.com aja. 

class User(AbstractUser):
    class Peran(models.TextChoices):
        MAHASISWA = 'mahasiswa', 'Mahasiswa'
        PENJUAL = 'penjual', 'Penjual'

    username = None
    email = models.EmailField(unique=True)
    peran = models.CharField(max_length=20, choices=Peran.choices, default=Peran.MAHASISWA)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UserManager()

    def clean(self):
        super().clean()
        domain_wajib = DOMAIN_WAJIB[self.peran]
        if not self.email.endswith(domain_wajib):
            raise ValidationError({'email': f'Email {self.peran} harus berakhiran {domain_wajib}'})

    def __str__(self):
        return self.email


class Kantin(models.Model):
    nama = models.CharField(max_length=100)
    lokasi = models.CharField(max_length=200)
    buka = models.BooleanField(default=True)
    waktu_cadangan = models.PositiveSmallIntegerField(
        default=5,
        help_text='Menit tambahan untuk estimasi, bisa diatur penjual',
    )
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='kantin_milik',
        limit_choices_to={'peran': User.Peran.PENJUAL},
    )

    class Meta:
        ordering = ['nama']

    def __str__(self):
        return self.nama


class Menu(models.Model):
    kantin = models.ForeignKey(Kantin, on_delete=models.CASCADE, related_name='menu')
    nama = models.CharField(max_length=100)
    harga = models.PositiveIntegerField(help_text='Dalam rupiah')
    waktu_masak = models.PositiveSmallIntegerField(help_text='Dalam menit')
    tersedia = models.BooleanField(default=True)
    stok = models.PositiveIntegerField(default=0, help_text='Porsi yang masih bisa dipesan')

    class Meta:
        ordering = ['nama']

    def __str__(self):
        return f'{self.nama} ({self.kantin})'


class Pesanan(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        MENUNGGU = 'menunggu', 'Menunggu diterima'
        DITERIMA = 'diterima', 'Diterima'
        DIMASAK = 'dimasak', 'Dimasak'
        SIAP = 'siap', 'Siap diambil'
        SELESAI = 'selesai', 'Selesai'
        DITOLAK = 'ditolak', 'Ditolak'
        DIBATALKAN = 'dibatalkan', 'Dibatalkan'

    class Refund(models.TextChoices):
        TIDAK_ADA = 'tidak_ada', 'Tidak ada'
        DIMINTA = 'diminta', 'Diminta'
        DISETUJUI = 'disetujui', 'Disetujui'
        DITOLAK = 'ditolak', 'Ditolak'

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='pesanan',
        limit_choices_to={'peran': User.Peran.MAHASISWA},
    )
    kantin = models.ForeignKey(Kantin, on_delete=models.CASCADE, related_name='pesanan')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    dibayar = models.BooleanField(default=False, help_text='Pembayaran simulasi lewat QR')
    refund_status = models.CharField(
        max_length=20,
        choices=Refund.choices,
        default=Refund.TIDAK_ADA,
    )
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-dibuat_pada']

    def __str__(self):
        return f'Pesanan #{self.pk} - {self.user}'

    @property
    def total(self):
        return sum(item.subtotal for item in self.items.all())

    @property
    def bisa_dibatalkan(self):
        return self.status == self.Status.MENUNGGU


class ItemPesanan(models.Model):
    pesanan = models.ForeignKey(Pesanan, on_delete=models.CASCADE, related_name='items')
    menu = models.ForeignKey(Menu, on_delete=models.PROTECT, related_name='item_pesanan')
    jumlah = models.PositiveIntegerField(default=1)
    harga_satuan = models.PositiveIntegerField(
        editable=False,
        help_text='Disalin dari harga menu saat pesanan dibuat',
    )

    def save(self, *args, **kwargs):
        if self.harga_satuan is None:
            self.harga_satuan = self.menu.harga
        super().save(*args, **kwargs)

    def clean(self):
        if self.menu_id and self.pesanan_id and self.menu.kantin_id != self.pesanan.kantin_id:
            raise ValidationError('Menu harus berasal dari kantin yang sama dengan pesanan.')

    @property
    def subtotal(self):
        return self.jumlah * self.harga_satuan

    def __str__(self):
        return f'{self.jumlah}x {self.menu.nama}'


class Rating(models.Model):
    pesanan = models.OneToOneField(Pesanan, on_delete=models.CASCADE, related_name='rating')
    nilai = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    komentar = models.CharField(max_length=300, blank=True)
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.nilai}/5 untuk pesanan #{self.pesanan_id}'


class PesanChat(models.Model):
    pesanan = models.ForeignKey(Pesanan, on_delete=models.CASCADE, related_name='chat')
    pengirim = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pesan_chat')
    isi = models.CharField(max_length=200)
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['dibuat_pada']

    def __str__(self):
        return f'{self.pengirim}: {self.isi}'


class Halte(models.Model):
    nama = models.CharField(max_length=100)
    lat = models.FloatField()
    lng = models.FloatField()
    urutan = models.PositiveSmallIntegerField(
        unique=True,
        help_text='Urutan halte di rute shuttle, mulai dari 0',
    )

    class Meta:
        ordering = ['urutan']

    def __str__(self):
        return self.nama


class Shuttle(models.Model):
    # Simulasi: bukan GPS sungguhan. Keadaan shuttle disimpan dan diperbarui oleh logic.py.
    nama = models.CharField(max_length=50)
    kapasitas = models.PositiveSmallIntegerField(default=30)
    penumpang = models.PositiveSmallIntegerField(default=0)
    halte_index = models.PositiveSmallIntegerField(
        default=0,
        help_text='Shuttle sedang menuju halte berikutnya dari halte ini (urutan di Halte)',
    )
    progres = models.FloatField(default=0, help_text='0 sampai 1, jarak tempuh ke halte berikutnya')
    diperbarui_pada = models.FloatField(default=0, help_text='Waktu terakhir keadaan diperbarui (epoch)')

    def __str__(self):
        return self.nama
