"""Dialog episode ini: (id, peran, "[emosi] kalimat"). Rekam lewat `./kit voice film/ep05-tahun-baru`."""
LINES = [
    ("w01", "lead", "[bored, lonely, to himself] Semua orang pada jalan. Gua scroll doang."),
    ("w02", "ucup", "[calling from behind the door] Jay! Ke atap, yuk. Kembang apinya gratis."),
    ("w03", "lead", "[amused] Lu taunya gratis mulu."),
    ("w04", "lead", "[impatient] Masih tiga jam lagi. Bekalnya mana?"),
    ("w05", "ucup", "[proud] Nih. Pisang. Satu."),
    ("w06", "lead", "[deadpan] Bagi dua lagi?"),
    ("w07", "ucup", "[matter of fact] Tradisi."),
    ("w08", "ucup", "[thoughtful] Resolusi lu apa?"),
    ("w09", "lead", "[listing seriously] Nabung. Olahraga. Baca grup kantor."),
    ("w10", "ucup", "[soft] Kalau gua, nambah temen."),
    ("w11", "lead", "[curious] Udah dapet berapa?"),
    ("w12", "ucup", "[quiet] Satu."),
    ("w13", "lead", "[curious] Siapa?"),
    ("w14", "ucup", "[embarrassed, brushing it off] Ya elu, lah."),
    ("w15", "ucup", "[sleepy, yawning] Bentar lagi, Jay. Jangan tidur."),
    ("w16", "lead", "[very sleepy, mumbling] Nggak. Gua merem doang."),
    ("w17", "landlady", "[sighing, fond] Ya ampun. Malah pada tidur."),
    ("w18", "landlady", "[shouting] JAYAAA! UCUUUP! Udah ganti tahun!"),
    ("w19", "ucup", "[startled, panicking] Mana kembang apinya?!"),
    ("w20", "landlady", "[casual] Udah kelar. Tadi bagus banget."),
    ("w21", "mother", "[warm, on the phone] Selamat tahun baru, Nak. Tadi lihat kembang api, nggak?"),
    ("w22", "lead", "[small pause, soft, covering up] Lihat, Bu. Bagus banget."),
    ("w23", "mother", "[gentle, hopeful] Tahun ini pulang, ya?"),
    ("w24", "lead", "[sincere, tender] Iya, Bu. Tahun ini Jaya pulang."),
    ("w25", "mother", "[warm, happy] Ibu tunggu. Jangan begadang, ya. Assalamualaikum."),
    ("w26", "lead", "[warm] Iya, Bu. Waalaikumsalam."),
    ("w27", "ucup", "[excited] Eh, Jay! Masih ada satu!"),
    ("w28", "lead", "[warm, quiet] Selamat tahun baru, Cup."),
    ("w29", "ucup", "[warm, smiling] Selamat tahun baru, tetangga."),
]

# Take yang dipakai kalau bukan yang pertama, dan baris yang dikerasin atau dipelanin.
TAKE = {"w05": "w05_t3"}
GAIN = {}
