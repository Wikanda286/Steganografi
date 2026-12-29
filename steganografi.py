import math
import os
import struct
import sys
import wave

try:
    from PIL import Image
except ImportError:
    sys.exit("Butuh Pillow. Jalankan dulu:  pip install pillow")

PESAN_BAWAAN = "APA"
FOTO_ASLI = "foto_asli.png"
FOTO_STEGO = "foto_stego_hasil.png"
AUDIO_ASLI = "suara_asli.wav"
AUDIO_STEGO = "suara_stego_hasil.wav"
X0, Y0 = 300, 160
MULAI = 0
MAKS_HURUF = 8
LEBAR = 72


class Tampilan:
    def __init__(self, pakai_jeda):
        self.pakai_jeda = pakai_jeda and sys.stdin.isatty()

    def judul(self, teks):
        print("\n" + "=" * LEBAR)
        print(teks)
        print("=" * LEBAR)

    def sub(self, teks):
        print("\n--- " + teks)

    def teks(self, teks=""):
        print(teks)

    def jeda(self):
        if self.pakai_jeda:
            input("\n[Tekan Enter untuk lanjut] ")


def tampil_kode(kode, ui):
    ui.teks("\n  KODE PYTHON (inilah yang dijalankan komputer):")
    ui.teks("  +" + "-" * (LEBAR - 4))
    for baris in kode.strip("\n").split("\n"):
        ui.teks("  | " + baris)
    ui.teks("  +" + "-" * (LEBAR - 4))


def jalankan(kode, ns, ui):
    tampil_kode(kode, ui)
    ui.teks("  Keluaran kode:")
    exec(compile(kode, "<kode-demo>", "exec"), ns)


def biner(nilai, lebar):
    return format(nilai & ((1 << lebar) - 1), "0{}b".format(lebar))


def foto_ke_angka(path_foto, x0, y0, n_bit):
    im = Image.open(path_foto).convert("RGB")
    lebar_img, tinggi_img = im.size
    n_piksel = math.ceil(n_bit / 3)
    if x0 + n_piksel > lebar_img or y0 >= tinggi_img:
        return im, None, None
    piksel = [im.getpixel((x0 + i, y0)) for i in range(n_piksel)]
    angka = []
    for r, g, b in piksel:
        angka.extend([r, g, b])
    return im, piksel, angka[:n_bit]


def angka_ke_foto(im, piksel_asli, angka_baru, x0, y0, path_keluaran):
    stego = im.copy()
    for p, rgb_asli in enumerate(piksel_asli):
        rgb = list(rgb_asli)
        potong = angka_baru[p * 3:(p + 1) * 3]
        rgb[:len(potong)] = potong
        stego.putpixel((x0 + p, y0), tuple(rgb))
    stego.save(path_keluaran)


def audio_ke_angka(path_audio, mulai, n_bit):
    with wave.open(path_audio) as w:
        params = w.getparams()
        total = w.getnframes()
        laju = w.getframerate()
        lebar_byte = w.getsampwidth()
        kanal = w.getnchannels()
        if lebar_byte != 2 or kanal != 1:
            return None, None, None, None
        data_mentah = w.readframes(total)
        semua_sampel = list(struct.unpack("<%dh" % total, data_mentah))
    if mulai + n_bit > len(semua_sampel):
        return params, laju, semua_sampel, None
    sampel_terpilih = semua_sampel[mulai:mulai + n_bit]
    return params, laju, semua_sampel, sampel_terpilih


def angka_ke_audio(params, semua_sampel, sampel_baru, mulai, path_keluaran):
    stego = list(semua_sampel)
    stego[mulai:mulai + len(sampel_baru)] = sampel_baru
    with wave.open(path_keluaran, "wb") as w:
        w.setparams(params)
        w.writeframes(struct.pack("<%dh" % len(stego), *stego))


