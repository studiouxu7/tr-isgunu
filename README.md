# tr-isgunu

Türkiye'nin resmî tatillerini listeler, iki tarih arasındaki iş gününü sayar.
Arifeler ve 28 Ekim yarım gündür; aynı güne denk gelen iki tatil bir kez düşülür.
Ağ bağlantısı kurmaz, bağımlılığı yoktur.

**Desteklenen yıllar: 2023-2027.** Başka bir yıla değen hesap `ValueError` verir.

*Public holidays and business-day arithmetic for Turkey, including half days. Covers 2023-2027. No dependencies.*

## Kurulum

```bash
pip install git+https://github.com/studiouxu7/tr-isgunu
```

## Kullanım

```python
from datetime import date
from tr_isgunu import tatiller, tatil_mi, is_gunu_mu, is_gunu_say, is_gunu_ekle

for t in tatiller(2026)[1:3]:
    print(t.tarih, t.ad, t.yarim)
# 2026-03-19 Ramazan Bayramı arifesi True
# 2026-03-20 Ramazan Bayramı 1. gün False

print(tatil_mi(date(2026, 10, 29)))                       # True
print(is_gunu_mu(date(2026, 10, 28)))                     # True
print(is_gunu_say(date(2026, 5, 1), date(2026, 5, 31)))   # 15.5
print(is_gunu_ekle(date(2026, 12, 31), 1))                # 2027-01-04
print(is_gunu_ekle(date(2026, 6, 1), -1))                 # 2026-05-26
```

- `is_gunu_say`: iki uç da dahildir, sonuç `Decimal` döner, yarım gün 0.5 sayılır.
- `is_gunu_ekle`: başlangıç günü sayılmaz, yarım gün **bir** iş günü sayılır. `n=0` tarihi olduğu gibi döndürür.
- `tatil_mi`: yalnızca tam gün resmî tatillerde `True` döner; yarım günler ve sıradan hafta sonları `False`.
- `is_gunu_mu`: yarım günlerde de `True` döner.

## Seçenekler

```python
mayis = date(2026, 5, 1), date(2026, 5, 31)

# Cumartesi çalışılan altı günlük hafta (0 pazartesi, 6 pazar)
print(is_gunu_say(*mayis, hafta_sonu=[6]))                             # 19.5

# Bayram öncesi iki gün izin
izin = [date(2026, 5, 25), date(2026, 5, 26)]
print(is_gunu_say(*mayis, ek_tatiller=izin))                           # 14

# İznin bir günü cumartesi telafi ediliyor
telafi = [date(2026, 5, 16)]
print(is_gunu_say(*mayis, ek_tatiller=izin, ek_calisma=telafi))        # 15
```

`ek_tatiller` ve `ek_calisma` günleri tam gün sayılır. Bu seçenekler `is_gunu_mu` ve `is_gunu_ekle` için de geçerlidir.

Başka bir yıl için Diyanet takviminden bayramların **birinci günlerini** verin; arife ve sonraki günler hesaplanır. `ek_bayramlar` bütün işlevlerde vardır:

```text
ek_bayramlar={yıl: {"ramazan": [date(...)], "kurban": [date(...)]}}
```

## Sınırlar

- **İdari izinler dahil değildir.** Bayramı uzatan duyuruları `ek_tatiller` ile siz eklersiniz.
- Hukuki görüş veya bordro danışmanlığı değildir; sözleşmeniz ve işyeri uygulamanız farklı olabilir.
- Mahkeme ve vergi sürelerinin kuralları farklıdır; süre hesabı için kullanmayın.
- Sabit tatiller her yıla bugünkü hâliyle uygulanır. Kanun değişirse veya geçmiş bir yıl eklerseniz sonucu kontrol edin.

## Dayanak

Sabit tatiller ve süreler: 2429 sayılı Kanun. Dinî bayram tarihleri: Diyanet dinî günler takvimi.

## Geliştirme

```bash
pip install -e ".[test]"
pytest
```

## Lisans

MIT
