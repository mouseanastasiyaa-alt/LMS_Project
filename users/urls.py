from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, PaymentListAPIView, RegisterView, CustomTokenObtainPairView
from rest_framework_simplejwt.views import TokenRefreshView

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    path('', include(router.urls)),
    path('payments/', PaymentListAPIView.as_view(), name='payment-list'),
    path('token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),  # Вход по email
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),       # Обновление токена
    path('register/', RegisterView.as_view(), name='register'),
]