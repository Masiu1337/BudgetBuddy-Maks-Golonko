from django.contrib.auth.models import User
from rest_framework import generics
from .models import Category, Transaction, BudgetLimit
from .serializers import CategorySerializer, TransactionSerializer, BudgetLimitSerializer


class CategoryListCreateView(generics.ListCreateAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def perform_create(self, serializer):
        serializer.save(user=User.objects.first())


class TransactionListCreateView(generics.ListCreateAPIView):
    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer

    def perform_create(self, serializer):
        serializer.save(user=User.objects.first())


class BudgetLimitListCreateView(generics.ListCreateAPIView):
    queryset = BudgetLimit.objects.all()
    serializer_class = BudgetLimitSerializer

    def perform_create(self, serializer):
        serializer.save(user=User.objects.first())
