from django.core.management.base import BaseCommand
from django.utils import timezone
from auction.models import Lot, Notification

class Command(BaseCommand):
    help = 'Закрывает истекшие лоты'

    def handle(self, *args, **options):
        now = timezone.now()
        expired_lots = Lot.objects.filter(
            status='active',
            end_date__lt=now
        )
        
        count = 0
        for lot in expired_lots:
            lot.status = 'completed'
            lot.save()
            
            # Уведомляем отслеживающих пользователей
            from auction.models import LotTracking
            tracking_users = LotTracking.objects.filter(lot=lot)
            for tracking in tracking_users:
                Notification.objects.create(
                    user=tracking.user,
                    type='lot_end',
                    title=f'Лот "{lot.title}" завершен',
                    message=f'Торги по лоту завершились. Финальная цена: {lot.current_price} руб.'
                )
            
            count += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'Закрыто {count} истекших лотов')
        )
