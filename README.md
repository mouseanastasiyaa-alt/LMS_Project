# LMS Project (API)

Это бэкенд-часть платформы для онлайн-обучения (LMS), разработанная с использованием Django и Django REST Framework (DRF).

## Функционал
- Кастомная модель пользователя (авторизация по email, поля: телефон, город, аватарка).
- CRUD для курсов (через ViewSet).
- CRUD для уроков (через Generic-классы).
- CRUD для пользователей (дополнительное задание).

## Стек технологий
- Python 3.14
- Django 6.1.4
- Django REST Framework
- Poetry (управление зависимостями)

## Как запустить проект локально

1. Склонируйте репозиторий:
   ```bash
   git clone <https://github.com/mouseanastasiyaa-alt/LMS_Project>
   cd LMS_Project
   
2. Установите зависимости:
    ```bash
   poetry install

3. Примените миграции:
    ```bash
    poetry run python manage.py migrate
   
4. Запустите сервер:
    ```bash
   poetry run python manage.py runserver
   
5. Перейдите по адресу http://127.0.0.1:8000/ (произойдет редирект на корень API).

## Основные эндпоинты

/api/courses/ — список курсов и создание.

/api/courses/{id}/ — детали курса, обновление, удаление.

/api/lessons/ — список уроков и создание.

/api/lessons/{id}/ — детали урока, обновление, удаление.

/api/users/ — список пользователей (доп. задание).

/api/users/{id}/ — редактирование профиля пользователя.
