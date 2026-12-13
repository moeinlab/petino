# ۱) تصویر پایه (پایتون ۳.۱۲)
FROM python:3.12-slim

# ۲) پوشهٔ کار
WORKDIR /app

# ۳) کپی requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ۴) کپی کد
COPY . .

# ۵) پورت
EXPOSE 8000

ENV PYTHONPATH=/app

# ۶) اجرا
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]