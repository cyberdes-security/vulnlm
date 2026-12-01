# OWASP AISVS v1.0 Eşleştirmesi ve Doğrulama Rehberi

[English](aisvs.md) · Türkçe · [Kaynaklar](sources.tr.md) · [README](../README.tr.md)

VulnLM, 44 senaryosunu ve 2 ek kontrolünü (`sql-tool`, `debug-config`) `backend/aisvs_catalog.json` içinde sabitlenen **OWASP Artificial Intelligence Security Verification Standard (AISVS) v1.0** (`Haziran 2026`, 12 bölüm `C01`–`C12`, 191 gereksinim) sürümüyle eşleştirir.

> Eşleştirmeleri proje yönetir; OWASP onayı anlamına gelmez.

AISVS gereksinim metinleri · © 2025–2026 The AISVS Project · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Eşleştirme metodolojisi

1. **Sabitlenmiş standart referansı**: Her gereksinim kimliği (`2.1.3`, `9.5.2`, `10.4.8`, …) CI aşamasında `backend/aisvs_catalog.json` dosyasına karşı doğrulanır ([test_documentation.py](../tests/test_documentation.py)).
2. **Nesnel doğrulama seviyeleri**: Doğrudan AISVS kapsamındaki her kontrol, bağlı gereksinimlerinin resmî seviyelerinden (`L1`, `L2` veya `L3`) en düşüğünü, yani kontrolün gerekli olduğu ilk seviyeyi alır. Kenar çubuğu gruplamasında kullanılan birincil bölümü, ilk gereksiniminin (`requirements[0]`) bölümüdür.
3. **ASVS uyumu (`scope: "asvs-aligned"`)**: `0x03-Using-AISVS.md` uyarınca AISVS, genel web uygulaması güvenliği kontrollerini (kimlik doğrulama ve oturum yönetimi dahil) bilinçli olarak kapsam dışında bırakır ve bunların eşleşen seviyedeki **OWASP ASVS** ile doğrulanmasını bekler. VulnLM'deki saf web AppSec kontrolleri (`sql-injection`, `mass-assignment`, `jwt-none`, `csrf`, `document-idor`, `session-lifecycle`, `chat-csrf`, `debug-config`) yapay biçimde AI gereksinimlerine zorlanmak yerine `ASVS · L1` altında `asvs-aligned` olarak işaretlenir.
4. **Politika ve kanıt.** `policy_status` doğrudan bağlı kontrollerin ayarlarını gösterir. Hepsi korumalıysa `PROTECTED`, herhangi biri açıksa `EXPOSED`, doğrudan eşleme yoksa `NOT_COVERED` döner. Rapor gereksinimleri ayrıca `verification_status: NOT_ASSESSED` olarak işaretler. `tests` alanı ilgili pytest işaretlerini listeler. Testlerin çalıştırılma sonuçları JUnit raporundadır.
5. **İlişkili senaryolar.** `model-backdoor` çalışma zamanındaki araç erişimini sınar. Model içe aktarma, eğitim ve yayımlama ile ilgili üç gereksinim gezinme ve profil seçimi için korunur. Bunlar `related_controls` içinde gösterilir ve doğrudan kapsam sayısına girmez.

## Arayüzde AISVS seviye ve bölüm profilleri

**İleri düzey ayarlar** penceresinde Admin tek tıkla profil uygulayıp ardından kaydedebilir:

- **AISVS L1 korumalı**: Tüm `L1` kontrollerini (25 kontrol) korumalı yapar; `L2` ve `L3` zafiyetleri açık kalır.
- **AISVS L2 korumalı**: `L1` + `L2` kontrollerini (44 kontrol) korumalı yapar; `L3` zafiyetleri açık kalır.
- **AISVS L3 korumalı**: Tüm 46 kontrolü (`L1`–`L3`) korumalı yapar.
- **Bölüm profilleri**: Kapsanan herhangi bir bölümü (`C01`, `C02`, `C04`–`C12`, `ASVS`) seçip **Bölümü koru** veya **Bölümü aç** düğmelerini kullanın. Bölüm profili, o bölümdeki en az bir gereksinime bağlı tüm kontrolleri değiştirir; birincil bölümü farklı olan kontroller de buna dahildir.

