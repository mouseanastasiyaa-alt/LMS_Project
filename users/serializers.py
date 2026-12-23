from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Payment
from lms.serializers import CourseSerializer, LessonSerializer

User = get_user_model()


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('email', 'password')

    def create(self, validated_data):
        return User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password']
        )


class PaymentDetailSerializer(serializers.ModelSerializer):
    paid_course = CourseSerializer(read_only=True)
    paid_lesson = LessonSerializer(read_only=True)

    class Meta:
        model = Payment
        fields = ('id', 'payment_date', 'paid_course', 'paid_lesson', 'amount', 'payment_method')


class UserSerializer(serializers.ModelSerializer):
    payments = PaymentDetailSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ('id', 'email', 'phone', 'city', 'avatar', 'payments')


class PublicUserSerializer(serializers.ModelSerializer):
    """
    Публичный профиль: только общая информация, без истории платежей.
    """
    class Meta:
        model = User
        fields = ('id', 'email', 'phone', 'city', 'avatar')


class CustomTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(
        style={'input_type': 'password'},
        trim_whitespace=False,
        required=True
    )

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email is None or password is None:
            raise serializers.ValidationError("Необходимо указать email и пароль")

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError("Неверные учетные данные")

        if not user.check_password(password):
            raise serializers.ValidationError("Неверные учетные данные")

        if not user.is_active:
            raise serializers.ValidationError("Пользователь неактивен")

        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)

        groups_list = list(user.groups.values_list('name', flat=True))

        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user_id': user.id,
            'email': user.email,
            'groups': groups_list
        }

class PaymentCreateSerializer(serializers.Serializer):
    course_id = serializers.IntegerField(required=False)
    lesson_id = serializers.IntegerField(required=False)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)
    payment_method = serializers.ChoiceField(
        choices=Payment.PAYMENT_METHOD_CHOICES,
        required=False,
        default=Payment.TRANSFER,
    )

    def validate(self, attrs):
        if not attrs.get('course_id') and not attrs.get('lesson_id'):
            raise serializers.ValidationError(
                'Необходимо указать course_id или lesson_id'
            )
        if attrs.get('course_id') and attrs.get('lesson_id'):
            raise serializers.ValidationError(
                'Укажите что-то одно: course_id или lesson_id'
            )
        if not attrs.get('amount'):
            raise serializers.ValidationError('Необходимо указать amount')
        return attrs