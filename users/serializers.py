from rest_framework import serializers
from .models import User, Payment
from lms.serializers import CourseSerializer, LessonSerializer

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
        # Используем метод create_user, чтобы пароль автоматически захешировался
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