def tabel_pengurangan(angka, lebar, ui):
    ui.teks("  {:>7} {:>8} {:>5} {:>9}".format("Bobot", "Sisa", "Bit", "Sisa baru"))
    sisa, hasil = angka, ""
    for k in range(lebar - 1, -1, -1):
        b = 1 << k
        bit = 1 if sisa >= b else 0
        baru = sisa - b if bit else sisa
        ui.teks("  {:>7} {:>8} {:>5} {:>9}".format(b, sisa, bit, baru))
        hasil += str(bit)
        sisa = baru
    ui.teks("  Hasil biner: " + hasil)


def nama_angka(i):
    p, k = divmod(i, 3)
    return "P{}-{}".format(p + 1, "RGB"[k])


def langkah1(pesan, ui):
    ns = {}
    ui.judul('LANGKAH 1: Pesan "{}" menjadi {} bit (dipakai untuk foto dan audio)'.format(pesan, len(pesan) * 8))
    ui.teks(
        "Komputer menyimpan huruf sebagai nomor (kode ASCII): A = 65, P = 80.\n"
        "Nomor itu ditulis dalam 8 bit, sama seperti angka warna foto.\n"
        "{} huruf x 8 bit = {} bit pesan.".format(len(pesan), len(pesan) * 8)
    )
    kode = (
        "pesan = {!r}\n"
        'deret = ""\n'
        "for huruf in pesan:\n"
        "    kode = ord(huruf)\n"
        '    deret += format(kode, "08b")\n'
        "bit_pesan = [int(b) for b in deret]\n"
        "print(deret)"
    ).format(pesan)
    jalankan(kode, ns, ui)

    ui.sub("Huruf -> kode ASCII -> biner 8 bit")
    ui.teks("  {:>8} {:>7} {:>7}   {}".format("Huruf ke", "Huruf", "ASCII", "Biner 8 bit"))
    for i, h in enumerate(pesan, 1):
        ui.teks("  {:>8} {:>7} {:>7}   {}".format(i, h, ord(h), format(ord(h), "08b")))

    ui.sub("Cara menghitung biner satu huruf (metode pengurangan), contoh huruf '{}'".format(pesan[0]))
    ui.teks("  Bobot tiap bit: 128, 64, 32, 16, 8, 4, 2, 1. Bit = 1 jika bobot itu muat pada sisa angka.")
    tabel_pengurangan(ord(pesan[0]), 8, ui)

    deret = ns["deret"]
    ui.sub("Daftar {} bit pesan".format(len(deret)))
    ui.teks("  Deret      : " + deret)
    ui.teks("  Per huruf  : " + " ".join(deret[i:i + 8] for i in range(0, len(deret), 8)))
    ui.teks("  Bit ke-1 dipakai untuk angka foto ke-1 (atau sampel audio ke-1), dan seterusnya.")
    ui.jeda()
    return ns


def ringkas_pesan(pesan, ui):
    deret = "".join(format(ord(h), "08b") for h in pesan)
    bit_pesan = [int(b) for b in deret]
    per_huruf = " | ".join("{}({})={}".format(h, ord(h), format(ord(h), "08b")) for h in pesan)
    ui.teks("\n[1] Pesan ke Biner ({} huruf x 8 = {} bit)".format(len(pesan), len(bit_pesan)))
    ui.teks("    " + per_huruf)
    return deret, bit_pesan


def ringkas_ekstraksi(sumber, nilai_stego, pesan, ui):
    terbaca = ""
    ui.teks("\n[3] Ekstraksi dari {} (ganjil=1, genap=0)".format(sumber))
    for i in range(0, len(nilai_stego), 8):
        blok = nilai_stego[i:i + 8]
        b8 = "".join(str(v % 2) for v in blok)
        huruf = chr(int(b8, 2))
        terbaca += huruf
        pasangan = " ".join("{}({})".format(v, v % 2) for v in blok)
        ui.teks("    " + pasangan)
        ui.teks("      -> {} ({}) = '{}'".format(b8, int(b8, 2), huruf))
    ui.teks('    Hasil: "{}" -> {}'.format(terbaca, "BENAR" if terbaca == pesan else "SALAH"))


