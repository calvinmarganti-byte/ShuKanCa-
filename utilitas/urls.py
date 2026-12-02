from django.urls import path

from . import views

urlpatterns = [
    path('daftar/', views.register, name='register'),
    path('', views.dashboard, name='dashboard'),
    path('profil/', views.profil, name='profil'),
    path('menu/', views.menu_list, name='menu'),
    path('pesan/<int:kantin_id>/', views.pesan, name='pesan'),
    path('pesanan/<int:pesanan_id>/', views.pesanan_detail, name='pesanan_detail'),
    path('pesanan/<int:pesanan_id>/kirim/', views.kirim_pesanan, name='kirim_pesanan'),
    path('pesanan/<int:pesanan_id>/bayar/', views.bayar_simulasi, name='bayar_simulasi'),
    path('pesanan/<int:pesanan_id>/receipt/', views.receipt, name='receipt'),
    path('pesanan/<int:pesanan_id>/batal/', views.batalkan_pesanan, name='batalkan_pesanan'),
    path('pesanan/<int:pesanan_id>/refund/', views.minta_refund, name='minta_refund'),
    path('pesanan/<int:pesanan_id>/rating/', views.beri_rating, name='beri_rating'),
    path('pesanan/<int:pesanan_id>/chat/', views.kirim_chat, name='kirim_chat'),
    path('penjual/pesanan/', views.pesanan_kantin, name='pesanan_kantin'),
    path('penjual/pesanan/<int:pesanan_id>/status/', views.ubah_status, name='ubah_status'),
    path('penjual/pesanan/<int:pesanan_id>/refund/', views.putuskan_refund, name='putuskan_refund'),
    path('penjual/menu/<int:menu_id>/habis/', views.tandai_menu, name='tandai_menu'),
    path('penjual/menu/<int:menu_id>/stok/', views.atur_stok, name='atur_stok'),
    path('penjual/kantin/<int:kantin_id>/cadangan/', views.atur_cadangan, name='atur_cadangan'),
    path('shuttle/', views.shuttle_page, name='shuttle'),
    path('shuttle/data/', views.shuttle_data, name='shuttle_data'),
    path('status/', views.status_saya, name='status_saya'),
]
