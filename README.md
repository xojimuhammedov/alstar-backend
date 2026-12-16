# ALSTAR — backend API va admin panel (Django)

[alstar-web](../alstar-web) sayti uchun backend: kontent (mahsulotlar, ranglar, loyihalar,
maqolalar, texnik hujjatlar, FAQ, kompaniya ma'lumotlari) admin paneldan boshqariladi,
sayt uni REST API orqali oladi. Saytdagi `mailto:` tugmalari o'rniga **arizalar**
(`POST /api/leads/`) bazaga tushadi va adminkada ko'rinadi.

Tuzilma `csrtravel-back` (Express + Knex) andozasidan olingan: UUID kalitlar,
`created_at`, ko'p tilli ustunlar `name_uz / name_ru / name_en`, modul bo'yicha
alohida ilovalar. Rasm uchun alohida `images` jadvali o'rniga Django `ImageField` va
galereya uchun `ProjectImage` / `NewsImage` modellari ishlatilgan.

**Stek:** Python 3.12 · Django 5.2 · DRF · SimpleJWT · drf-spectacular (Swagger) ·
django-unfold (admin) · PostgreSQL · pytest · ruff · uv

## Ishga tushirish

```bash
cp .env.example .env          # POSTGRES_* va ADMIN_PASSWORD ni to'ldiring
createdb alstar_db
uv sync
uv run python manage.py migrate
uv run python manage.py seed_alstar   # boshlang'ich kontent + superuser
uv run python manage.py runserver 8000
```

| Manzil | Nima |
|---|---|
| http://localhost:8000/admin/ | Admin panel |
| http://localhost:8000/api/docs/ | Swagger (barcha endpointlar) |
| http://localhost:8000/api/home/?lang=uz | Bosh sahifaning butun kontenti bitta so'rovda |

## Tuzilma

```
config/                 settings, urls, admin sayt + dashboard
apps/common/            BaseModel (UUID, vaqt), tarjima serializer, admin helperlar
apps/accounts/          User modeli, /api/auth/me/
apps/core/              SiteSettings (yagona yozuv), FAQ, /api/home/, /api/site/
apps/catalog/           Product (PE/B1/A2), Finish (katalog bo'limi) + FinishVariant (rang), TechnicalSection + TechnicalDocument, Certificate
apps/projects/          Project + galereya + ProjectShot (foto devor)
apps/news/              News (maqolalar) + galereya
apps/leads/             Lead (arizalar), Telegram xabarnoma
seed/                   content.json (i18n), catalog.json + projects.json (sync_from_web.mjs), rasmlar
templates/admin/        dashboard
tests/                  pytest
```

## API

Barcha kontent endpointlari ochiq (faqat o'qish). Yozish — adminka orqali.

| Metod | Endpoint | Izoh |
|---|---|---|
| GET | `/api/content/` | alstar-web o'qiydigan butun kontent, uch tilda, rasm hash va o'lchamlari bilan |
| GET | `/api/home/` | site, products, finishes, projects, news (4), technical, faq |
| GET | `/api/site/` | telefon, email, manzil, `stats`, ijtimoiy tarmoqlar |
| GET | `/api/products/`, `/api/products/{slug}/` | `pe`, `b1`, `a2`; detalda hujjatlar ham |
| GET | `/api/finishes/`, `/api/finishes/{slug}/` | 6 ta katalog bo'limi (`matte`, `glossy`, `metallic`, `special`, `wood`, `marble`), har birida `variants` (ranglar), `featured`, `variants_count` |
| GET | `/api/finish-variants/` | barcha 48 rang; `?finish=matte,glossy`, `?search=7016` (kod, RAL, tur, 3 tildagi nom va bo'lim nomi). `kind` — RAL'siz ranglar turi (Mirror, Sparkling, Brush) |
| GET | `/api/projects/`, `/api/projects/{slug}/` | `?is_featured=true`; `finish` — «Panellar: …» qatori; detalda galereya (02–03) |
| GET | `/api/project-shots/` | «Obyektlardan lavhalar» foto devori; `is_wide`, `project`, `project_title`; `?project=<slug>` |
| GET | `/api/news/`, `/api/news/{slug}/` | faqat chop etilganlar, asosiy maqola birinchi |
| GET | `/api/technical/sections/` | Texnik markaz bo'limlari + hujjatlar |
| GET | `/api/technical/documents/` | `?section=certificates&product=a2&language=ru` |
| GET | `/api/certificates/`, `/api/certificates/{slug}/` | sertifikat va patentlar; `valid_until` — amal qilish muddati |
| GET | `/api/faq/` | |
| POST | `/api/leads/` | ariza (quyida) |
| POST | `/api/auth/token/`, `/api/auth/token/refresh/` | JWT |
| GET | `/api/auth/me/` | `Authorization: Bearer <access>` |

**Tillar.** Har bir kontent endpointi `?lang=uz|ru|en` ni qabul qiladi:

```jsonc
// /api/products/a2/            → "name_uz": "ALSTAR A2", "name_ru": "A2 / FR-A2", "name_en": ...
// /api/products/a2/?lang=ru    → "name": "A2 / FR-A2"
```

Tarjima bo'sh bo'lsa, o'zbekchasi qaytadi.

**Ariza yuborish:**

```bash
curl -X POST http://localhost:8000/api/leads/ -H 'Content-Type: application/json' -d '{
  "type": "quote",            // general | quote | sample | technical
  "name": "Aziz",
  "phone": "+998 90 123 45 67",
  "email": "aziz@example.com", "company": "Build LLC",
  "product": "a2", "finish": "matte", "area_m2": 1200,
  "message": "Fasad uchun narx", "language": "uz", "page_url": "https://alstar.uz/"
}'
```

Himoya: telefon formati tekshiriladi, `website` — bot-tuzoq (honeypot) maydon, bir IP'dan
soatiga 10 ta ariza (`LEADS_THROTTLE_RATE`). `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`
berilsa, har bir yangi ariza Telegram'ga yuboriladi.

## Admin panel

- **Dashboard** — yangi arizalar, kontent soni, oxirgi arizalar, tezkor havolalar.
- **Arizalar** — mijoz yuborgan ma'lumot faqat o'qish uchun; menejer holat
  (Yangi → Ishlanmoqda → Yakunlangan) va izoh qo'yadi; ommaviy amallar bor.
  Yangi arizalar soni menyuda qizil belgi bilan chiqadi.
- **Kontent** — har bir tilga alohida tab (O'zbekcha / Русский / English), rasm
  ko'rinishi, ro'yxatda tartib va "faol" maydonini to'g'ridan-to'g'ri o'zgartirish.
- **Ranglar** — har bir katalog bo'limi ichida ranglar (kod, RAL yoki tur, 3 tilda nom, rasm).
  "Kartada ko'rsatish" belgilangan rang nomi saytdagi panel ostida chiqadi. Yuklangan
  PNG/JPG avtomatik WebP (eni 1400px gacha) ga o'giriladi.
- **Sertifikatlar** — rasm, PDF, 3 tilda nom, amal qilish muddati. Muddati o'tgani ham
  saytda turadi (yashirish uchun "Faol"ni o'chiring); ro'yxatda "Tugayapti" (60 kun qolganda) va "Muddati o'tgan" belgisi chiqadi.
- **Texnik hujjatlar** — yuklangan fayl saytning Texnik markazida chiqadi. Katalog uchun
  "Yuklab olish" bo'limini tanlang.
- **Sayt sozlamalari** — bitta yozuv (qo'shib/o'chirib bo'lmaydi). Bo'sh qoldirilgan
  statistika saytda ko'rinmaydi (`site.ts` dagi `null` bilan bir xil).

## Seed

`seed_alstar` alstar-web'dagi barcha matn (3 tilda) va rasmlarni bazaga yozadi:

- Ranglar katalogi — `seed/catalog.json`: 6 bo'lim, 48 rang, bosma katalog tartibida
  (`alstar-web/src/content/colourCatalog.ts`). Rang slug'i saytdagi bilan bir xil:
  `<bo'lim>-<kod>` (`matte-als-028`), shuning uchun ALS-050 ikki marta bo'lsa ham to'qnashmaydi.
- Loyihalar — `seed/projects.json`: 7 loyiha (asosiy rasm + 2 galereya rasmi) va 21 ta foto
  devor rasmi (`alstar-web/src/content/projects.ts`).
- Sertifikatlar — `seed/certificates.json` (`alstar-web/src/content/certificates.ts`).
- Maqolalar — `seed/articles.json`: saytdagi 8 maqola (matn HTML'ga o'girilgan). Kontaktlar —
  `seed/contacts.json` (`alstar-web/src/config/site.ts`).
- Oldingi seed yozgan va hali hech kim o'zgartirmagan qiymatlar (`seed/legacy.json`: yorliqlar,
  rasmlar, eski 4 maqola) yangilanadi. Adminkada o'zgartirilganlarga tegilmaydi.
- 13-noyabrdagi namunaviy yozuvlar (`seed/legacy.json`: eski 41 rang, `mirror`/`sparkling`/
  `exclusive` bo'limlari, 4 namunaviy loyiha) o'chirilmaydi, faqat nofaol qilinadi.

Qayta ishga tushirish xavfsiz: mavjud yozuvlar (slug bo'yicha) o'zgartirilmaydi,
adminkadagi tahrirlar saqlanadi. Galereya va foto devor faqat bo'sh bo'lsa to'ldiriladi.

Saytda ranglar yoki loyihalar o'zgarsa (alstar-web'da `npm run images` dan keyin):

```bash
node seed/sync_from_web.mjs      # seed/*.json va rasmlarni yangilaydi
```

```bash
uv run python manage.py seed_alstar             # yetishmaganini qo'shadi
uv run python manage.py seed_alstar --update    # matnlarni fixture'dan qayta yozadi
```

Frontend matnlari o'zgarsa, `seed/content.json` ni yangilash:

```bash
cd ../alstar-web && node --experimental-strip-types -e "
import('./src/i18n/en.ts').then(async ({en}) => { const {ru} = await import('./src/i18n/ru.ts');
const {uz} = await import('./src/i18n/uz.ts'); console.log(JSON.stringify({uz, ru, en}, null, 2)) })
" > ../alstar-backend/seed/content.json
```

## Testlar

```bash
uv run pytest            # 79 ta test: API, arizalar, seed, adminka sahifalari
uv run ruff check . && uv run ruff format --check .
```

## Deploy

```bash
DJANGO_DEBUG=false DJANGO_SECRET_KEY=... uv run python manage.py collectstatic --noinput
uv run gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

`media/` papkasini nginx orqali bering (`location /media/ { alias /path/to/media/; }`),
`CORS_ALLOW_ALL_ORIGINS=false` va `CORS_ALLOWED_ORIGINS=https://alstar.uz` qiling.

## Keyingi qadamlar

- alstar-web'ni API'ga ulash: build vaqtida `/api/home/?lang=…` dan kontent olish (SSG
  saqlanadi), CTA tugmalarini ariza formasiga almashtirish.
- `/products/{slug}/` va `/news/{slug}/` sahifalari — API tayyor.
- Haqiqiy loyiha fotolari va texnik hujjatlarni (PDF) adminkadan yuklash.
