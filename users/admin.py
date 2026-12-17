from django.contrib import admin
from .models import User, Payment

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0  # не добавлять пустые строки при открытии формы

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'phone', 'city', 'is_active')
    inlines = [PaymentInline]  # добавляем платежи на страницу пользователя


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'payment_date', 'paid_course', 'paid_lesson', 'amount', 'payment_method')
    list_filter = ('payment_method', 'paid_course', 'paid_lesson')