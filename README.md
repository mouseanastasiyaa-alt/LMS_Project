# LMS Project (API)

Бэкенд-часть платформы для онлайн-обучения (LMS) на Django и Django REST Framework.

## Функционал
- Кастомная модель пользователя (авторизация по email: телефон, город, аватарка).
- CRUD для курсов (ViewSet) и уроков (Generic-классы).
- CRUD для пользователей.
- JWT-авторизация (access/refresh токены).
- Права доступа: модератор (`Moderators`) может просматривать и редактировать любые курсы/уроки, но не создавать и не удалять; обычный пользователь управляет только своими объектами (поле `owner`).
- Доп. задание: любой авторизованный пользователь может просматривать чужой профиль (без истории платежей), но редактировать — только свой.
- Фикстура группы `Moderators`: `users/fixtures/groups.json`.

## Стек технологий
- Python 3.14
- Django 6.1.4
- Django REST Framework, `djangorestframework-simplejwt`, `django-filter`
- PostgreSQL
- Poetry (или `requirements.txt`)

## Запуск проекта локально

1. Склонируйте репозиторий:
   ```bash
   git clone https://github.com/mouseanastasiyaa-alt/LMS_Project
   cd LMS_Project
   ```

2. Установите зависимости:
   ```bash
   poetry install
   ```
   или:
   ```bash
   pip install -r requirements.txt
   ```

3. Создайте файл `.env` на основе `.env.example` и заполните значения:
   ```bash
   cp .env.example .env
   ```
   Пример содержимого `.env`:
   ```env
   SECRET_KEY=change-me
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost

   DB_NAME=lms_db
   DB_USER=lms_user
   DB_PASSWORD=change-me
   DB_HOST=127.0.0.1
   DB_PORT=5432
   ```

4. Создайте пользователя и базу данных PostgreSQL (если ещё не созданы):
   ```bash
   psql -U postgres -c "CREATE USER lms_user WITH PASSWORD 'lms_password';"
   psql -U postgres -c "CREATE DATABASE lms_db OWNER lms_user;"
   ```

5. Примените миграции и загрузите фикстуру группы модераторов:
   ```bash
   poetry run python manage.py migrate
   poetry run python manage.py loaddata groups.json
   ```
   (или `python manage.py ...` без `poetry run`, если используете venv/pip)

6. Запустите сервер:
   ```bash
   poetry run python manage.py runserver
   ```

7. Перейдите по адресу http://127.0.0.1:8000/ — произойдёт редирект на `/api/`.

## Основные эндпоинты

### Авторизация и регистрация (доступны без токена)
- `POST /api/register/` — регистрация пользователя (email, password).
- `POST /api/token/` — получение пары access/refresh токенов (email, password).
- `POST /api/token/refresh/` — обновление access-токена.

### Курсы и уроки (требуют `Authorization: Bearer <access>`)
- `GET/POST /api/courses/` — список курсов / создание курса.
- `GET/PUT/PATCH/DELETE /api/courses/{id}/` — детали, обновление, удаление курса.
- `GET/POST /api/lessons/` — список уроков / создание урока.
- `GET/PUT/PATCH/DELETE /api/lessons/{id}/` — детали, обновление, удаление урока.

### Пользователи и платежи (требуют токен)
- `GET /api/users/` — список пользователей.
- `GET/PUT/PATCH/DELETE /api/users/{id}/` — профиль пользователя (чужой — только чтение, без `payments`; свой — полный).
- `GET /api/payments/` — список платежей (фильтры: `paid_course`, `paid_lesson`, `payment_method`; сортировка: `payment_date`).

## Права доступа
- **Модератор** (группа `Moderators`): просмотр и редактирование любых курсов/уроков; создание и удаление запрещены.
- **Обычный пользователь**: создаёт курсы/уроки (владелец проставляется автоматически), видит и редактирует/удаляет только свои объекты.