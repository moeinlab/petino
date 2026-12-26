# 🐾 Petino

> پلتفرم مدیریت خدمات حیوانات خانگی — مهد پت، دکتر، آرایشگاه، پانسیون

![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-30%2B-brightgreen)

---

## 📖 دربارهٔ پروژه

**Petino** یک API RESTful برای مدیریت خدمات حیوانات خانگی است. صاحبان پت می‌توانند پت‌های خود را ثبت کنند و از سرویس‌های ارائه‌شده توسط کسب‌وکارها (آرایشگاه، دکتر، پانسیون، مهد) رزرو بگیرند.

---

## ✨ قابلیت‌ها

- **احراز هویت** با JWT و OAuth2
- **سه نقش**: owner (صاحب پت)، provider (ارائه‌دهنده)، admin (مدیر)
- **مدیریت پت‌ها**: افزودن، ویرایش، حذف
- **مدیریت کسب‌وکارها**: ثبت، تأیید توسط ادمین
- **مدیریت سرویس‌ها**: CRUD توسط provider
- **رزرو**: ثبت توسط owner، تأیید توسط provider
- **کنترل دسترسی** مبتنی بر نقش (RBAC)
- **تست خودکار** با pytest

---

## 🛠️ تکنولوژی‌ها

- **FastAPI** — فریم‌ورک وب
- **SQLModel** — ORM (SQLAlchemy + Pydantic)
- **PostgreSQL** — دیتابیس Production و تست‌های یکپارچه
- **JWT** — احراز هویت
- **Argon2** — هش رمز عبور
- **pytest** — تست
- **Docker** — کانتینر
- **Render** — deploy

---

## 🚀 اجرا

### تنظیم محیط اجرا

برنامه سه محیط دارد و محیط با متغیر `APP_ENV` انتخاب می‌شود:

- `development`: فایل `.env.development`
- `testing`: فایل `.env.testing`
- `production`: فقط متغیرهای محیطی سیستم/سرور؛ فایل env محلی بارگذاری نمی‌شود.

برای شروع توسعه محلی، فایل نمونه را کپی و مقادیرش را تنظیم کن:

```bash
cp .env.example .env.development
```

سپس برنامه را اجرا کن:

```bash
APP_ENV=development uvicorn main:app --reload
```

در Windows PowerShell:

```powershell
$env:APP_ENV = "development"
uvicorn main:app --reload
```

### اجرای تست‌ها

ابتدا وابستگی‌های توسعه و تست را نصب کن:

```bash
pip install -r requirements-dev.txt
```

فایل تنظیمات تست را آماده کن:

```bash
cp .env.testing.example .env.testing
```

در `.env.testing`، مقدارهای `DATABASE_URL` و `TEST_DATABASE_URL` باید دقیقاً به یک دیتابیس اختصاصی تست اشاره کنند. نام دیتابیس PostgreSQL مورد استفاده در تست‌های مخرب باید به `_test` ختم شود؛ برای مثال `petino_test`. هرگز دیتابیس Development یا Production را برای این تست‌ها استفاده نکن.

```bash
APP_ENV=testing pytest tests/ -v
```

در Windows PowerShell:

```powershell
$env:APP_ENV = "testing"
pytest tests/ -v
```

تست‌ها در `conftest.py` نیز محیط را بررسی می‌کنند و اجرای suite با `APP_ENV` غیر از `testing` را رد می‌کنند. Fixture مربوط به `clean_pg_db` علاوه بر محیط، URL و نام دیتابیس را پیش از اجرای `TRUNCATE` بررسی می‌کند.

### Production و Docker

در Production مقدارهای زیر را در تنظیمات محیطی سرویس میزبان تعریف کن:

- `APP_ENV=production`
- `DATABASE_URL`
- `SECRET_KEY`
- `CORS_ORIGINS`

فایل `.env.production` لازم نیست و Secretهای واقعی نباید داخل image یا Git قرار بگیرند.

Docker image فقط وابستگی‌های Runtime را نصب می‌کند و برنامه را با کاربر غیر root اجرا می‌کند. در زمان شروع کانتینر، ابتدا دستور `alembic upgrade head` اجرا می‌شود و فقط در صورت موفقیت، Uvicorn بالا می‌آید. بنابراین اگر دیتابیس در دسترس نباشد یا Migration شکست بخورد، API شروع به سرویس‌دهی نمی‌کند.

در حال حاضر این روش برای استقرار تک‌نمونه‌ای PETINO روی پلن رایگان Render انتخاب شده است. در صورت افزایش تعداد instanceها یا ارتقای پلن، بهتر است Migration به Pre-Deploy Command یا یک Job مستقل منتقل شود تا از اجرای هم‌زمان Migration توسط چند instance جلوگیری شود.