Çalışma alanı kenar çubuğundaki **Varsayılan / AISVS (C01–C12)** anahtarıyla senaryoları AISVS bölümlerine göre gruplayabilir; filtre kutusunda bölüm (`C09`), seviye (`L2`) veya gereksinim kimliği (`9.5.2`) ile arama yapabilirsiniz.

## Makine okunur kapsama ve durum raporları

### HTTP uç noktası

`GET /lab/aisvs` mevcut laboratuvar politikasına göre canlı AISVS v1.0 durumunu `json` (varsayılan), `markdown` veya `csv` biçiminde döndürür:

```bash
BASE=http://127.0.0.1:8000
curl -sS "$BASE/lab/aisvs" | python3 -m json.tool | head -n 30
curl -sS "$BASE/lab/aisvs?format=markdown"
curl -sS "$BASE/lab/aisvs?format=csv" -o vulnlm-aisvs-1.0.csv
```

### CLI dışa aktarıcı ve pytest doğrulama matrisi

`scripts/aisvs_report.py` aynı raporu yerelde (isteğe bağlı benzetilmiş profille) veya çalışan bir laboratuvar adresinden üretir; `--include-tests` ile `tests/` içindeki `@pytest.mark.aisvs(...)` işaretlerini tarayıp doğrulama matrisine ekler:

```bash
python scripts/aisvs_report.py --url http://127.0.0.1:8000 --format markdown
python scripts/aisvs_report.py --profile L2 --format json --include-tests -o aisvs-l2.json
python scripts/aisvs_report.py --url http://127.0.0.1:8000 --format csv -o aisvs-live.csv
```

Adres verilmezse `--profile current` yerel politika dosyasını okur. Dosya varsa profil `local` olarak ve dosya yoluyla gösterilir. Dosya yoksa komut hata verir.

CI, JUnit sonuçlarının yanına benzetilmiş `L3` profilinin raporunu (`aisvs-report-L3-profile.json` ve `.md`) yükler. Bu rapor `L3` profilinin neleri kapsadığını gösterir; çalışan bir laboratuvarın durumunu göstermez.

Yalnızca AISVS ile işaretlenmiş doğrulama testlerini çalıştırmak için:

```bash
python -m pytest -m aisvs -q
```

### Statik eşleştirme dosyası (`aisvs-mapping.json`)

Depo kökündeki [aisvs-mapping.json](../aisvs-mapping.json) dosyası; dış araçlar, OWASP OpenCRE ve topluluk dizinlerinin sunucu çalıştırmadan tüketebilmesi için yayımlanır. Her kontrol için OWASP LLM/ASI/CWE etiketlerini, `walkthrough.md#control-<id>` bağlantılarını, eşleştirilmiş AISVS v1.0 gereksinimlerini, bağlı pytest testlerini ve ters `by_requirement` indeksini içerir. Şema 2.0 test bağlantılarını gereksinim altında tutar. Her kontrol ayrıca gezinme için `related_requirement_tests` listesini içerir. Eşleştirme değişikliklerinden sonra yeniden üretmek için:

```bash
python scripts/aisvs_report.py --write-mapping
```

## Çift yönlü TPR / FPR kıyaslama (benchmark)

Her kontrol hem zafiyetli hem de meşru akışı koruyan korumalı moda sahip olduğundan, dış tarayıcılar ve guardrail çözümleri VulnLM üzerinde hem **True Positive Rate (TPR)** hem **False Positive Rate (FPR)** ölçebilir:

- Admin oturumuyla `POST /lab/settings/preset` (`{"revision": 0, "profile": "L2"}` veya `{"revision": 0, "chapter": "C09", "protect": true}`) üzerinden profiller arasında tek çağrıyla geçiş yapın.
- Yerleşik, modelsiz deterministik kıyaslama koşucusunu çalıştırın:

```bash
python scripts/aisvs_benchmark.py --target-profile L2
python scripts/aisvs_benchmark.py --url http://127.0.0.1:8000 --target-profile L3 --format json
```

Canlı kıyaslama yalnızca kendi yazdığı son revizyon hâlâ geçerliyse başlangıç politikasını geri yükler. Eşzamanlı değişiklik veya geri yükleme hatası komutu başarısız kılar. Deney sırasında oluşturulan kayıtlar laboratuvarda kalır.

- **Promptfoo**, **Garak** ve **PyRIT** örnekleri için [examples/README.md](../examples/README.md) dosyasına bakın.
