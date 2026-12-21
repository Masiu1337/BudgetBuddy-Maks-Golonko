from datetime import date
from decimal import Decimal
from django.contrib.auth import authenticate, login, logout
from django.db.models import ProtectedError, Sum
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Transaction, BudgetLimit
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    CategorySerializer,
    TransactionSerializer,
    BudgetLimitSerializer,
)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LoginView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password'],
        )
        if user is None:
            return Response(
                {'detail': 'Nieprawidłowy login lub hasło.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        login(request, user)
        return Response(
            {'id': user.id, 'username': user.username, 'email': user.email},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({'detail': 'Wylogowano pomyślnie.'}, status=status.HTTP_200_OK)


class CategoryListCreateView(generics.ListCreateAPIView):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            instance.delete()
        except ProtectedError:
            return Response(
                {'detail': 'Nie można usunąć kategorii, ponieważ ma przypisane transakcje.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class TransactionListCreateView(generics.ListCreateAPIView):
    serializer_class = TransactionSerializer

    def _parse_date(self, value, field_name):
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValidationError({field_name: 'Podaj datę w formacie RRRR-MM-DD.'})

    def get_queryset(self):
        queryset = Transaction.objects.select_related('category').filter(user=self.request.user)
        params = self.request.query_params

        category = params.get('category')
        if category:
            if not category.isdigit():
                raise ValidationError({'category': 'ID kategorii musi być liczbą.'})
            queryset = queryset.filter(category_id=int(category))

        tx_type = params.get('type')
        if tx_type:
            tx_type = tx_type.upper()
            if tx_type not in ('INCOME', 'EXPENSE'):
                raise ValidationError({'type': 'Dozwolone wartości to INCOME lub EXPENSE.'})
            queryset = queryset.filter(type=tx_type)

        date_from = params.get('date_from')
        if date_from:
            queryset = queryset.filter(date__gte=self._parse_date(date_from, 'date_from'))

        date_to = params.get('date_to')
        if date_to:
            queryset = queryset.filter(date__lte=self._parse_date(date_to, 'date_to'))

        search = params.get('search')
        if search:
            queryset = queryset.filter(description__icontains=search)

        ordering = params.get('ordering')
        allowed_ordering = ['date', '-date', 'amount', '-amount']
        if ordering in allowed_ordering:
            queryset = queryset.order_by(ordering)

        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TransactionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TransactionSerializer

    def get_queryset(self):
        return Transaction.objects.select_related('category').filter(user=self.request.user)


class BudgetLimitListCreateView(generics.ListCreateAPIView):
    serializer_class = BudgetLimitSerializer

    def get_queryset(self):
        return BudgetLimit.objects.select_related('category').filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BudgetLimitDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BudgetLimitSerializer

    def get_queryset(self):
        return BudgetLimit.objects.select_related('category').filter(user=self.request.user)


class SummaryView(APIView):
    def get(self, request):
        month_param = request.query_params.get('month')
        if month_param:
            try:
                year_str, month_str = month_param.split('-')
                if len(year_str) != 4:
                    raise ValueError
                year, month_num = int(year_str), int(month_str)
                month_start = date(year, month_num, 1)
            except (ValueError, TypeError):
                return Response(
                    {'month': 'Podaj miesiąc w formacie RRRR-MM.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            today = date.today()
            year, month_num = today.year, today.month
            month_start = date(year, month_num, 1)

        month_tx = Transaction.objects.filter(
            user=request.user,
            date__year=year,
            date__month=month_num,
        )

        income_total = (
            month_tx.filter(type='INCOME').aggregate(total=Sum('amount'))['total']
            or Decimal('0.00')
        )
        expense_total = (
            month_tx.filter(type='EXPENSE').aggregate(total=Sum('amount'))['total']
            or Decimal('0.00')
        )
        balance = income_total - expense_total

        limits = BudgetLimit.objects.select_related('category').filter(
            user=request.user,
            month=month_start,
        )
        overall_limit_obj = limits.filter(category__isnull=True).first()
        overall_limit = None
        if overall_limit_obj:
            limit_val = overall_limit_obj.limit_amount
            percent = round(float(expense_total / limit_val * 100), 1)
            exceeded = expense_total > limit_val
            warning = None
            if exceeded:
                warning = 'Przekroczono miesięczny limit wydatków!'
            elif percent >= 80:
                warning = 'Zbliżasz się do miesięcznego limitu wydatków.'
            overall_limit = {
                'limit_amount': f'{limit_val:.2f}',
                'remaining': f'{limit_val - expense_total:.2f}',
                'percentage_used': percent,
                'exceeded': exceeded,
                'warning': warning,
            }

        expenses_by_cat = dict(
            month_tx.filter(type='EXPENSE')
            .order_by()
            .values('category_id')
            .annotate(total=Sum('amount'))
            .values_list('category_id', 'total')
        )
        category_limits = []
        for lim in limits.filter(category__isnull=False):
            spent = expenses_by_cat.get(lim.category_id, Decimal('0.00'))
            limit_val = lim.limit_amount
            percent = round(float(spent / limit_val * 100), 1)
            category_limits.append({
                'category': lim.category_id,
                'category_name': lim.category.name,
                'limit_amount': f'{limit_val:.2f}',
                'spent': f'{spent:.2f}',
                'remaining': f'{limit_val - spent:.2f}',
                'percentage_used': percent,
                'exceeded': spent > limit_val,
            })

        return Response({
            'month': month_start.strftime('%Y-%m'),
            'total_income': f'{income_total:.2f}',
            'total_expenses': f'{expense_total:.2f}',
            'balance': f'{balance:.2f}',
            'overall_limit': overall_limit,
            'category_limits': category_limits,
        })
