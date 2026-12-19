from rest_framework import viewsets, generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from .models import User, Payment
from .serializers import (
    UserSerializer,
    PublicUserSerializer,
    PaymentSerializer,
    RegisterSerializer,
    CustomTokenObtainPairSerializer
)
from .permissions import IsSelfOrReadOnly
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter


class CustomTokenObtainPairView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CustomTokenObtainPairSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]  # Доступно всем без токена


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsSelfOrReadOnly]

    def get_serializer_class(self):
        # Свой профиль (retrieve/update самого себя) — полный сериализатор
        if self.action in ['update', 'partial_update']:
            return UserSerializer
        # Просмотр: если смотрим чужой профиль — публичный сериализатор
        if self.action == 'retrieve':
            obj = self.get_object()
            if obj == self.request.user:
                return UserSerializer
            return PublicUserSerializer
        return UserSerializer

    def get_queryset(self):
        return User.objects.all()


class PaymentListAPIView(generics.ListAPIView):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]   # <-- ДОБАВИТЬ
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ("paid_course", "paid_lesson", "payment_method")
    ordering_fields = ("payment_date",)