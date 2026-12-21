from django.urls import path
from .views import (
    RegisterView,
    LoginView,
    LogoutView,
    CategoryListCreateView,
    CategoryDetailView,
    TransactionListCreateView,
    TransactionDetailView,
    BudgetLimitListCreateView,
    BudgetLimitDetailView,
    SummaryView,
)

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    path('categories/', CategoryListCreateView.as_view(), name='category-list'),
    path('categories/<int:pk>/', CategoryDetailView.as_view(), name='category-detail'),
    path('transactions/', TransactionListCreateView.as_view(), name='transaction-list'),
    path('transactions/<int:pk>/', TransactionDetailView.as_view(), name='transaction-detail'),
    path('limits/', BudgetLimitListCreateView.as_view(), name='limit-list'),
    path('limits/<int:pk>/', BudgetLimitDetailView.as_view(), name='limit-detail'),
    path('summary/', SummaryView.as_view(), name='summary'),
]
