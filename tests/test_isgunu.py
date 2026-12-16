import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import pytest

from tr_isgunu import is_gunu_ekle, is_gunu_mu, is_gunu_say, tatil_mi, tatiller

# Yalnızca test için uydurulmuş tarihler; gerçek takvim değildir.
UYDURMA = {
    2090: {"ramazan": [date(2090, 1, 10), date(2090, 12, 30)], "kurban": [date(2090, 3, 15)]},
    2091: {"ramazan": [date(2091, 12, 20)], "kurban": [date(2091, 3, 5)]},
}


def ay(yil, ay_no, son_gun):
    return date(yil, ay_no, 1), date(yil, ay_no, son_gun)


def test_tatiller_2026():
    assert [(t.tarih.month, t.tarih.day, t.yarim) for t in tatiller(2026)] == [
        (1, 1, False),
        (3, 19, True), (3, 20, False), (3, 21, False), (3, 22, False),
        (4, 23, False), (5, 1, False), (5, 19, False),
        (5, 26, True), (5, 27, False), (5, 28, False), (5, 29, False), (5, 30, False),
        (7, 15, False), (8, 30, False), (10, 28, True), (10, 29, False),
    ]  # fmt: skip


@pytest.mark.parametrize(
    "yil, ramazan, kurban",
    [
        (2023, (4, 21), (6, 28)),
        (2024, (4, 10), (6, 16)),
        (2025, (3, 30), (6, 6)),
        (2026, (3, 20), (5, 27)),
        (2027, (3, 9), (5, 16)),
    ],
)
def test_bayram_ilk_gunleri(yil, ramazan, kurban):
    ilk = {t.ad: t.tarih for t in tatiller(yil) if t.ad.endswith(" 1. gün")}
    assert ilk == {
        "Ramazan Bayramı 1. gün": date(yil, *ramazan),
        "Kurban Bayramı 1. gün": date(yil, *kurban),
    }


@pytest.mark.parametrize(
    "gun, adlar",
    [
        (date(2023, 4, 23), ["Ulusal Egemenlik ve Çocuk Bayramı", "Ramazan Bayramı 3. gün"]),
        (date(2027, 5, 19), ["Atatürk'ü Anma, Gençlik ve Spor Bayramı", "Kurban Bayramı 4. gün"]),
    ],
)
def test_cakisma(gun, adlar):
    assert [t.ad for t in tatiller(gun.year) if t.tarih == gun] == adlar
    # Her gün çalışılan haftada bile çakışma bir kez düşülür.
    assert is_gunu_say(gun, gun.replace(day=gun.day + 2), hafta_sonu=[]) == 2


def test_tam_gun_yarim_gunu_yener():
    # Uydurma: arife 29 Ekim'e denk gelirse gün tam tatildir.
    ek = {2092: {"ramazan": [date(2092, 10, 30)], "kurban": [date(2092, 2, 1)]}}
    gun = date(2092, 10, 29)
    assert len([t for t in tatiller(2092, ek_bayramlar=ek) if t.tarih == gun]) == 2
    assert tatil_mi(gun, ek_bayramlar=ek)
    assert is_gunu_say(gun, gun, hafta_sonu=[], ek_bayramlar=ek) == 0


# Takvimden elle: hafta içi gün sayısı - hafta içine düşen tatiller
@pytest.mark.parametrize(
    "donem, beklenen",
    [
        (ay(2023, 4, 30), "18.5"),  # 20 - 20 Nis yarım, 21
        (ay(2023, 6, 30), "18.5"),  # 22 - 27 Haz yarım, 28, 29, 30
        (ay(2024, 4, 30), "17.5"),  # 22 - 9 Nis yarım, 10, 11, 12, 23
        (ay(2024, 6, 30), "17"),  # 20 - 17, 18, 19 (arife cumartesi)
        (ay(2025, 6, 30), "18.5"),  # 21 - 5 Haz yarım, 6, 9
        (ay(2026, 3, 31), "20.5"),  # 22 - 19 Mar yarım, 20
        (ay(2026, 5, 31), "15.5"),  # 21 - 1, 19, 26 yarım, 27, 28, 29
        (ay(2026, 10, 31), "20.5"),  # 22 - 28 Eki yarım, 29
        (ay(2027, 5, 31), "18"),  # 21 - 17, 18, 19 (1 ve 15 Mayıs cumartesi)
    ],
)
def test_aylik_toplam(donem, beklenen):
    sonuc = is_gunu_say(*donem)
    assert isinstance(sonuc, Decimal) and str(sonuc) == beklenen


def test_alti_gunluk_hafta():
    assert is_gunu_say(*ay(2026, 5, 31), hafta_sonu=[6]) == Decimal("19.5")  # 26 - 6.5
    assert is_gunu_say(*ay(2027, 5, 31), hafta_sonu=[6]) == Decimal("21.5")  # 26 - 4.5


def test_uclar_dahil_ve_yil_gecisi():
    assert is_gunu_say(date(2026, 12, 15), date(2026, 12, 15)) == 1
    assert is_gunu_say(date(2026, 12, 14), date(2026, 12, 18)) == 5
    assert is_gunu_say(date(2026, 12, 31), date(2027, 1, 4)) == 2
    with pytest.raises(ValueError, match="sonra"):
        is_gunu_say(date(2026, 2, 2), date(2026, 2, 1))


def test_yarim_gun():
    gun = date(2026, 10, 28)
    assert not tatil_mi(gun)
    assert is_gunu_mu(gun)
    assert is_gunu_say(gun, gun) == Decimal("0.5")
    assert not is_gunu_mu(date(2025, 3, 29))  # cumartesiye düşen arife


