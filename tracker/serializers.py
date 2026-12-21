from django.contrib.auth.models import User
from rest_framework import serializers
from .models import Category, Transaction, BudgetLimit


class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password'],
        )


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'type']

    def validate(self, attrs):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            name = attrs.get('name', getattr(self.instance, 'name', None))
            cat_type = attrs.get('type', getattr(self.instance, 'type', None))
            qs = Category.objects.filter(user=request.user, name=name, type=cat_type)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError("Masz już kategorię o tej nazwie i typie.")
        return attrs


class TransactionSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')

    class Meta:
        model = Transaction
        fields = ['id', 'category', 'category_name', 'amount', 'type', 'date', 'description']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            self.fields['category'].queryset = Category.objects.filter(user=request.user)

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Kwota musi być większa od zera.")
        return value

    def validate(self, attrs):
        category = attrs.get('category', getattr(self.instance, 'category', None))
        tx_type = attrs.get('type', getattr(self.instance, 'type', None))
        if category and tx_type and category.type != tx_type:
            raise serializers.ValidationError({
                'type': f'Typ transakcji nie zgadza się z typem wybranej kategorii ({category.get_type_display()}).'
            })
        return attrs


class BudgetLimitSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')

    class Meta:
        model = BudgetLimit
        fields = ['id', 'category', 'category_name', 'month', 'limit_amount']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            self.fields['category'].queryset = Category.objects.filter(user=request.user)

    def validate_limit_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Limit musi być większy od zera.")
        return value

    def validate_month(self, value):
        return value.replace(day=1)

    def validate(self, attrs):
        request = self.context.get('request')
        category = attrs.get('category', getattr(self.instance, 'category', None))
        month = attrs.get('month', getattr(self.instance, 'month', None))
        if category and category.type != 'EXPENSE':
            raise serializers.ValidationError(
                {'category': 'Limit można ustawić tylko dla kategorii wydatków.'}
            )
        if request and request.user.is_authenticated and month:
            qs = BudgetLimit.objects.filter(user=request.user, category=category, month=month)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                label = f'kategorii {category.name}' if category else 'budżetu ogólnego'
                raise serializers.ValidationError(
                    f'Limit dla {label} w tym miesiącu już istnieje.'
                )
        return attrs
