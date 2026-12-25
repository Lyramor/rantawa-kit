"""Dialog episode ini: (id, peran, "[emosi] kalimat"). Rekam lewat `./kit voice film/_template`.

Peran harus ada di resource/voice/voices.json. Tag emosi pakai bahasa Inggris dan wajib ada satu di depan.
"""
LINES = [
    ("l01", "lead", "[small laugh, warm] Tiga bulan sebelahan, baru kenal sekarang. Gua Jaya."),
    ("l02", "ucup", "[cheerful, friendly] Ucup. Salam kenal, tetangga."),
]

# Take yang dipakai kalau bukan yang pertama, misalnya {"l01": "l01_t3"}, dan baris yang dikerasin atau dipelanin.
TAKE = {}
GAIN = {}
