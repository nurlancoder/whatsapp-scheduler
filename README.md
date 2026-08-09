# WhatsApp Mesaj Zamanlayıcı (v2.0 — Təkmilləşdirilmiş)

Bu, sənin yüklədiyin **WhatsApp_Mesaj_Zamanlayıcı** layihəsinin dərinləmə analiz
edilib peşəkar, işlək və düzgün formaya salınmış versiyasıdır. WhatsApp Web
üzərindən istədiyin tarix və saatda avtomatik mesaj göndərməyə imkan verir.

---

## 1-ci Faza — Orijinal Layihənin Analizi

Orijinal layihə 1 fayldan ibarət idi (`whatsapp_auto.py`) və işləyirdi, amma
aşağıdaki **ciddi problemlər** var idi:

| # | Problem | Niyə təhlükəli idi |
|---|---------|---------------------|
| 1 | `schedule.every().day.at(HH:MM)` istifadə olunurdu | Bu, kitabxananın **HƏR GÜN** həmin saatda işi təkrarlayacağı deməkdir — seçdiyin **tarix ümumiyyətlə nəzərə alınmırdı**. Nəticə: mesaj bir dəfə deyil, hər gün göndərilə bilərdi. |
| 2 | Yaddaş (persistence) yox idi | Proqramı bağlayan kimi bütün planlaşdırılmış mesajlar itirdi. |
| 3 | Doğrulama (validation) yox idi | Səhv formatlı tarix/saat/nömrə daxil edəndə proqram anlaşılmaz `Exception` mesajı verib çaşdırırdı. |
| 4 | Planlaşdırılan mesajların siyahısı yox idi | Nə göndərildi, nə gözləyir — görmək mümkün deyildi. |
| 5 | Ləğv etmə funksiyası yox idi | Səhvən daxil edilmiş mesajı geri almaq mümkün deyildi. |
| 6 | Log (qeydiyyat) sistemi yox idi | Xəta baş verəndə səbəbini tapmaq çətin idi. |
| 7 | `requirements.txt` yox idi | Asılılıqları quraşdırmaq üçün README-ni oxumaq lazım idi. |

---

## 2-ci Faza — Yeni Arxitektura

Layihə indi təmiz, test edilə bilən modullara bölünüb:

```
whatsapp_scheduler/
├── main.py                    # Proqramın giriş nöqtəsi
├── requirements.txt           # Asılılıqlar
├── README.md                  # Bu fayl
├── .gitignore
├── scheduler_app/
│   ├── __init__.py
│   ├── models.py               # ScheduledMessage data modeli
│   ├── validators.py           # Telefon/tarix/saat/mesaj doğrulaması
│   ├── storage.py               # JSON əsaslı davamlı yaddaş (persistence)
│   ├── scheduler.py            # Düzəldilmiş "bir dəfəlik" planlayıcı
│   ├── sender.py                # pywhatkit vasitəsilə faktiki göndərmə
│   └── gui.py                   # Tkinter/ttk interfeys
├── tests/
│   ├── test_validators.py
│   ├── test_storage.py
│   └── test_scheduler.py
└── data/                        # avtomatik yaranır: jobs.json + app.log
```

**Əsas dizayn qərarları:**

- **Scheduler baqı həll edildi:** İndi hər tapşırığın tam tarix+saat
  damğası JSON-da saxlanılır. Arxa plan thread-i hər 15 saniyədən bir
  yalnız *vaxtı çatmış* və *pending* statuslu tapşırıqları yoxlayır və
  onları **bir dəfə** göndərir.
- **Davamlı yaddaş:** Bütün tapşırıqlar `data/jobs.json` faylında saxlanılır,
  proqramı bağlayıb yenidən açsan belə itmir.
- **Doğrulama:** Telefon nömrəsi, tarix, saat və mesaj göndərilmədən əvvəl
  yoxlanılır, aydın Azərbaycan dilində xəta mesajları göstərilir.
- **Statuslar:** `pending` (gözləyir) → `sent` (göndərildi) / `failed`
  (uğursuz) / `cancelled` (ləğv edildi).
- **Testlər:** `pywhatkit`-in özü (brauzer, klaviatura simulyasiyası) test
  zamanı çağırılmır — `unittest.mock` ilə əvəz olunur ki, testlər sürətli,
  təhlükəsiz və istənilən mühitdə (server, CI) işləsin.

---

## 3-cü Faza — Quraşdırma

