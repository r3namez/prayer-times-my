from __future__ import annotations
# JAKIM e-solat zones. Source: https://www.e-solat.gov.my/index.php?r=esolatApi/kodkawasanshalat
# Structure: state -> {area_name: zone_code}
ZONES: dict[str, dict[str, str]] = {
    "Johor": {
        "Pulau Aur & Pulau Pemanggil": "JHR01",
        "Johor Bahru, Kota Tinggi, Mersing, Kulai": "JHR02",
        "Kluang, Pontian": "JHR03",
        "Batu Pahat, Muar, Segamat, Gemas Johor, Tangkak": "JHR04",
    },
    "Kedah": {
        "Kota Setar, Kubang Pasu, Pokok Sena": "KDH01",
        "Kuala Muda, Yan, Pendang": "KDH02",
        "Padang Terap, Sik": "KDH03",
        "Baling": "KDH04",
        "Bandar Baharu, Kulim": "KDH05",
        "Langkawi": "KDH06",
        "Gunung Jerai (Puncak)": "KDH07",
    },
    "Kelantan": {
        "Bachok, Kota Bharu, Machang, Pasir Mas, Pasir Puteh, Tanah Merah, Tumpat, Kuala Krai, Mukim Chiku": "KTN01",
        "Gua Musang (Daerah Galas Dan Bertam), Jeli, Jajahan Kecil Lojing": "KTN02",
    },
    "Melaka": {
        "Seluruh Negeri Melaka": "MLK01",
    },
    "Negeri Sembilan": {
        "Tampin, Jempol": "NGS01",
        "Jelebu, Kuala Pilah, Rembau": "NGS02",
        "Port Dickson, Seremban": "NGS03",
    },
    "Pahang": {
        "Pulau Tioman": "PHG01",
        "Kuantan, Pekan, Muadzam Shah": "PHG02",
        "Jerantut, Temerloh, Maran, Bera, Chenor, Jengka": "PHG03",
        "Bentong, Lipis, Raub": "PHG04",
        "Genting Sempah, Janda Baik, Bukit Tinggi": "PHG05",
        "Cameron Highlands, Bukit Fraser, Genting Highlands": "PHG06",
    },
    "Perlis": {
        "Kangar, Padang Besar, Arau": "PLS01",
    },
    "Pulau Pinang": {
        "Seluruh Negeri Pulau Pinang": "PNG01",
    },
    "Perak": {
        "Tapah, Slim River, Tanjung Malim": "PRK01",
        "Kuala Kangsar, Sg. Siput, Ipoh, Batu Gajah, Kampar": "PRK02",
        "Lenggong, Pengkalan Hulu, Grik": "PRK03",
        "Temengor, Belum": "PRK04",
        "Kg Gajah, Teluk Intan, Bagan Datuk, Seri Iskandar, Beruas, Parit, Lumut, Sitiawan, Pulau Pangkor": "PRK05",
        "Selama, Taiping, Bagan Serai, Parit Buntar": "PRK06",
        "Bukit Larut": "PRK07",
    },
    "Sabah": {
        "Bahagian Sandakan (Timur), Bukit Garam, Semawang, Temanggong, Tambisan, Bandar Sandakan, Sukau": "SBH01",
        "Beluran, Telupid, Pinangah, Terusan, Kuamut, Bahagian Sandakan (Barat)": "SBH02",
        "Lahad Datu, Silabukan, Kunak, Sahabat, Semporna, Tungku, Bahagian Tawau (Timur)": "SBH03",
        "Bandar Tawau, Balong, Merotai, Kalabakan, Bahagian Tawau (Barat)": "SBH04",
        "Kudat, Kota Marudu, Pitas, Pulau Banggi, Bahagian Kudat": "SBH05",
        "Gunung Kinabalu": "SBH06",
        "Kota Kinabalu, Ranau, Kota Belud, Tuaran, Penampang, Papar, Putatan, Bahagian Pantai Barat": "SBH07",
        "Pensiangan, Keningau, Tambunan, Nabawan, Bahagian Pedalaman (Atas)": "SBH08",
        "Beaufort, Kuala Penyu, Sipitang, Tenom, Long Pa Sia, Membakut, Weston, Bahagian Pedalaman (Bawah)": "SBH09",
    },
    "Selangor": {
        "Gombak, Petaling Jaya, Subang Jaya, Sepang, Hulu Langat, Hulu Selangor, Shah Alam": "SGR01",
        "Kuala Selangor, Sabak Bernam": "SGR02",
        "Klang, Kuala Langat": "SGR03",
    },
    "Sarawak": {
        "Limbang, Lawas, Sundar, Trusan": "SWK01",
        "Miri, Niah, Bekenu, Sibuti, Marudi": "SWK02",
        "Pandan, Belaga, Suai, Tatau, Sebauh, Bintulu": "SWK03",
        "Sibu, Mukah, Dalat, Song, Igan, Oya, Balingian, Kanowit, Kapit": "SWK04",
        "Sarikei, Matu, Julau, Rajang, Daro, Bintangor, Belawai": "SWK05",
        "Lubok Antu, Sri Aman, Roban, Debak, Kabong, Lingga, Engkelili, Betong, Spaoh, Pusa, Saratok": "SWK06",
        "Serian, Simunjan, Samarahan, Sebuyau, Meludam": "SWK07",
        "Kuching, Bau, Lundu, Sematan": "SWK08",
        "Zon Khas (Kampung Patarikan)": "SWK09",
    },
    "Terengganu": {
        "Kuala Terengganu, Marang, Kuala Nerus": "TRG01",
        "Besut, Setiu": "TRG02",
        "Hulu Terengganu": "TRG03",
        "Dungun, Kemaman": "TRG04",
    },
    "Wilayah Persekutuan": {
        "Kuala Lumpur, Putrajaya": "WLY01",
        "Labuan": "WLY02",
    },
}
