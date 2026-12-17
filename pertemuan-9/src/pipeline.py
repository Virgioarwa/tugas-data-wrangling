"""pipeline.py - data wrangling toko 2025 (Pertemuan 12).

Jalankan dari folder pertemuan-9:  python src/pipeline.py
Semua parameter dibaca dari config.json di folder pertemuan-9,
jadi tidak ada nama file/folder yang hard-coded di kode ini.
"""
import hashlib
import json
import logging
import sys
from pathlib import Path

import pandas as pd

# Folder pertemuan-9 (induk folder src/), supaya pipeline jalan
# dari folder mana pun, tidak tergantung folder kerja terminal.
BASE = Path(__file__).resolve().parents[1]
CFG = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
MENTAH, BERSIH = BASE / CFG["dir_mentah"], BASE / CFG["dir_bersih"]

logging.basicConfig(
    level=logging.INFO, format="%(levelname)s | %(message)s",
    handlers=[logging.FileHandler(BASE / "pipeline.log", mode="w", encoding="utf-8"),
              logging.StreamHandler(sys.stdout)])
log = logging.getLogger("toko2025")

PETA_KOTA = {"Tegal": "Kota Tegal", "Slawi": "Slawi Kab. Tegal",
             "Brebes": "Brebes", "Online": "Online"}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def baca():
    sumber = CFG["berkas_sumber"]
    trx = pd.read_csv(MENTAH / sumber["transaksi"], parse_dates=["tanggal"])
    plg = pd.read_csv(MENTAH / sumber["pelanggan"])
    prd = pd.read_csv(MENTAH / sumber["produk"])
    for nama in [sumber["transaksi"], sumber["pelanggan"], sumber["produk"]]:
        log.info("sumber %-32s sha256=%s", nama, sha256(MENTAH / nama))
    return trx, plg, prd


def bersihkan(trx, plg, prd):
    df = trx.copy()
    # Kunci unik: 22 id_trx dipakai 2x untuk transaksi berbeda,
    # jadi tidak ada baris dibuang, kemunculan ke-2 diberi akhiran -DUP2.
    urutan = df.groupby("id_trx").cumcount() + 1
    df["id_trx_unik"] = df["id_trx"] + urutan.map(
        lambda n: "" if n == 1 else f"-DUP{n}")
    log.info("T1 id_trx ganda diberi kunci unik : %d", (urutan > 1).sum())

    df["cabang"] = df["cabang"].str.strip().str.upper()
    df["nama_cabang"] = df["cabang"].map(CFG["peta_cabang"])
    df["kota"] = df["nama_cabang"].map(PETA_KOTA)

    # Harga negatif = salah tanda (|harga| sama dengan harga katalog),
    # dikoreksi; jumlah negatif dipertahankan sebagai retur.
    df["harga_dikoreksi"] = df["harga"] < 0
    df["harga"] = df["harga"].abs()
    df["is_retur"] = df["jumlah"] < 0
    df["nilai"] = df["jumlah"] * df["harga"]
    log.info("T4 harga dikoreksi               : %d", df["harga_dikoreksi"].sum())
    log.info("   baris retur dipertahankan     : %d", df["is_retur"].sum())

    # Kolom bayar = nominal rupiah; metode bayar ada di kolom pembayaran.
    df["pembayaran"] = (df["pembayaran"].str.strip().str.upper()
                        .map(CFG["peta_bayar"]))

    valid = (df["nama_cabang"].notna() & df["pembayaran"].notna()
             & df["pelanggan"].isin(plg["id_pelanggan"])
             & df["produk"].isin(prd["nama_produk"]))
    log.info("T6 baris dikarantina             : %d", (~valid).sum())
    return df[valid].copy(), df[~valid].copy()


def integrasi(df, plg, prd):
    df = df.merge(prd[["nama_produk", "id_produk", "kategori", "harga_jual"]],
                  left_on="produk", right_on="nama_produk",
                  how="left", validate="m:1").drop(columns="nama_produk")
    df = df.merge(plg[["id_pelanggan", "segmen", "total_belanja_bersih"]],
                  left_on="pelanggan", right_on="id_pelanggan",
                  how="left", validate="m:1").drop(columns="id_pelanggan")
    df["jenis_pembeli"] = df["segmen"].notna().map({True: "Anggota", False: "Umum"})
    df["ukuran"] = pd.cut(df["nilai"], bins=[-float("inf"), 0, 100_000, 500_000, float("inf")],
                          labels=["Retur", "Kecil", "Sedang", "Besar"], right=False)
    kolom = ["id_trx_unik", "id_trx", "tanggal", "cabang", "nama_cabang", "kota",
             "pelanggan", "jenis_pembeli", "segmen", "produk", "kategori",
             "jumlah", "harga", "harga_dikoreksi", "is_retur", "nilai", "bayar",
             "pembayaran", "ukuran", "harga_jual", "total_belanja_bersih", "id_produk"]
    return df[kolom]


def ringkasan(terintegrasi, plg):
    ambang = CFG["ambang_segmen"]
    belanja = plg.copy()
    belanja["segmen"] = pd.cut(
        belanja["total_belanja_bersih"],
        bins=[-float("inf"), ambang["Reguler"], ambang["Utama"], float("inf")],
        labels=["Pemula", "Reguler", "Utama"], right=False)
    cabang_kategori = (terintegrasi.groupby(["nama_cabang", "kategori"])
                       .agg(transaksi=("id_trx_unik", "count"),
                            penjualan=("nilai", "sum"))
                       .reset_index()
                       .sort_values("penjualan", ascending=False))
    return belanja, cabang_kategori


def validasi(df):
    cek = {"id_trx_unik unik": df["id_trx_unik"].is_unique,
           f"tanggal {CFG['tahun']}": df["tanggal"].dt.year.eq(CFG["tahun"]).all(),
           "harga > 0": df["harga"].gt(0).all(),
           "nilai = jumlah x harga": df["nilai"].eq(df["jumlah"] * df["harga"]).all(),
           "tidak ada nilai kosong": df.notna().all().all()}
    for nama, lolos in cek.items():
        log.info("VALIDASI %-24s %s", nama, "LOLOS" if lolos else "GAGAL")
    if not all(cek.values()):
        raise ValueError("Validasi gagal; keluaran tidak disimpan.")


def main():
    log.info("Pipeline versi %s dimulai", CFG["versi"])
    trx, plg, prd = baca()
    bersih, karantina = bersihkan(trx, plg, prd)
    terintegrasi = integrasi(bersih, plg, prd)
    validasi(terintegrasi)
    belanja, cabang_kategori = ringkasan(terintegrasi, plg)

    BERSIH.mkdir(parents=True, exist_ok=True)
    keluaran = {CFG["berkas_hasil"]["penjualan_terintegrasi"]: terintegrasi,
                CFG["berkas_hasil"]["belanja_per_pelanggan"]: belanja,
                CFG["berkas_hasil"]["penjualan_per_cabang_kategori"]: cabang_kategori,
                CFG["berkas_hasil"].get("karantina", "pipeline_karantina.csv"): karantina}
    for nama, data in keluaran.items():
        data.to_csv(BERSIH / nama, index=False)
        log.info("keluaran %-40s %d baris sha256=%s",
                 nama, len(data), sha256(BERSIH / nama))
    log.info("total nilai bersih Rp%s", f"{terintegrasi['nilai'].sum():,}".replace(",", "."))


if __name__ == "__main__":
    main()
