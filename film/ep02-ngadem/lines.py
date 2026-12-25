"""Dialog episode ini: (id, peran, "[emosi] kalimat"). Rekam lewat `./kit voice film/ep02-ngadem`."""
LINES = [
    ("u01", "lead", "[exhausted by the heat, groaning] Aduh... panas banget."),
    ("u02", "ucup", "[casual, teasing a stranger] Lama banget milihnya, Bang."),
    ("u03", "lead", "[flat, defensive] Lu juga."),
    ("u04", "ucup", "[proud, matter of fact] Gua nggak milih. Gua ngadem."),
    ("u05", "lead", "[quiet, admitting] Sama."),
    ("u06", "lead", "[surprised, confused] Lah, lu ngekos di sini juga?"),
    ("u07", "ucup", "[casual] Udah setahun. Kamar tujuh."),
    ("u08", "lead", "[shocked] Gua kamar delapan!"),
    ("u09", "ucup", "[realizing, accusing but laughing] Oh, jadi alarm lu yang bunyi terus tiap pagi!"),
    ("u10", "ucup", "[calm, like a meditation guide] Tutup mata. Anggep aja di pantai."),
    ("u11", "lead", "[relaxed, amazed] Eh, iya. Ada suara ombaknya."),
    ("u12", "ucup", "[deadpan] Itu Bu Endang lagi nyuci."),
    ("u13", "landlady", "[shouting angrily from downstairs] Ember Ibu mana?!"),
    # Tambahan supaya episodenya minimal 1,5 menit.
    ("u14", "lead", "[tired, complaining to himself] Kipasnya nyala, anginnya ikutan panas."),
    ("u15", "lead", "[getting an idea, to himself] Cari yang dingin, ah."),
    ("u16", "ucup", "[whispering, urgent] Pura-pura milih, Bang."),
    ("u17", "ucup", "[whispering, curious] Lu ada duit berapa?"),
    ("u18", "lead", "[whispering, embarrassed] Di rekening empat puluh ribu. Cash seratus lima puluh. Buat seminggu."),
    ("u19", "ucup", "[whispering, impressed] Wih, kaya juga lu. Beli air satu, bagi dua."),
    ("u20", "lead", "[suspicious] Lu ngikutin gua, ya?"),
    ("u21", "ucup", "[offended, surprised] Lah, gua kira lu yang ngikutin gua."),
    ("u22", "lead", "[small laugh, warm] Tiga bulan sebelahan, baru kenal sekarang. Gua Jaya."),
    ("u23", "ucup", "[cheerful, friendly] Ucup. Salam kenal, tetangga."),
    ("u24", "lead", "[skeptical] Jadi, liburannya gini doang?"),
    ("u25", "ucup", "[proud, content] Kaki dingin, angin ada, gratis."),
    ("u26", "ucup", "[whispering, scared] Lu aja yang balikin."),
    ("u27", "lead", "[whispering, protesting] Lah, kan lu yang ngambil!"),
]

# Take yang dipakai kalau bukan yang pertama, dan baris yang dikerasin atau dipelanin.
TAKE = {"u18": "u18_t2", "u27": "u27_t2"}
GAIN = {"u05": 0.9, "u13": 1.15}
