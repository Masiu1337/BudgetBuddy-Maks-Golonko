from rest_framework import serializers
from .models import Category, Transaction, BudgetLimit


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'type']


class TransactionSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')

    class Meta:
        model = Transaction
        fields = ['id', 'category', 'category_name', 'amount', 'type', 'date', 'description']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Kwota musi być większa od zera.")
        return value


class BudgetLimitSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')

    class Meta:
        model = BudgetLimit
        fields = ['id', 'category', 'category_name', 'month', 'limit_amount']

    def validate_limit_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Limit musi być większy od zera.")
        return value
