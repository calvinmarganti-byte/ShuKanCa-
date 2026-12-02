from django import forms 
from django.contrib import admin

from .models import Halte, ItemPesanan, Kantin, Menu, PesanChat, Pesanan, Rating, Shuttle, User


class UserForm(forms.ModelForm):
    # Password ditulis di form terpisah supaya disimpan dengan hash (set_password).
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        help_text='Kosongkan jika tidak ingin mengubah password.',
    )

    class Meta:
        model = User
        fields = ('email', 'peran', 'is_active', 'is_staff', 'is_superuser')

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data['password']:
            user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    form = UserForm
    list_display = ('email', 'peran', 'is_staff')
    list_filter = ('peran',)
    search_fields = ('email',)


class MenuInline(admin.TabularInline):
    model = Menu
    extra = 1


@admin.register(Kantin)
class KantinAdmin(admin.ModelAdmin):
    list_display = ('nama', 'lokasi', 'buka', 'owner')
    list_filter = ('buka',)
    inlines = [MenuInline]


@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ('nama', 'kantin', 'harga', 'waktu_masak', 'stok', 'tersedia')
    list_filter = ('kantin', 'tersedia')


class ItemPesananInline(admin.TabularInline):
    model = ItemPesanan
    extra = 0
    readonly_fields = ('harga_satuan',)


@admin.register(Pesanan)
class PesananAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'kantin', 'status', 'dibuat_pada')
    list_filter = ('status', 'kantin')
    inlines = [ItemPesananInline]


@admin.register(Halte)
class HalteAdmin(admin.ModelAdmin):
    list_display = ('urutan', 'nama', 'lat', 'lng')
    ordering = ('urutan',)


@admin.register(Shuttle)
class ShuttleAdmin(admin.ModelAdmin):
    list_display = ('nama', 'kapasitas', 'penumpang', 'halte_index', 'progres')


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ('pesanan', 'nilai', 'dibuat_pada')


@admin.register(PesanChat)
class PesanChatAdmin(admin.ModelAdmin):
    list_display = ('pesanan', 'pengirim', 'isi', 'dibuat_pada')
