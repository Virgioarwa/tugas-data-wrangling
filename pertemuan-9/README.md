# Pertemuan 9 — Pelabelan dan Integrasi Data

Dataset toko 2025 (612 transaksi, 150 pelanggan, 7 produk) — dipakai untuk
Wrangling Pertemuan 9, dikerjakan langsung di Colab.

## File data

| File | Isi |
| --- | --- |
| `data/data_transaksi_mentah_2025.csv` | 612 baris transaksi **mentah** (apa adanya: 22 `id_trx` dipakai 2x, 18 harga negatif, 19 jumlah negatif) |
| `data/data_pelanggan_2025.csv` | 150 pelanggan, **diturunkan dari transaksi** |
| `data/data_produk_2025.csv` | 7 produk, **diturunkan dari transaksi** |

## Cara tabel turunan dibuat (dari transaksi saja)

**Pelanggan** (`data_pelanggan_2025.csv`): `cabang_terdaftar` = cabang tersering
pelanggan; `tanggal_daftar` = tanggal transaksi pertama pelanggan di 2025;
`total_belanja_bersih` = jumlah × |harga|; `segmen` dari total belanja bersih
(Utama ≥ Rp500.000, Reguler ≥ Rp200.000, Pemula < Rp200.000).
Yang tidak ada di transaksi tidak bisa diturunkan: nama, kota domisili, dan
jenis kelamin pelanggan.

**Produk** (`data_produk_2025.csv`): `id_produk` baru (PRD-001 s.d. PRD-007,
urut abjad nama); `kategori` dari aturan nama produk (Beras/Minyak/Gula →
Sembako, Mie → Makanan Instan, Kopi/Teh/Susu → Minuman & Susu);
`harga_jual` = harga tersering setelah koreksi tanda. Harga modal dan
supplier tidak ada di transaksi, jadi tidak diturunkan.

## Pakai di Colab (tanpa password, gratis)

```python
BASE = "https://raw.githubusercontent.com/Virgioarwa/tugas-data-wrangling/main/pertemuan-9/data/"
trx = pd.read_csv(BASE + "data_transaksi_mentah_2025.csv", parse_dates=["tanggal"])
plg = pd.read_csv(BASE + "data_pelanggan_2025.csv")
prd = pd.read_csv(BASE + "data_produk_2025.csv")
```

## Hasil integrasi

- Total mentah (kolom `bayar`): Rp136.077.000 → total bersih: **Rp146.067.000**
  (selisih Rp9.990.000 dari koreksi 18 harga negatif).
- Segmen belanja 2025: Utama 105, Reguler 34, Pemula 11 pelanggan.
- Penjualan per cabang: Tegal Rp54.938.000, Slawi Rp44.408.500,
  Brebes Rp23.486.500, Online Rp23.234.000.
