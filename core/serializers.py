from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Transaction


class TransactionListSerializer(serializers.ModelSerializer):
    """Краткое представление для GET /transactions/ — только ключевые поля."""
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Transaction
        fields = ['id', 'amount', 'category', 'is_income', 'date', 'owner_username']
        read_only_fields = ['id', 'date', 'owner_username']


class TransactionDetailSerializer(serializers.ModelSerializer):
    """Полное представление для GET /transactions/<id>/, POST, PUT, PATCH."""
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ['id', 'owner', 'created_at', 'updated_at', 'owner_username']

    def validate_amount(self, value):
        """Сумма должна быть положительным числом."""
        if value <= 0:
            raise serializers.ValidationError('Сумма должна быть больше нуля.')
        return value

    def validate_category(self, value):
        """Категория не может быть пустой строкой."""
        if not value.strip():
            raise serializers.ValidationError('Категория не может быть пустой.')
        return value.strip()


class RegisterSerializer(serializers.ModelSerializer):
    """Регистрация нового пользователя. Возвращает токен."""
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        style={'input_type': 'password'},
    )
    password2 = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'},
        label='Подтверждение пароля',
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password': 'Пароли не совпадают.'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user
