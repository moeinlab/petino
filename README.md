```markdown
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
- **تست خودکار** با pytest (۳۰+ تست)

---

## 🛠️ تکنولوژی‌ها

- **FastAPI** — فریم‌ورک وب
- **SQLModel** — ORM (SQLAlchemy + Pydantic)
- **SQLite** — دیتابیس (dev)
- **JWT** — احراز هویت
- **Argon2** — هش رمز عبور
- **pytest** — تست
- **Docker** — کانتینر
- **Render** — deploy

---

## 🚀 اجرا

### با Docker (توصیه‌شده)

```bash
cp .env.example .env
docker build -t petino .
docker run -p 8000:8000 --env-file .env --name petino petino
```

### با Python (Local)

```bash
pip install -r requirements.txt
cp .env.example .env
fastapi dev main.py
```

سپس باز کن: **http://localhost:8000/docs**

---

## ⚙️ متغیرهای محیطی

فایل `.env`:

```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///petino.db
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

> ⚠️ هرگز `.env` را در Git commit نکن.

---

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
pytest tests/ -v
```

تست‌ها شامل: auth، pets، businesses، services، bookings.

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
│   └── bookings.py
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_pets.py
│   ├── test_businesses.py
│   ├── test_services.py
│   └── test_bookings.py
├── Dockerfile
├── requirements.txt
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
ثبت‌نام → ساخت کسب‌وکار → تأیید ادمین → ساخت سرویس → تأیید رزرو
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

**Moein** — [GitHub](https://github.com/YOUR_USERNAME)

---

**⭐ اگه این پروژه برات مفید بود، ستاره بده!**
```

---

## 📌 فقط دو چیز:

1. **کل این بلوک** (از `# 🐾 Petino` تا آخر) رو **یک‌جا** کپی کن.
2. توی `petino/README.md` بذار.

**همین!** ✅

بعدش `YOUR_USERNAME` رو عوض کن. و بریم Deploy؟ 🚀