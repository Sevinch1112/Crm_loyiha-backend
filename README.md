# EduMaster CRM Backend

O'quv markazi uchun ko'p-rolikli CRM tizimi backend qismi.

## Texnologiyalar

- **Framework**: Django 5.x + Django REST Framework
- **Ma'lumotlar bazasi**: PostgreSQL
- **Autentifikatsiya**: JWT (djangorestframework-simplejwt)
- **Fon jarayonlari**: Celery + Redis
- **SMS**: Eskiz.uz integration
- **Dokumentatsiya**: drf-spectacular (OpenAPI/Swagger)
- **Testlar**: pytest + pytest-django + factory_boy

## Rollar

- **SuperAdmin**: To'liq huquqlar
- **Administrator**: Ko'pchilik CRUD operatsiyalar
- **Teacher**: Faqat o'z guruhlari uchun CRUD
- **Accountant**: To'lovlar va moliyaviy hisobotlar
- **Student**: Faqat o'qish huquqlari

## O'rnatish

### 1. Loyihani klonlash va virtual muhit yaratish

\`\`\`bash
git clone <repository-url>
cd edumaster_crm
python -m venv venv
source venv/bin/activate  # Linux/Mac
# yoki
venv\Scripts\activate  # Windows
\`\`\`

### 2. Bog'liqliklarni o'rnatish

\`\`\`bash
pip install -r requirements.txt
\`\`\`

### 3. Muhit o'zgaruvchilarini sozlash

\`\`\`bash
cp .env.example .env
# .env faylini tahrirlang va kerakli qiymatlarni kiriting
\`\`\`

### 4. Ma'lumotlar bazasini sozlash

\`\`\`bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
\`\`\`

### 5. Demo ma'lumotlarni yuklash

\`\`\`bash
python scripts/seed_demo.py
\`\`\`

### 6. Serverni ishga tushirish

\`\`\`bash
python manage.py runserver
\`\`\`

### 7. Celery ishchi jarayonini ishga tushirish

\`\`\`bash
# Yangi terminal oynasida
celery -A config worker -l info
\`\`\`

## API Dokumentatsiya

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **OpenAPI Schema**: http://localhost:8000/api/schema/

## Admin Panel

http://localhost:8000/admin/

## Rollar bo'yicha login misollari

### SuperAdmin
- Username: superadmin
- Password: admin123

### Administrator  
- Username: admin
- Password: admin123

### Teacher
- Username: teacher1
- Password: teacher123

### Accountant
- Username: accountant
- Password: accountant123

### Student
- Username: student1
- Password: student123

## Asosiy ish oqimlari

### 1. Davomat + SMS
1. O'qituvchi davomatni belgilaydi
2. UNEXCUSED_ABSENT bo'lgan o'quvchilar ota-onasiga SMS yuboriladi
3. SMS log'da saqlanadi

### 2. Markaz yopildi e'loni
1. CalendarOverride orqali bekor qilingan darslar
2. Barcha tegishli o'quvchi va ota-onalarga SMS yuboriladi

### 3. Qarzdorlar
1. DebtSnapshot avtomatik yangilanadi
2. Qarzdor o'quvchilar ota-onasiga eslatma SMS yuboriladi
3. To'lov qilingandan keyin qarz hisobi yangilanadi

## Testlarni ishga tushirish

\`\`\`bash
pytest
# yoki coverage bilan
pytest --cov=apps
\`\`\`

## Loyiha tuzilmasi

\`\`\`
edumaster_crm/
├── manage.py
├── config/                 # Django sozlamalari
├── apps/
│   ├── accounts/          # Foydalanuvchilar va rollar
│   ├── core/              # Umumiy utilities
│   ├── courses/           # Kurslar
│   ├── rooms/             # Xonalar
│   ├── schedules/         # Dars jadvali
│   ├── groups/            # Guruhlar
│   ├── students/          # O'quvchilar
│   ├── payments/          # To'lovlar
│   ├── attendance/        # Davomat
│   ├── exams/             # Imtihonlar
│   ├── messaging/         # SMS xabarlari
│   ├── tasks/             # Vazifalar
│   └── settingshub/       # Sozlamalar va statistika
├── media/                 # Yuklangan fayllar
└── scripts/               # Utility skriptlar
\`\`\`

## API Endpoints

Barcha API endpoints `/api/` prefiksi bilan boshlanadi:

- `/api/auth/` - Autentifikatsiya
- `/api/courses/` - Kurslar
- `/api/rooms/` - Xonalar  
- `/api/groups/` - Guruhlar
- `/api/students/` - O'quvchilar
- `/api/payments/` - To'lovlar
- `/api/attendance/` - Davomat
- `/api/exams/` - Imtihonlar
- `/api/messaging/` - SMS
- `/api/tasks/` - Vazifalar
- `/api/settings/` - Sozlamalar

## Yordam

Muammolar yuzaga kelsa, GitHub Issues bo'limida xabar bering yoki loyiha maintainer'lari bilan bog'laning.
