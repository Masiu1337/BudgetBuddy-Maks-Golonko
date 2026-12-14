from django.urls import path
from .views import (
    CategoryListCreateView,
    TransactionListCreateView,
    BudgetLimitListCreateView,
)

urlpatterns = [
    path('categories/', CategoryListCreateView.as_view(), name='category-list'),
    path('transactions/', TransactionListCreateView.as_view(), name='transaction-list'),
    path('limits/', BudgetLimitListCreateView.as_view(), name='limit-list'),
]
