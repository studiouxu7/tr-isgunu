from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import NamedTuple

# 2429 sayılı Kanun: (ay, gün, ad, yarım gün mü)
SABIT = [
    (1, 1, "Yılbaşı", False),
    (4, 23, "Ulusal Egemenlik ve Çocuk Bayramı", False),
    (5, 1, "Emek ve Dayanışma Günü", False),
    (5, 19, "Atatürk'ü Anma, Gençlik ve Spor Bayramı", False),
    (7, 15, "Demokrasi ve Millî Birlik Günü", False),
    (8, 30, "Zafer Bayramı", False),
    (10, 28, "Cumhuriyet Bayramı (öğleden sonra)", True),
    (10, 29, "Cumhuriyet Bayramı", False),
]
DINI = {"ramazan": ("Ramazan Bayramı", 3), "kurban": ("Kurban Bayramı", 4)}

# Diyanet dinî günler takvimi: bayramların birinci günleri.
# Değerler liste, çünkü aynı bayram bir miladi yıla iki kez düşebilir.
BAYRAMLAR = {
    2023: {"ramazan": [date(2023, 4, 21)], "kurban": [date(2023, 6, 28)]},
    2024: {"ramazan": [date(2024, 4, 10)], "kurban": [date(2024, 6, 16)]},
    2025: {"ramazan": [date(2025, 3, 30)], "kurban": [date(2025, 6, 6)]},
    2026: {"ramazan": [date(2026, 3, 20)], "kurban": [date(2026, 5, 27)]},
    2027: {"ramazan": [date(2027, 3, 9)], "kurban": [date(2027, 5, 16)]},
}

BIR_GUN = timedelta(days=1)


class Tatil(NamedTuple):
    tarih: date
    ad: str
    yarim: bool  # True: 13.00'te başlar


def _gun(tarih):
    # datetime, aynı günün date'ine eşit değildir; çevrilmezse tatil kaçar.
    if isinstance(tarih, datetime):
        return tarih.date()
    if not isinstance(tarih, date):
        raise TypeError(f"date bekleniyordu: {tarih!r}")
    return tarih


def _bayramlar(ek_bayramlar):
    for yil, gunler in (ek_bayramlar or {}).items():
        if set(gunler) != set(DINI) or not all(gunler.values()):
            raise ValueError(f"{yil} için hem 'ramazan' hem 'kurban' tarihi verilmeli")
        if any(_gun(g).year != yil for liste in gunler.values() for g in liste):
            raise ValueError(f"{yil} altında başka yıla ait bayram tarihi var")
    return BAYRAMLAR | (ek_bayramlar or {})


def tatiller(yil: int, *, ek_bayramlar=None) -> list[Tatil]:
    """Yılın resmî tatilleri, tarih sırasıyla. Çakışan tatillerin ikisi de listelenir.

    Dinî bayram tarihi bilinmeyen yıl için ValueError verir. Tarihi siz ekleyebilirsiniz:
    ek_bayramlar={yil: {"ramazan": [birinci_gun], "kurban": [birinci_gun]}}
    Yerleşik bir yıl verilirse sizin tarihiniz geçerli olur. Yılbaşına denk gelen
    bayram komşu yıla taşabilir; o durumda komşu yılı da ekleyin.
    """
    bayramlar = _bayramlar(ek_bayramlar)
    if yil not in bayramlar:
        raise ValueError(
            f"{yil} için dinî bayram tarihleri yok; Diyanet takvimindeki "
            "birinci günler ek_bayramlar ile eklenmeli"
        )
    liste = [Tatil(date(yil, ay, gun), ad, yarim) for ay, gun, ad, yarim in SABIT]
    for gunler in bayramlar.values():
        for tur, (ad, sure) in DINI.items():
            for ilk in map(_gun, gunler[tur]):
                liste.append(Tatil(ilk - BIR_GUN, f"{ad} arifesi", True))
                liste += [
                    Tatil(ilk + i * BIR_GUN, f"{ad} {i + 1}. gün", False) for i in range(sure)
                ]
    return sorted((t for t in liste if t.tarih.year == yil), key=lambda t: t.tarih)


