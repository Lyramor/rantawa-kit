"""Dialog episode ini: (id, peran, "[emosi] kalimat"). Rekam lewat `./kit voice film/ep04-kerja-dari-kos`."""
LINES = [
    ("x01", "lead", "[reading his phone, satisfied] Kerja dari rumah. Udah gua baca dua kali."),
    ("x02", "lead", "[happy, relaxed] Enak, nggak usah lari."),
    ("x03", "ucup", "[calling from behind the door] Jay! Pinjem sabun!"),
    ("x04", "lead", "[hurried] Lagi mau rapat, Cup!"),
    ("x05", "ucup", "[amused] Rapat pake sarung?"),
    ("x06", "lead", "[confident] Yang kelihatan kan cuma atasnya."),
    ("x07", "boss", "[calm, authoritative, on a video call] Jaya, suara saya masuk?"),
    ("x08", "lead", "[formal, polite] Masuk, Pak."),
    ("x09", "boss", "[calm] Silakan, laporannya."),
    ("x10", "lead", "[formal, presenting] Baik, Pak. Jadi, bulan ini..."),
    ("x11", "supervisor", "[puzzled] Jaya, itu kucing siapa?"),
    ("x12", "lead", "[nervous, improvising] Itu... anak magang, Mas."),
    ("x13", "landlady", "[shouting from downstairs] JAYAAA! Galonnya angkat!"),
    ("x14", "boss", "[confused] Itu siapa, Jaya?"),
    ("x15", "lead", "[nervous, improvising] Itu... bagian operasional, Pak."),
    ("x16", "landlady", "[delighted, nosy] Oh, ini bosnya? Pak, gajinya kapan? Dia belum bayar kos."),
    ("x17", "boss", "[awkward, polite] Tanggal satu, Bu."),
    ("x18", "landlady", "[satisfied] Oh, ya udah. Makasih, Pak."),
    ("x19", "boss", "[patient, dry] Jaya, besok kamu ke kantor aja, ya."),
    ("x20", "lead", "[snapping to attention] Siap, Pak!"),
    ("x21", "supervisor", "[slowly, confused] Jaya... itu sarung?"),
    ("x22", "lead", "[mortified, very polite] Saya izin keluar dulu ya, Pak."),
    ("x23", "ucup", "[curious] Gimana rapatnya?"),
    ("x24", "lead", "[flat, defeated] Lancar. Besok gua ke kantor."),
    ("x25", "landlady", "[shouting impatiently from downstairs] GALOOON!"),
    # Permintaan pemilik: Jaya beneran laporan dulu sebelum sarungnya ketahuan.
    ("x26", "boss", "[calm, a little amused] Ya sudah, lanjut."),
    ("x27", "lead", "[formal, confident, presenting] Bulan ini penjualan naik dua belas persen, Pak."),
    ("x28", "lead", "[formal, presenting] Paling banyak dari pelanggan baru."),
    ("x29", "boss", "[pleased, calm] Bagus. Ada kendala?"),
    ("x30", "lead", "[formal, about to explain] Kendalanya cuma satu, Pak..."),
]

# Take yang dipakai kalau bukan yang pertama, dan baris yang dikerasin atau dipelanin.
TAKE = {"x21": "x21_t2"}
GAIN = {}