def demo_foto(pesan, ui):
    if not os.path.exists(FOTO_ASLI):
        ui.teks("File {} tidak ditemukan di folder ini.".format(FOTO_ASLI))
        return

    ui.judul('DEMO FOTO LSB: pesan "{}"'.format(pesan))
    _, bit_pesan = ringkas_pesan(pesan, ui)
    n_bit = len(bit_pesan)

    im, piksel_asli, angka = foto_ke_angka(FOTO_ASLI, X0, Y0, n_bit)
    if angka is None:
        ui.teks("Foto terlalu kecil untuk posisi x={}, y={}.".format(X0, Y0))
        return
    lebar_img, tinggi_img = im.size

    biner_asli = [format(v, "08b") for v in angka]
    biner_baru = [b8[:7] + str(b) for b8, b in zip(biner_asli, bit_pesan)]
    angka_baru = [int(b8, 2) for b8 in biner_baru]

    angka_ke_foto(im, piksel_asli, angka_baru, X0, Y0, FOTO_STEGO)

    ui.teks("\n[2] Proses Embedding LSB ({} {}x{}, mulai x={}, y={})".format(
        FOTO_ASLI, lebar_img, tinggi_img, X0, Y0))
    ui.teks("    (7 bit depan tetap, bit terakhir [LSB] diganti bit pesan)")
    ui.teks("    {:>2} {:<5} {:>4}  {:<10} {:>3}    {:<10} {:>4}  {}".format(
        "No", "Kanal", "Asli", "Biner Asli", "Bit", "Biner Baru", "Baru", "Ket"))
    for i in range(n_bit):
        if i % 8 == 0:
            h = pesan[i // 8]
            ui.teks("    -- huruf '{}' ({}) --".format(h, format(ord(h), "08b")))
        ba, bb = biner_asli[i], biner_baru[i]
        sel = angka_baru[i] - angka[i]
        ket = "ubah({:+d})".format(sel) if sel else "tetap"
        ui.teks("    {:>2} {:<5} {:>4}  {}[{}]  {}  -> {}[{}] {:>4}  {}".format(
            i + 1, nama_angka(i), angka[i], ba[:7], ba[7], bit_pesan[i], bb[:7], bb[7], angka_baru[i], ket))

    berubah = sum(a != b for a, b in zip(angka, angka_baru))
    sel_maks = max(abs(a - b) for a, b in zip(angka, angka_baru))
    ui.teks("    Berubah: {} dari {} kanal | Selisih maks: {} | Tersimpan: {}".format(
        berubah, n_bit, sel_maks, FOTO_STEGO))

    _, _, angka_stego = foto_ke_angka(FOTO_STEGO, X0, Y0, n_bit)
    ringkas_ekstraksi(FOTO_STEGO, angka_stego, pesan, ui)


def demo_audio(pesan, ui):
    if not os.path.exists(AUDIO_ASLI):
        ui.teks("File {} tidak ditemukan di folder ini.".format(AUDIO_ASLI))
        return

    ui.judul('DEMO AUDIO LSB: pesan "{}"'.format(pesan))
    _, bit_pesan = ringkas_pesan(pesan, ui)
    n_bit = len(bit_pesan)

    params, laju, semua_sampel, sampel = audio_ke_angka(AUDIO_ASLI, MULAI, n_bit)
    if params is None:
        ui.teks("Audio harus WAV 16 bit mono.")
        return
    if sampel is None:
        ui.teks("Audio terlalu pendek untuk pesan ini.")
        return

    biner_asli = [biner(v, 16) for v in sampel]
    biner_baru = [b16[:15] + str(b) for b16, b in zip(biner_asli, bit_pesan)]
    sampel_baru = []
    for b16 in biner_baru:
        n = int(b16, 2)
        sampel_baru.append(n - 65536 if n >= 32768 else n)

    angka_ke_audio(params, semua_sampel, sampel_baru, MULAI, AUDIO_STEGO)

    ui.teks("\n[2] Proses Embedding LSB ({}, {} Hz, mulai sampel ke-{})".format(
        AUDIO_ASLI, laju, MULAI + 1))
    ui.teks("    (15 bit depan tetap, bit terakhir [LSB] diganti bit pesan)")
    ui.teks("    {:>2} {:>6} {:<18} {}    {:<18} {:>6} {}".format(
        "No", "Asli", "16-bit Asli", "B", "16-bit Baru", "Baru", "Ket"))
    for i in range(n_bit):
        if i % 8 == 0:
            h = pesan[i // 8]
            ui.teks("    -- huruf '{}' ({}) --".format(h, format(ord(h), "08b")))
        ba, bb = biner_asli[i], biner_baru[i]
        sel = sampel_baru[i] - sampel[i]
        ket = "ubah({:+d})".format(sel) if sel else "tetap"
        ui.teks("    {:>2} {:>6} {}[{}] {} -> {}[{}] {:>6} {}".format(
            i + 1, sampel[i], ba[:15], ba[15], bit_pesan[i], bb[:15], bb[15], sampel_baru[i], ket))

    berubah = sum(a != b for a, b in zip(sampel, sampel_baru))
    sel_maks = max(abs(a - b) for a, b in zip(sampel, sampel_baru))
    ui.teks("    Berubah: {} dari {} sampel | Selisih maks: {} | Tersimpan: {}".format(
        berubah, n_bit, sel_maks, AUDIO_STEGO))

    _, _, _, sampel_stego = audio_ke_angka(AUDIO_STEGO, MULAI, n_bit)
    ringkas_ekstraksi(AUDIO_STEGO, sampel_stego, pesan, ui)


def tanya_pesan(pesan_sekarang):
    while True:
        j = input('Ketik pesan (huruf/angka biasa, maks {} karakter). Enter = pakai "{}": '.format(
            MAKS_HURUF, pesan_sekarang)).strip()
        if not j:
            return pesan_sekarang
        if len(j) > MAKS_HURUF:
            print("Terlalu panjang, maksimal {} karakter.".format(MAKS_HURUF))
        elif any(ord(c) > 255 for c in j):
            print("Pakai huruf/angka biasa saja (tanpa emoji atau huruf khusus).")
        else:
            return j


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    ui = Tampilan(pakai_jeda="--tanpa-jeda" not in sys.argv)
    pesan = PESAN_BAWAAN
    while True:
        print("\n" + "=" * LEBAR)
        print("DEMO STEGANOGRAFI LSB: menyisipkan pesan ke Foto dan Audio")
        print("=" * LEBAR)
        print('Pesan saat ini: "{}"'.format(pesan))
        print("  1. Pesan : ubah pesan menjadi bit (detail Langkah 1)")
        print("  2. Foto  : sisipkan pesan ke foto, lalu ekstraksi (ringkas)")
        print("  3. Audio : sisipkan pesan ke audio, lalu ekstraksi (ringkas)")
        print("  0. Keluar")
        try:
            pilih = input("Pilih menu (0-3): ").strip()
            if pilih == "1":
                pesan = tanya_pesan(pesan)
                langkah1(pesan, ui)
            elif pilih == "2":
                pesan = tanya_pesan(pesan)
                demo_foto(pesan, Tampilan(pakai_jeda=False))
            elif pilih == "3":
                pesan = tanya_pesan(pesan)
                demo_audio(pesan, Tampilan(pakai_jeda=False))
            elif pilih == "0":
                print("Selesai. Terima kasih!")
                return
            else:
                print("Pilihan tidak dikenal. Ketik 0, 1, 2, atau 3.")
        except (EOFError, KeyboardInterrupt):
            print("\nSelesai.")
            return


if __name__ == "__main__":
    main()
