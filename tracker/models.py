from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    TYPE_CHOICES = [
        ('INCOME', 'Przychód'),
        ('EXPENSE', 'Wydatek'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories')
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='EXPENSE')

    class Meta:
        unique_together = ('user', 'name', 'type')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"

class Transaction(models.Model):
    TYPE_CHOICES = [
        ('INCOME', 'Przychód'),
        ('EXPENSE', 'Wydatek'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='EXPENSE')
    date = models.DateField(db_index=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return f"{self.date} | {self.category.name}: {self.amount} zł"


class BudgetLimit(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budget_limits')
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, null=True, blank=True, related_name='limits'
    )
    month = models.DateField()
    limit_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('user', 'category', 'month')

    def __str__(self):
        cat_name = self.category.name if self.category else "Limit ogólny"
        return f"{cat_name} ({self.month.strftime('%Y-%m')}): {self.limit_amount} zł"