def test_tatil_mi():
    assert tatil_mi(date(2026, 3, 22))  # pazara düşen bayram
    assert not tatil_mi(date(2026, 3, 29))  # sıradan pazar
    assert not is_gunu_mu(date(2026, 3, 29))


def test_datetime_tatili_kacirmaz():
    an = datetime(2026, 10, 29, 9, 30)
    assert tatil_mi(an) and not is_gunu_mu(an)
    assert not is_gunu_mu(date(2026, 12, 15), ek_tatiller=[datetime(2026, 12, 15)])
    assert is_gunu_ekle(an, 1) == date(2026, 10, 30)
    with pytest.raises(TypeError):
        tatil_mi("2026-10-29")


@pytest.mark.parametrize(
    "bas, n, beklenen",
    [
        (date(2026, 12, 18), 1, date(2026, 12, 21)),
        (date(2026, 12, 21), -1, date(2026, 12, 18)),
        (date(2026, 5, 25), 1, date(2026, 5, 26)),  # yarım gün bir gün sayılır
        (date(2026, 5, 25), 2, date(2026, 6, 1)),
        (date(2026, 6, 1), -2, date(2026, 5, 25)),
        (date(2026, 12, 31), 1, date(2027, 1, 4)),
        (date(2027, 1, 4), -1, date(2026, 12, 31)),
        (date(2026, 12, 20), 0, date(2026, 12, 20)),  # pazar olduğu gibi döner
        (date(2026, 12, 20), 1, date(2026, 12, 21)),
    ],
)
def test_is_gunu_ekle(bas, n, beklenen):
    assert is_gunu_ekle(bas, n) == beklenen


def test_ek_tatil_ve_calisma():
    cuma, cumartesi = date(2026, 12, 18), date(2026, 12, 19)
    assert is_gunu_ekle(date(2026, 12, 17), 1, ek_tatiller=[cuma]) == date(2026, 12, 21)
    assert is_gunu_ekle(cuma, 1, ek_calisma=[cumartesi]) == cumartesi
    # Çalışılan tatil ve yarım gün tam gün sayılır.
    ekim = [date(2026, 10, 28), date(2026, 10, 29)]
    assert is_gunu_say(*ekim, ek_calisma=iter(ekim)) == 2
    with pytest.raises(ValueError, match="2026-12-18"):
        is_gunu_mu(cuma, ek_tatiller=[cuma], ek_calisma=[cuma])


@pytest.mark.parametrize(
    "islem",
    [
        lambda: tatiller(2022),
        lambda: tatiller(2028),
        lambda: tatil_mi(date(2028, 1, 1)),
        lambda: is_gunu_mu(date(2028, 1, 1)),  # cumartesi olsa da
        lambda: is_gunu_mu(date(2028, 1, 1), ek_calisma=[date(2028, 1, 1)]),
        lambda: is_gunu_say(date(2022, 12, 31), date(2023, 1, 2)),
        lambda: is_gunu_say(date(2027, 12, 31), date(2028, 1, 1)),
        lambda: is_gunu_ekle(date(2027, 12, 31), 1),
        lambda: is_gunu_ekle(date(2023, 1, 2), -1),
        lambda: is_gunu_ekle(date(2028, 1, 3), 0),
    ],
)
def test_desteklenmeyen_yil(islem):
    with pytest.raises(ValueError, match="Diyanet"):
        islem()


def test_desteklenen_sinirlar():
    assert is_gunu_say(date(2023, 1, 1), date(2023, 1, 2)) == 1
    assert is_gunu_say(date(2027, 12, 31), date(2027, 12, 31)) == 1


def test_ek_bayramlar():
    assert not tatil_mi(date(2090, 1, 9), ek_bayramlar=UYDURMA)
    assert tatil_mi(date(2090, 1, 12), ek_bayramlar=UYDURMA)
    assert tatil_mi(date(2090, 12, 31), ek_bayramlar=UYDURMA)
    # 30 Aralık'ta başlayan bayramın 3. günü sonraki yılbaşıdır.
    assert [t.ad for t in tatiller(2091, ek_bayramlar=UYDURMA)][:2] == [
        "Yılbaşı",
        "Ramazan Bayramı 3. gün",
    ]
    with pytest.raises(ValueError):
        tatiller(2090)  # önceki çağrılar yerleşik veriyi değiştirmez


@pytest.mark.parametrize(
    "ek",
    [
        {2090: {"ramazan": [date(2090, 1, 10)]}},
        {2090: {"ramazan": [date(2090, 1, 10)], "kurban": []}},
        {2090: {"ramazan": [date(2090, 1, 10)], "kurban": [date(2091, 3, 15)]}},
    ],
)
def test_eksik_ek_bayramlar(ek):
    with pytest.raises(ValueError, match="2090"):
        tatiller(2090, ek_bayramlar=ek)


def test_gecersiz_secenek():
    with pytest.raises(ValueError, match="hafta_sonu"):
        is_gunu_mu(date(2026, 1, 5), hafta_sonu=[7])
    with pytest.raises(TypeError):
        is_gunu_ekle(date(2026, 1, 5), 1.5)


def test_readme_ornekleri(capsys):
    metin = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
    kod = "\n".join(re.findall(r"```python\n(.*?)```", metin, re.S))
    # Beklenen çıktı: print satırının sonundaki yorum veya tarihle başlayan yorum satırı
    beklenen = re.findall(r"^(?:print\(.*\)\s+)?# (.*)$", kod, re.M)
    beklenen = [b for b in beklenen if re.match(r"\d|True|False", b)]
    exec(kod, {})
    assert len(beklenen) == 10 and capsys.readouterr().out.splitlines() == beklenen
