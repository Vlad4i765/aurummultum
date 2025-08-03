from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone

class UserProfile(models.Model):
    CIS_COUNTRIES = [
        ('RU', 'Россия'),
        ('BY', 'Беларусь'),
        ('KZ', 'Казахстан'),
        ('KG', 'Кыргызстан'),
        ('TJ', 'Таджикистан'),
        ('UZ', 'Узбекистан'),
        ('AM', 'Армения'),
        ('AZ', 'Азербайджан'),
        ('MD', 'Молдова'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    last_name = models.CharField('Фамилия', max_length=100)
    first_name = models.CharField('Имя', max_length=100)
    middle_name = models.CharField('Отчество', max_length=100, blank=True)
    citizenship = models.CharField('Гражданство', max_length=2, choices=CIS_COUNTRIES)
    phone = models.CharField('Номер телефона', max_length=20)
    email = models.EmailField('Email')
    is_approved = models.BooleanField('Подтвержден', default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.last_name} {self.first_name}"
    
    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'

class Category(models.Model):
    name = models.CharField('Название', max_length=100)
    description = models.TextField('Описание', blank=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

class Lot(models.Model):
    STATUS_CHOICES = [
        ('active', 'Активный'),
        ('completed', 'Завершен'),
        ('cancelled', 'Отменен'),
    ]
    
    title = models.CharField('Название', max_length=200)
    description = models.TextField('Описание')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name='Категория')
    starting_price = models.DecimalField('Стартовая цена', max_digits=10, decimal_places=2)
    current_price = models.DecimalField('Текущая цена', max_digits=10, decimal_places=2)
    start_date = models.DateTimeField('Дата начала')
    end_date = models.DateTimeField('Дата окончания')
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='active')
    views = models.PositiveIntegerField('Просмотры', default=0)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Создан пользователем')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('lot_detail', kwargs={'pk': self.pk})
    
    def is_active(self):
        now = timezone.now()
        return self.status == 'active' and self.start_date <= now <= self.end_date
    
    class Meta:
        verbose_name = 'Лот'
        verbose_name_plural = 'Лоты'
        ordering = ['-created_at']

class LotImage(models.Model):
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField('Изображение', upload_to='lot_images/')
    is_main = models.BooleanField('Главное изображение', default=False)
    
    def __str__(self):
        return f"Изображение для {self.lot.title}"
    
    class Meta:
        verbose_name = 'Изображение лота'
        verbose_name_plural = 'Изображения лотов'

class Bid(models.Model):
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE, related_name='bids')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField('Сумма ставки', max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Ставка {self.amount} на {self.lot.title}"
    
    class Meta:
        verbose_name = 'Ставка'
        verbose_name_plural = 'Ставки'
        ordering = ['-created_at']

class LotView(models.Model):
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    ip_address = models.GenericIPAddressField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['lot', 'user', 'ip_address']

class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'lot']
        verbose_name = 'Список желаемого'
        verbose_name_plural = 'Списки желаемого'

class LotTracking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'lot']
        verbose_name = 'Отслеживание лота'
        verbose_name_plural = 'Отслеживания лотов'

class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('bid', 'Новая ставка'),
        ('lot_end', 'Окончание лота'),
        ('message', 'Сообщение'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    type = models.CharField('Тип', max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField('Заголовок', max_length=200)
    message = models.TextField('Сообщение')
    is_read = models.BooleanField('Прочитано', default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ['-created_at']

class Chat(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chats')
    admin = models.ForeignKey(User, on_delete=models.CASCADE, related_name='admin_chats')
    subject = models.CharField('Тема', max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField('Активный', default=True)
    
    class Meta:
        verbose_name = 'Чат'
        verbose_name_plural = 'Чаты'

class ChatMessage(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField('Сообщение')
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField('Прочитано', default=False)
    
    def __str__(self):
        # Исправленный метод __str__ - убираем лишние выводы
        return f"{self.sender.username}: {self.message[:30]}{'...' if len(self.message) > 30 else ''}"

    class Meta:
        verbose_name = 'Сообщение чата'
        verbose_name_plural = 'Сообщения чата'
        ordering = ['created_at']
