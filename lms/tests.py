from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from lms.models import Course, Lesson, Subscription

User = get_user_model()


class LessonCRUDTests(APITestCase):
    def setUp(self):
        # Группа модераторов
        self.moderators_group = Group.objects.create(name='Moderators')

        # Обычный пользователь-владелец
        self.owner = User.objects.create_user(
            email='owner@test.com', password='pass12345'
        )
        # Другой обычный пользователь
        self.other_user = User.objects.create_user(
            email='other@test.com', password='pass12345'
        )
        # Модератор
        self.moderator = User.objects.create_user(
            email='moder@test.com', password='pass12345'
        )
        self.moderator.groups.add(self.moderators_group)

        # Курс и урок, принадлежащие owner
        self.course = Course.objects.create(
            title='Тестовый курс', description='desc', owner=self.owner
        )
        self.lesson = Lesson.objects.create(
            course=self.course,
            title='Тестовый урок',
            description='desc',
            owner=self.owner,
        )

    # ---------- Создание урока ----------

    def test_create_lesson_by_owner(self):
        self.client.force_authenticate(user=self.owner)
        data = {
            'course': self.course.id,
            'title': 'Новый урок',
            'description': 'desc',
        }
        response = self.client.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['owner'], self.owner.id)

    def test_create_lesson_by_moderator_forbidden(self):
        self.client.force_authenticate(user=self.moderator)
        data = {
            'course': self.course.id,
            'title': 'Новый урок',
        }
        response = self.client.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_lesson_unauthenticated(self):
        data = {
            'course': self.course.id,
            'title': 'Новый урок',
        }
        response = self.client.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # ---------- Получение урока ----------

    def test_get_own_lesson(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], self.lesson.title)

    def test_get_lesson_by_moderator(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.get(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_foreign_lesson_forbidden(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------- Обновление урока ----------

    def test_update_own_lesson(self):
        self.client.force_authenticate(user=self.owner)
        data = {'title': 'Обновлённый урок'}
        response = self.client.patch(
            f'/api/lessons/{self.lesson.id}/', data, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, 'Обновлённый урок')

    def test_update_lesson_by_moderator(self):
        self.client.force_authenticate(user=self.moderator)
        data = {'title': 'Обновлено модератором'}
        response = self.client.patch(
            f'/api/lessons/{self.lesson.id}/', data, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_foreign_lesson_forbidden(self):
        self.client.force_authenticate(user=self.other_user)
        data = {'title': 'Чужое изменение'}
        response = self.client.patch(
            f'/api/lessons/{self.lesson.id}/', data, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------- Удаление урока ----------

    def test_delete_own_lesson(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.delete(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lesson.objects.filter(id=self.lesson.id).exists())

    def test_delete_lesson_by_moderator_forbidden(self):
        self.client.force_authenticate(user=self.moderator)
        response = self.client.delete(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Lesson.objects.filter(id=self.lesson.id).exists())

    def test_delete_foreign_lesson_forbidden(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.delete(f'/api/lessons/{self.lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ---------- Валидатор ссылки ----------

    def test_create_lesson_with_youtube_link(self):
        self.client.force_authenticate(user=self.owner)
        data = {
            'course': self.course.id,
            'title': 'Урок с ютубом',
            'video_link': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        }
        response = self.client.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_lesson_with_foreign_link(self):
        self.client.force_authenticate(user=self.owner)
        data = {
            'course': self.course.id,
            'title': 'Урок со сторонней ссылкой',
            'video_link': 'https://stepik.org/course/1',
        }
        response = self.client.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('video_link', response.data)


class SubscriptionTests(APITestCase):
    def setUp(self):
        self.moderators_group = Group.objects.create(name='Moderators')
        self.user = User.objects.create_user(
            email='sub_user@test.com', password='pass12345'
        )
        self.course = Course.objects.create(
            title='Курс для подписки', description='desc', owner=self.user
        )

    def test_subscribe(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            '/api/subscribe/', {'course_id': self.course.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка добавлена')
        self.assertTrue(
            Subscription.objects.filter(user=self.user, course=self.course).exists()
        )

    def test_unsubscribe(self):
        Subscription.objects.create(user=self.user, course=self.course)
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            '/api/subscribe/', {'course_id': self.course.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка удалена')
        self.assertFalse(
            Subscription.objects.filter(user=self.user, course=self.course).exists()
        )

    def test_subscribe_nonexistent_course(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(
            '/api/subscribe/', {'course_id': 999999}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_subscribe_unauthenticated(self):
        response = self.client.post(
            '/api/subscribe/', {'course_id': self.course.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_is_subscribed_flag(self):
        self.client.force_authenticate(user=self.user)
        # до подписки
        response = self.client.get(f'/api/courses/{self.course.id}/')
        self.assertFalse(response.data['is_subscribed'])
        # подписываемся
        self.client.post(
            '/api/subscribe/', {'course_id': self.course.id}, format='json'
        )
        # после подписки
        response = self.client.get(f'/api/courses/{self.course.id}/')
        self.assertTrue(response.data['is_subscribed'])