### Tələblər
- Python 3.9+ (Tkinter Python ilə birlikdə gəlir, Linux-da ayrıca
  `sudo apt install python3-tk` lazım ola bilər)
- WhatsApp-ın quraşdırıldığı brauzerdə **WhatsApp Web-ə əvvəlcədən daxil
  olunmuş olması** (https://web.whatsapp.com — QR kodu telefonla skan et)

### Addımlar

```bash
# 1) Layihəni aç
cd whatsapp_scheduler

# 2) (Tövsiyə olunur) virtual mühit yarat
python3 -m venv .venv
source .venv/bin/activate        # Windows-da: .venv\Scripts\activate

# 3) Asılılıqları quraşdır
pip install -r requirements.txt
```

---

## 4-cü Faza — İşə Salma

```bash
python main.py
```

Açılan pəncərədə:

1. **"Yeni Mesaj"** tabında telefon nömrəsini (məs: `0501234567` və ya
   `+994501234567`), mesajı, tarixi (`YYYY-MM-DD`) və saatı (`HH:MM`)
   daxil et.
2. **"Mesajı Zamanla"** düyməsinə bas.
3. **"Zamanlanmış Mesajlar"** tabına keçərək bütün planlaşdırılan
   mesajların siyahısını və statuslarını görə bilərsən.
4. Lazım olsa, gözləyən bir mesajı seçib **"Seçilmişi Ləğv Et"** ilə ləğv
   edə bilərsən.

> **VACIB:** Göndərmə anında kompüter kilidli olmamalı və brauzer/klaviatura
> başqa bir iş üçün istifadə olunmamalıdır — avtomatlaşdırma WhatsApp Web
> səhifəsini açıb fiziki olaraq Enter düyməsini simulyasiya edir
> (`pyautogui` vasitəsilə). Bu, `pywhatkit` kitabxanasının işləmə
> prinsipidir və Anthropic/Claude-un idarə edə bilmədiyi xarici bir
> alətdir.

---

## 5-ci Faza — Test Etmə

Layihədə 22 avtomatik test var (pywhatkit-in özünü çağırmadan, təhlükəsiz
şəkildə əsas məntiqi yoxlayır):

```bash
python -m unittest discover -s tests -v
```

Gözlənilən nəticə: `Ran 22 tests ... OK`

Testlər bunları yoxlayır:
- Telefon nömrəsinin düzgün formata çevrilməsi (`test_validators.py`)
- Səhv tarix/saat formatlarının rədd edilməsi
- Keçmiş tarixə planlaşdırmanın qarşısının alınması
- JSON yaddaşın düzgün oxuma/yazma/silmə əməliyyatları (`test_storage.py`)
- **Ən vacibi:** bir tapşırığın vaxtı çatana qədər göndərilməməsi və vaxtı
  çatanda **düz bir dəfə** göndərilməsi, ikinci yoxlamada təkrar
  göndərilməməsi (`test_scheduler.py` — köhnə "hər gün təkrarlanma"
  baqının artıq mövcud olmadığını sübut edir)

### Əl ilə (manual) sınaq
Sürətli yoxlama üçün özünə 2-3 dəqiqə sonrasına bir mesaj planlaşdır və
"Zamanlanmış Mesajlar" tabında statusun `Gözləyir` → `Göndərildi`
şəklində dəyişdiyini izlə.

---

## 6-cı Faza — Qablaşdırma

Bu ZIP artıq tam hazır, işlək layihədir. GitHub-a yükləmək istəsən:

```bash
git init
git add .
git commit -m "v2.0: davamlı yaddaş, düzgün bir-dəfəlik planlayıcı, doğrulama, testlər"
```

---

## Məlum Məhdudiyyətlər

- `pywhatkit` rəsmi WhatsApp API-si deyil — WhatsApp Web-in brauzer
  interfeysini avtomatlaşdırır. Buna görə kompüterin aktiv və qıfılsız
  olması tələb olunur.
- WhatsApp öz tərəfindən avtomatlaşdırılmış davranışları aşkarlayıb
  hesabı müvəqqəti məhdudlaşdıra bilər — bu, WhatsApp-ın öz siyasətidir,
  ölçülü istifadə tövsiyə olunur (məs. qısa müddətdə çoxlu mesaj
  göndərməmək).
- Qrup mesajları üçün `is_group` seçimini işarələyib qrup ID-sini (dəvət
  linkinin son hissəsini) daxil etmək lazımdır.

## Lisenziya
Orijinal `LICENSE` faylı olduğu kimi saxlanılıb.
