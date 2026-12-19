from rest_framework import viewsets, generics
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter

from .models import Course, Lesson
from .serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModerator, IsNotModerator, IsOwner, IsOwnerOrModerator


# ---------- УРОКИ (Generic) ----------

class LessonListCreateAPIView(generics.ListCreateAPIView):
    """
    GET  /api/lessons/ — список уроков (обычный пользователь видит только свои,
                          модератор — все)
    POST /api/lessons/ — создание урока (только обычный пользователь, не модератор)
    """
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.groups.filter(name='Moderators').exists():
            return Lesson.objects.all()
        return Lesson.objects.filter(owner=user)

    def get_permissions(self):
        if self.request.method == 'POST':
            # Создавать могут только авторизованные НЕ-модераторы
            return [IsAuthenticated(), IsNotModerator()]
        # Просмотр — любой авторизованный (queryset ограничит своими)
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PUT/PATCH/DELETE /api/lessons/<id>/
    - обычный пользователь: только свой урок
    - модератор: любой урок, но DELETE запрещён
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrModerator]

    def get_permissions(self):
        if self.request.method == 'DELETE':
            # Удалять может только владелец-не-модератор
            return [IsAuthenticated(), IsNotModerator(), IsOwner()]
        # Чтение/редактирование — владелец или модератор
        return [IsAuthenticated(), IsOwnerOrModerator()]


# ---------- КУРСЫ (ViewSet) ----------

class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['title']
    ordering_fields = ['title']

    def get_queryset(self):
        user = self.request.user
        if user.groups.filter(name='Moderators').exists():
            return Course.objects.all()
        return Course.objects.filter(owner=user)

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            # Просмотр — любой авторизованный (queryset ограничит своими)
            permission_classes = [IsAuthenticated]
        elif self.action == 'create':
            # Создавать могут только НЕ-модераторы
            permission_classes = [IsAuthenticated, IsNotModerator]
        elif self.action in ['update', 'partial_update']:
            # Редактировать — владелец или модератор
            permission_classes = [IsAuthenticated, IsOwnerOrModerator]
        elif self.action == 'destroy':
            # Удалять — только владелец-не-модератор
            permission_classes = [IsAuthenticated, IsNotModerator, IsOwner]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


# ---------- УРОКИ (ViewSet, если используется) ----------

class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_queryset(self):
        user = self.request.user
        if user.groups.filter(name='Moderators').exists():
            return Lesson.objects.all()
        return Lesson.objects.filter(owner=user)

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [IsAuthenticated]
        elif self.action == 'create':
            permission_classes = [IsAuthenticated, IsNotModerator]
        elif self.action in ['update', 'partial_update']:
            permission_classes = [IsAuthenticated, IsOwnerOrModerator]
        elif self.action == 'destroy':
            permission_classes = [IsAuthenticated, IsNotModerator, IsOwner]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)