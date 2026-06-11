from django.contrib import admin
from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['id', 'owner', 'amount', 'category', 'is_income', 'date']
    list_filter = ['is_income', 'category', 'date']
    search_fields = ['owner__username', 'category', 'description']
    ordering = ['-date']