def tatil_mi(tarih: date, *, ek_bayramlar=None) -> bool:
    """Tam gün resmî tatil mi? Yarım günler ve sıradan hafta sonları için False."""
    gun = _gun(tarih)
    yillik = tatiller(gun.year, ek_bayramlar=ek_bayramlar)
    return any(t.tarih == gun and not t.yarim for t in yillik)


def _olcer(hafta_sonu, ek_tatiller, ek_calisma, ek_bayramlar):
    """Bir günün kaç yarım iş günü ettiğini (0, 1, 2) döndüren işlev."""
    hafta_sonu = set(hafta_sonu)
    if not hafta_sonu <= set(range(7)):
        raise ValueError("hafta_sonu 0 (pazartesi) ile 6 (pazar) arasında günler içermeli")
    ek_tatiller = {_gun(g) for g in ek_tatiller}
    ek_calisma = {_gun(g) for g in ek_calisma}
    if ortak := ek_tatiller & ek_calisma:
        raise ValueError(f"hem ek_tatiller hem ek_calisma içinde: {min(ortak)}")
    yillar = {}

    def olc(gun):
        if gun.year not in yillar:
            yillik = tatiller(gun.year, ek_bayramlar=ek_bayramlar)
            tam = {t.tarih for t in yillik if not t.yarim}
            yillar[gun.year] = tam, {t.tarih for t in yillik if t.yarim}
        tam, yarim = yillar[gun.year]
        if gun in ek_calisma:
            return 2
        if gun in ek_tatiller or gun in tam or gun.weekday() in hafta_sonu:
            return 0
        return 1 if gun in yarim else 2

    return olc


def is_gunu_mu(
    tarih: date, *, hafta_sonu=(5, 6), ek_tatiller=(), ek_calisma=(), ek_bayramlar=None
) -> bool:
    """O gün çalışılıyor mu? Yarım günler için de True.

    Bu dört seçenek is_gunu_say ve is_gunu_ekle için de aynıdır:
    hafta_sonu: date.weekday() sayıları, 0 pazartesi; altı günlük hafta için (6,).
    ek_tatiller: tam gün sayılan ek izinler (idari izin, şirket tatili).
    ek_calisma: hafta sonu veya tatil olsa da tam gün çalışılan günler.
    ek_bayramlar: tatiller() ile aynı.
    """
    return _olcer(hafta_sonu, ek_tatiller, ek_calisma, ek_bayramlar)(_gun(tarih)) > 0


def is_gunu_say(
    bas: date, son: date, *, hafta_sonu=(5, 6), ek_tatiller=(), ek_calisma=(), ek_bayramlar=None
) -> Decimal:
    """İki tarih arasındaki iş günü; bas ve son dahildir. Yarım gün 0.5 sayılır."""
    bas, son = _gun(bas), _gun(son)
    if bas > son:
        raise ValueError(f"başlangıç bitişten sonra: {bas} > {son}")
    olc = _olcer(hafta_sonu, ek_tatiller, ek_calisma, ek_bayramlar)
    return Decimal(sum(olc(bas + i * BIR_GUN) for i in range((son - bas).days + 1))) / 2


def is_gunu_ekle(
    tarih: date, n: int, *, hafta_sonu=(5, 6), ek_tatiller=(), ek_calisma=(), ek_bayramlar=None
) -> date:
    """tarih'ten n iş günü sonrası (n negatifse öncesi).

    tarih'in kendisi sayılmaz. Yarım gün bir iş günü sayılır ve sonuç yarım güne
    denk gelebilir. n=0 ise tarih, iş günü olmasa da olduğu gibi döner.
    """
    if not isinstance(n, int):
        raise TypeError(f"n tam sayı olmalı: {n!r}")
    gun = _gun(tarih)
    olc = _olcer(hafta_sonu, ek_tatiller, ek_calisma, ek_bayramlar)
    olc(gun)  # başlangıç yılı da desteklenmeli
    kalan = abs(n)
    while kalan:
        gun += BIR_GUN if n > 0 else -BIR_GUN
        kalan -= olc(gun) > 0
    return gun
