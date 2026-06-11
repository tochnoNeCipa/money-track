from django.db import models
from django.contrib.auth.models import User
import datetime


class Transaction(models.Model):
    """
    Финансовая транзакция пользователя.
    Каждая транзакция принадлежит одному пользователю.
    """
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name='Владелец',
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Сумма',
    )
    category = models.CharField(
        max_length=100,
        verbose_name='Категория',
    )
    description = models.CharField(
        max_length=300,
        blank=True,
        verbose_name='Описание',
    )
    date = models.DateField(
        default=datetime.date.today,
        verbose_name='Дата',
    )
    is_income = models.BooleanField(
        default=False,
        verbose_name='Доход',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = 'Транзакция'
        verbose_name_plural = 'Транзакции'

    def __str__(self):
        kind = 'Доход' if self.is_income else 'Расход'
        return f'{self.owner.username}: {kind} {self.amount} — {self.category}'
