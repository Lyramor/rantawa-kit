"""Dialog episode ini: (id, peran, "[emosi] kalimat"). Rekam lewat `./kit voice film/ep01-libur`."""
LINES = [
    ("v01", "lead", "[relaxed, relieved] Akhirnya libur. Anak kos pada pulang kampung."),
    ("v02", "lead", "[deadpan] Gua nggak. Tiketnya mahal, duitnya nggak ada."),
    ("v03", "lead", "[resigned, convincing himself] Di kos juga enak."),
    ("v04", "lead", "[muttering to himself, motivated, not loud] Oke! Libur ini gua harus produktif. Olahraga, beres-beres, baca buku."),
    ("v05", "lead", "[sleepy, lazy] Besok aja."),
    ("v06", "landlady", "[curious] Nggak pulang, Jay?"),
    ("v07", "lead", "[proud, relaxed] Nggak, Bu. Mau nikmatin Jakarta."),
    ("v08", "landlady", "[skeptical] Udah ke mana aja?"),
    ("v09", "lead", "[hesitant] Ya... ke sini."),
    ("v10", "mother", "[gentle, hopeful] Beneran nggak bisa pulang, Nak?"),
    ("v11", "lead", "[hesitant, hiding the truth, soft] Tiketnya... udah abis, Bu. Nanti ya, Jaya pulang."),
    ("v12", "mother", "[disappointed but gentle] Oh, ya udah. Padahal Ibu udah masak kesukaan kamu."),
    ("v13", "landlady", "[shouting from downstairs] JAYAAA! Turun! Ibu masak kebanyakan!"),
    ("v14", "lead", "[curious, warm] Ibu kok masaknya banyak banget?"),
    ("v15", "landlady", "[quiet, wistful] Kebiasaan. Anak Ibu juga nggak pulang."),
    ("v16", "lead", "[soft, sincere] Enak banget, Bu."),
    ("v18", "lead", "[soft, small smile] Simpenin buat Jaya ya, Bu."),
    ("v19", "mother", "[warm, gentle] Iya. Jangan lupa makan ya, Nak. Assalamualaikum."),
    ("v20", "lead", "[soft, warm] Iya, Bu. Waalaikumsalam."),
    ("v17", "landlady", "[warm, then teasing] Ya iya. Telornya Ibu catet, ya."),
]

# Take yang dipakai kalau bukan yang pertama, dan baris yang dikerasin atau dipelanin.
TAKE = {"v05": "v05_t2", "v09": "v09_t2", "v16": "v16_t2"}
GAIN = {"v13": 1.15, "v15": 0.85, "v16": 0.9}
