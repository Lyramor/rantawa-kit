"""Dialog episode ini: (id, peran, "[emosi] kalimat"). Rekam lewat `./kit voice film/ep03-senin`."""
LINES = [
    ("v01", "lead", "[groggy, just woke up, groaning] Kok udah Senin lagi?"),
    ("v02", "lead", "[sleepy, dismissive] Grup kantor... nanti aja."),
    ("v03", "ucup", "[relaxed, curious] Rapi amat. Mau ke mana?"),
    ("v04", "lead", "[in a hurry] Kerja, lah. Senin!"),
    ("v05", "ucup", "[doubtful] Emang masuk?"),
    ("v06", "lead", "[confident, rushing off] Ya masuk, lah!"),
    ("v07", "guard", "[surprised] Lho, masuk, Mas?"),
    ("v08", "lead", "[proud, cheerful] Masuk dong, Pak. Rajin."),
    ("v09", "guard", "[hesitant, letting it go] Oh... ya udah."),
    ("v10", "lead", "[loud, cheerful greeting] Pagi semuaaa!"),
    ("v11", "lead", "[impressed with himself] Wah, gua paling rajin."),
    ("v12", "lead", "[formal, presenting] Ada yang mau nanya?"),
    ("v13", "lead", "[satisfied, businesslike] Oke, rapat selesai."),
    ("v14", "lead", "[content, relaxed] Dingin, sepi, gratis. Ucup pasti iri."),
    ("v15", "lead", "[shouting, annoyed] Masih ada orang, woy!"),
    ("v16", "supervisor", "[friendly, on the phone] Jaya, laporannya bagus. Makasih, ya."),
    ("v17", "lead", "[proud, polite] Sama-sama, Mas."),
    ("v18", "supervisor", "[casual, remembering something] Oh iya, besok masih WFH juga, ya."),
    ("v19", "lead", "[confused, surprised] Kok lagi, Mas? Emang hari ini juga?"),
    ("v20", "supervisor", "[confused] Lho, hari ini kan kerja dari rumah. Udah saya tulis di grup."),
    ("v21", "lead", "[slowly realizing, embarrassed] Oh... iya, Mas. Makasih, Mas."),
    ("v22", "guard", "[friendly, amused] Besok masuk lagi, Mas?"),
    ("v23", "lead", "[tired, resigned] Nggak, Pak. Besok saya baca grup dulu."),
]

# Take yang dipakai kalau bukan yang pertama, dan baris yang dikerasin atau dipelanin.
TAKE = {"v16": "v16_t2"}
GAIN = {}