برای ساخت و اجرای محلی image:

```bash
docker build -t petino .
docker run -p 8000:8000 --env-file .env.development -e APP_ENV=development --name petino petino
```

سپس باز کن: **http://localhost:8000/docs**

> توجه: اگر PostgreSQL روی سیستم میزبان اجرا می‌شود، `localhost` داخل کانتینر به خود کانتینر اشاره می‌کند، نه سیستم میزبان. در این حالت باید Host دیتابیس را متناسب با سیستم‌عامل و شبکه Docker تنظیم کنی.

---

## ⚙️ متغیرهای محیطی

| متغیر | کاربرد |
|---|---|
| `APP_ENV` | انتخاب `development`، `testing` یا `production` |
| `DATABASE_URL` | اتصال دیتابیس برنامه |
| `TEST_DATABASE_URL` | اتصال اختصاصی تست‌های PostgreSQL؛ فقط در محیط Testing |
| `SECRET_KEY` | کلید امضای JWT |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | مدت اعتبار توکن |
| `DEBUG` | فعال/غیرفعال کردن Debug در FastAPI |
| `LOG_LEVEL` | سطح Logging |
| `SQL_ECHO` | نمایش SQLهای اجراشده |
| `CORS_ORIGINS` | مبدأهای مجاز فرانت‌اند، جداشده با کاما |
| `PORT` | پورت سرویس میزبان؛ در صورت تنظیم‌نشدن، مقدار پیش‌فرض `8000` استفاده می‌شود |

فایل‌های `.env.development` و `.env.testing` محلی هستند و نباید در Git commit شوند. فایل‌های `.env.example` و `.env.testing.example` فقط template هستند.

## 📚 مستندات API

بعد از اجرا:

- `/docs` — Swagger UI (تعاملی)
- `/redoc` — ReDoc (خوانا)
- `/openapi.json` — OpenAPI schema

### endpointهای اصلی

| متد | مسیر | دسترسی |
|---|---|---|
| POST | `/users/register/` | عمومی |
| POST | `/token` | عمومی |
| GET | `/users/me` | لاگین |
| PATCH | `/users/me/role` | لاگین |
| POST | `/pets/` | لاگین |
| GET | `/pets/` | لاگین |
| POST | `/businesses/` | لاگین |
| PATCH | `/businesses/{id}/status/{status}` | admin |
| GET | `/services/` | عمومی |
| GET | `/services/mine/` | provider |
| POST | `/services/` | provider |
| POST | `/bookings/` | owner |
| PATCH | `/bookings/{id}/status/{status}` | provider/admin |

---

## 🧪 تست

```bash
APP_ENV=testing pytest tests/ -v
```

تست‌ها شامل: auth، pets، businesses، services، bookings و سناریوهای هم‌زمانی رزرو هستند.

---

## 📁 ساختار پروژه

```
petino/
├── main.py
├── database.py
├── models.py
├── dependencies.py
├── security.py
├── logging_config.py
├── routers/
│   ├── auth.py
│   ├── users.py
│   ├── pets.py
│   ├── businesses.py
│   ├── services.py
│   ├── bookings.py
│   └── health.py
├── alembic/
│   └── versions/
├── tests/
├── .github/workflows/tests.yml
├── Dockerfile
├── .dockerignore
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

---

## 🔄 جریان کار

**صاحب پت (Owner):**
```
ثبت‌نام → افزودن پت → دیدن سرویس‌ها → رزرو
```

**ارائه‌دهنده (Provider):**
```
ثبت‌نام → ساخت کسب‌وکار → تأیید ادمین → ساخت سرویس → مدیریت رزرو
```

**ادمین (Admin):**
```
تأیید کسب‌وکارها → مدیریت کاربران → نظارت بر رزروها
```

---

## 🎯 نمونهٔ درخواست

### ثبت‌نام

```bash
curl -X POST http://localhost:8000/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "fullname": "Ali Rezaei",
    "username": "ali",
    "password": "ali123",
    "email": "ali@example.com",
    "phone": "09121234567"
  }'
```

### لاگین

```bash
curl -X POST http://localhost:8000/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=ali&password=ali123"
```

پاسخ:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

### ساخت پت

```bash
curl -X POST http://localhost:8000/pets/ \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name": "jessy", "species": "cat", "breed": "persian", "age": 5}'
```

---

## 📄 لایسنس

MIT License

---

## 👨‍💻 سازنده

**Moein** — [GitHub](https://github.com/moeinlab)

---

**⭐ اگه این پروژه برات مفید بود، ستاره بده!**
