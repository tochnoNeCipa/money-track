from rest_framework import viewsets, status, generics
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from drf_spectacular.utils import (
    extend_schema, extend_schema_view, OpenApiParameter, OpenApiExample
)
from drf_spectacular.types import OpenApiTypes
from django.db.models import Sum, Count

from .models import Transaction
from .serializers import (
    TransactionListSerializer,
    TransactionDetailSerializer,
    RegisterSerializer,
)
from .permissions import IsOwner


class RegisterView(generics.CreateAPIView):
    """
    POST /auth/register/
    Регистрация нового пользователя. Не требует авторизации.
    Возвращает токен для немедленного использования.
    """
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'message': f'Пользователь {user.username} успешно создан',
            'token': token.key,
            'user_id': user.id,
            'username': user.username,
        }, status=status.HTTP_201_CREATED)


@extend_schema_view(
    list=extend_schema(
        summary='Список транзакций',
        description=(
            'Возвращает все транзакции текущего пользователя. '
            'Поддерживает фильтрацию по категории (?category=Еда) '
            'и типу (?is_income=true/false).'
        ),
        parameters=[
            OpenApiParameter(
                name='category',
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                description='Фильтр по категории (частичное совпадение)',
                required=False,
            ),
            OpenApiParameter(
                name='is_income',
                type=OpenApiTypes.BOOL,
                location=OpenApiParameter.QUERY,
                description='true — только доходы, false — только расходы',
                required=False,
            ),
        ],
        responses={200: TransactionListSerializer(many=True)},
    ),
    create=extend_schema(
        summary='Создать транзакцию',
        description='Создаёт новую транзакцию. Владелец устанавливается автоматически.',
        examples=[
            OpenApiExample(
                name='Пример расхода',
                value={
                    'amount': '1200.00',
                    'category': 'Транспорт',
                    'description': 'Такси домой',
                    'is_income': False,
                },
                request_only=True,
            ),
            OpenApiExample(
                name='Пример дохода',
                value={
                    'amount': '50000.00',
                    'category': 'Зарплата',
                    'description': 'Зарплата за октябрь',
                    'is_income': True,
                },
                request_only=True,
            ),
        ],
    ),
    retrieve=extend_schema(summary='Получить транзакцию по ID'),
    update=extend_schema(summary='Полное обновление транзакции'),
    partial_update=extend_schema(summary='Частичное обновление транзакции'),
    destroy=extend_schema(summary='Удалить транзакцию'),
)
class TransactionViewSet(viewsets.ModelViewSet):
    """
    CRUD для финансовых транзакций.
    Каждый пользователь видит только свои транзакции.
    """
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        """Возвращать только транзакции текущего пользователя."""
        qs = Transaction.objects.filter(owner=self.request.user)
        # Фильтрация по категории (?category=Еда)
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category__icontains=category)
        # Фильтрация по типу (?is_income=true/false)
        is_income = self.request.query_params.get('is_income')
        if is_income is not None:
            qs = qs.filter(is_income=is_income.lower() == 'true')
        return qs

    def get_serializer_class(self):
        """Использовать разные сериализаторы для списка и деталей."""
        if self.action == 'list':
            return TransactionListSerializer
        return TransactionDetailSerializer

    def perform_create(self, serializer):
        """Автоматически назначить владельца при создании."""
        serializer.save(owner=self.request.user)

    @extend_schema(
        summary='Баланс и топ категорий расходов',
        description=(
            'Особая бизнес-логика: возвращает сумму всех доходов, '
            'сумму всех расходов, итоговый баланс (доходы − расходы) '
            'и топ-3 категории по расходам.'
        ),
    )
    @action(detail=False, methods=['get'], url_path='balance')
    def balance(self, request):
        """
        GET /api/transactions/balance/
        Агрегированная статистика по финансам текущего пользователя.
        """
        qs = self.get_queryset()
        income = qs.filter(is_income=True).aggregate(
            total=Sum('amount')
        )['total'] or 0
        expenses = qs.filter(is_income=False).aggregate(
            total=Sum('amount')
        )['total'] or 0
        top_categories = list(
            qs.filter(is_income=False)
            .values('category')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('-total')[:3]
        )
        return Response({
            'income': income,
            'expenses': expenses,
            'balance': income - expenses,
            'top_expense_categories': top_categories,
        })
