from decimal import Decimal
from django.conf import settings
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, generics, status, serializers
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer, OpenApiResponse

from lms.models import Course, Lesson
from .models import User, Payment
from .permissions import IsSelfOrReadOnly
from .serializers import (
    UserSerializer,
    PublicUserSerializer,
    PaymentSerializer,
    RegisterSerializer,
    CustomTokenObtainPairSerializer,
)
from .services import (
    create_stripe_product,
    create_stripe_price,
    create_stripe_checkout_session,
    retrieve_stripe_session,
)

class CustomTokenObtainPairView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary='Получение JWT-токенов',
        description='Возвращает access/refresh токены, user_id, email и список групп.',
        request=inline_serializer(
            name='TokenRequest',
            fields={
                'email': serializers.EmailField(),
                'password': serializers.CharField(),
            },
        ),
        responses={
            200: inline_serializer(
                name='TokenResponse',
                fields={
                    'refresh': serializers.CharField(),
                    'access': serializers.CharField(),
                    'user_id': serializers.IntegerField(),
                    'email': serializers.EmailField(),
                    'groups': serializers.ListField(child=serializers.CharField()),
                },
            ),
        },
        tags=['auth'],
    )
    def post(self, request):
        serializer = CustomTokenObtainPairSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


@extend_schema(
    summary='Регистрация пользователя',
    description='Создаёт нового пользователя по email и паролю.',
    request=inline_serializer(
        name='RegisterRequest',
        fields={
            'email': serializers.EmailField(),
            'password': serializers.CharField(write_only=True),
        },
    ),
    responses={201: OpenApiResponse(description='Пользователь создан')},
    tags=['auth'],
)
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsSelfOrReadOnly]

    def get_serializer_class(self):
        if getattr(self, 'swagger_fake_view', False):
            return UserSerializer
        if self.action in ['update', 'partial_update']:
            return UserSerializer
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
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ("paid_course", "paid_lesson", "payment_method")
    ordering_fields = ("payment_date",)

class PaymentCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Создание платежа через Stripe',
        description=(
            'Создаёт продукт, цену и Checkout Session в Stripe, '
            'сохраняет ID и ссылку на оплату в модели Payment. '
            'Возвращает ссылку на оплату и данные платежа.'
        ),
        request=inline_serializer(
            name='PaymentCreateRequest',
            fields={
                'course_id': serializers.IntegerField(required=False),
                'lesson_id': serializers.IntegerField(required=False),
                'amount': serializers.DecimalField(max_digits=10, decimal_places=2),
                'payment_method': serializers.CharField(required=False),
            },
        ),
        responses={
            201: inline_serializer(
                name='PaymentCreateResponse',
                fields={
                    'payment_id': serializers.IntegerField(),
                    'payment_url': serializers.URLField(),
                    'stripe_product_id': serializers.CharField(),
                    'stripe_price_id': serializers.CharField(),
                    'stripe_session_id': serializers.CharField(),
                    'status': serializers.CharField(),
                },
            ),
            400: OpenApiResponse(description='Ошибка валидации или Stripe'),
        },
        tags=['payments'],
    )
    def post(self, request):
        from .serializers import PaymentCreateSerializer

        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        course = None
        lesson = None
        if data.get('course_id'):
            course = get_object_or_404(Course, id=data['course_id'])
            name = f'Курс: {course.title}'
        else:
            lesson = get_object_or_404(Lesson, id=data['lesson_id'])
            name = f'Урок: {lesson.title}'

        amount = Decimal(data['amount'])
        amount_kopecks = int(amount * 100)

        try:
            product = create_stripe_product(name=name)
            price = create_stripe_price(
                product_id=product['product_id'],
                amount=amount_kopecks,
            )
            session = create_stripe_checkout_session(
                price_id=price['price_id'],
                success_url='http://127.0.0.1:8000/api/payments/success/',
                cancel_url='http://127.0.0.1:8000/api/payments/cancel/',
                customer_email=request.user.email,
            )
        except Exception as e:
            return Response(
                {'error': f'Ошибка Stripe: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payment = Payment.objects.create(
            user=request.user,
            paid_course=course,
            paid_lesson=lesson,
            amount=amount,
            payment_method=data.get('payment_method', Payment.TRANSFER),
            stripe_product_id=product['product_id'],
            stripe_price_id=price['price_id'],
            stripe_session_id=session['session_id'],
            payment_url=session['url'],
            status='pending',
        )

        return Response(
            {
                'payment_id': payment.id,
                'payment_url': payment.payment_url,
                'stripe_product_id': payment.stripe_product_id,
                'stripe_price_id': payment.stripe_price_id,
                'stripe_session_id': payment.stripe_session_id,
                'status': payment.status,
            },
            status=status.HTTP_201_CREATED,
        )


class PaymentStatusAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary='Проверка статуса платежа',
        description='Получает статус сессии Stripe по payment_id и синхронизирует модель Payment.',
        responses={
            200: inline_serializer(
                name='PaymentStatusResponse',
                fields={
                    'payment_id': serializers.IntegerField(),
                    'stripe_session_id': serializers.CharField(),
                    'stripe_status': serializers.CharField(),
                    'local_status': serializers.CharField(),
                },
            ),
            404: OpenApiResponse(description='Платёж не найден'),
        },
        tags=['payments'],
    )
    def get(self, request, payment_id):
        payment = get_object_or_404(Payment, id=payment_id, user=request.user)
        if not payment.stripe_session_id:
            return Response({'error': 'У платежа нет Stripe session'}, status=400)

        try:
            session = retrieve_stripe_session(payment.stripe_session_id)
        except Exception as e:
            return Response({'error': f'Ошибка Stripe: {str(e)}'}, status=400)

        payment.status = session.get('status') or payment.status
        payment.save(update_fields=['status'])

        return Response(
            {
                'payment_id': payment.id,
                'stripe_session_id': payment.stripe_session_id,
                'stripe_status': session.get('status'),
                'local_status': payment.status,
            }
        )

class PaymentSuccessView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'message': 'Оплата успешно завершена'})


class PaymentCancelView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({'message': 'Оплата отменена'})