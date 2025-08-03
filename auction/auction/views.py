from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Max, Count
from django.utils import timezone
from django.core.paginator import Paginator
from .models import *
from .forms import *
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from .utils import send_notification, send_chat_message
from django.views.decorators.http import require_http_methods
from django.contrib.auth import logout


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def home(request):
    active_lots = Lot.objects.filter(
        status='active',
        start_date__lte=timezone.now(),
        end_date__gte=timezone.now()
    ).order_by('-created_at')
    
    # Самый просматриваемый лот
    most_viewed_lot = Lot.objects.filter(
        status='active',
        start_date__lte=timezone.now(),
        end_date__gte=timezone.now()
    ).order_by('-views').first()
    
    paginator = Paginator(active_lots, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'most_viewed_lot': most_viewed_lot,
    }
    return render(request, 'auction/home.html', context)

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from .forms import UserRegistrationForm, UserProfileForm

def register(request):
    if request.method == 'POST':
        user_form = UserRegistrationForm(request.POST)
        profile_form = UserProfileForm(request.POST)

        if user_form.is_valid() and profile_form.is_valid():
            # Создаём пользователя
            user = user_form.save()

            # Получаем созданный через сигнал профиль
            profile = user.userprofile

            # Обновляем профиль данными из формы
            profile_form = UserProfileForm(request.POST, instance=profile)
            profile_form.full_clean()  # проверка на всякий случай
            profile_form.save()

            messages.success(request, 'Регистрация прошла успешно! Ожидайте подтверждения администратора.')
            login(request, user)
            return redirect('home')
    else:
        user_form = UserRegistrationForm()
        profile_form = UserProfileForm()

    return render(request, 'registration/register.html', {
        'user_form': user_form,
        'profile_form': profile_form
    })


def lot_detail(request, pk):
    lot = get_object_or_404(Lot, pk=pk)
    
    # Увеличиваем счетчик просмотров
    lot.views += 1
    lot.save()
    
    # Получаем ставки
    bids = lot.bids.all().order_by('-created_at')[:10]
    
    # Проверяем, есть ли лот в избранном и отслеживается ли
    in_wishlist = False
    is_tracking = False
    
    if request.user.is_authenticated:
        in_wishlist = Wishlist.objects.filter(user=request.user, lot=lot).exists()
        is_tracking = LotTracking.objects.filter(user=request.user, lot=lot).exists()
    
    context = {
        'lot': lot,
        'bids': bids,
        'in_wishlist': in_wishlist,
        'is_tracking': is_tracking,
    }
    return render(request, 'auction/lot_detail.html', context)

@login_required
def place_bid(request, lot_id):
    lot = get_object_or_404(Lot, id=lot_id)
    
    # Проверяем, подтвержден ли пользователь
    try:
        profile = request.user.userprofile
        if not profile.is_approved:
            messages.error(request, 'Ваш аккаунт еще не подтвержден администратором.')
            return redirect('lot_detail', pk=lot_id)
    except UserProfile.DoesNotExist:
        messages.error(request, 'Профиль пользователя не найден.')
        return redirect('lot_detail', pk=lot_id)
    
    if not lot.is_active():
        messages.error(request, 'Лот неактивен.')
        return redirect('lot_detail', pk=lot_id)
    
    if request.method == 'POST':
        form = BidForm(request.POST)
        if form.is_valid():
            bid_amount = form.cleaned_data['amount']
            
            if bid_amount <= lot.current_price:
                messages.error(request, 'Ставка должна быть больше текущей цены.')
                return redirect('lot_detail', pk=lot_id)
            
            # Создаем ставку
            bid = form.save(commit=False)
            bid.lot = lot
            bid.user = request.user
            bid.save()
            
            # Обновляем текущую цену лота
            lot.current_price = bid_amount
            lot.save()
            
            # Отправляем уведомления отслеживающим пользователям
            tracking_users = LotTracking.objects.filter(lot=lot).exclude(user=request.user)
            for tracking in tracking_users:
                notification = Notification.objects.create(
                    user=tracking.user,
                    type='bid',
                    title=f'Новая ставка на лот "{lot.title}"',
                    message=f'Пользователь сделал ставку {bid_amount} руб.'
                )

                send_notification(tracking.user.id, {
                    'id': notification.id,
                    'type': 'bid',
                    'title': notification.title,
                    'message': notification.message,
                    'lot_id': lot.id,
                    'lot_title': lot.title,
                    'bid_amount': bid_amount,
                    'created_at': notification.created_at.isoformat()
                })
            
            messages.success(request, 'Ставка успешно размещена!')
            return redirect('lot_detail', pk=lot_id)
    
    return redirect('lot_detail', pk=lot_id)

@login_required
@require_POST
def toggle_wishlist(request, lot_id):
    lot = get_object_or_404(Lot, id=lot_id)
    wishlist_item, created = Wishlist.objects.get_or_create(
        user=request.user,
        lot=lot
    )
    
    if not created:
        wishlist_item.delete()
        in_wishlist = False
        message = "Лот удален из избранного"
    else:
        in_wishlist = True
        message = "Лот добавлен в избранное"
    
    return JsonResponse({
        'in_wishlist': in_wishlist,
        'message': message
    })

@login_required
@require_POST
def toggle_tracking(request, lot_id):
    lot = get_object_or_404(Lot, id=lot_id)
    tracking_item, created = LotTracking.objects.get_or_create(
        user=request.user,
        lot=lot
    )
    
    if not created:
        tracking_item.delete()
        is_tracking = False
        message = "Отслеживание лота отключено"
    else:
        is_tracking = True
        message = "Лот добавлен в отслеживание"
    
    return JsonResponse({
        'is_tracking': is_tracking,
        'message': message
    })

@login_required
def wishlist(request):
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related('lot')
    return render(request, 'auction/wishlist.html', {'wishlist_items': wishlist_items})

@login_required
def notifications(request):
    notifications = Notification.objects.filter(user=request.user)
    
    # Отмечаем уведомления как прочитанные
    notifications.filter(is_read=False).update(is_read=True)
    
    return render(request, 'auction/notifications.html', {'notifications': notifications})

def is_admin(user):
    return user.is_staff or user.is_superuser

@user_passes_test(is_admin)
def admin_lots(request):
    lots = Lot.objects.all().order_by('-created_at')
    return render(request, 'auction/admin_lots.html', {'lots': lots})

@user_passes_test(is_admin)
def add_lot(request):
    if request.method == 'POST':
        form = LotForm(request.POST)
        if form.is_valid():
            lot = form.save(commit=False)
            lot.created_by = request.user
            lot.current_price = lot.starting_price
            lot.save()
            
            messages.success(request, 'Лот успешно создан!')
            return redirect('add_lot_images', lot_id=lot.id)
    else:
        form = LotForm()
    
    return render(request, 'auction/add_lot.html', {'form': form})

@user_passes_test(is_admin)
def add_lot_images(request, lot_id):
    lot = get_object_or_404(Lot, id=lot_id)
    
    if request.method == 'POST':
        form = LotImageForm(request.POST, request.FILES)
        if form.is_valid():
            image = form.save(commit=False)
            image.lot = lot
            image.save()
            
            messages.success(request, 'Изображение добавлено!')
            return redirect('add_lot_images', lot_id=lot_id)
    else:
        form = LotImageForm()
    
    images = lot.images.all()
    return render(request, 'auction/add_lot_images.html', {
        'form': form,
        'lot': lot,
        'images': images
    })

@user_passes_test(is_admin)
def admin_users(request):
    profiles = UserProfile.objects.all().order_by('-created_at')
    return render(request, 'auction/admin_users.html', {'profiles': profiles})

@user_passes_test(is_admin)
def approve_user(request, user_id):
    profile = get_object_or_404(UserProfile, user_id=user_id)
    profile.is_approved = True
    profile.save()
    
    # Отправляем уведомление пользователю
    notification = Notification.objects.create(
        user=profile.user,
        type='message',
        title='Аккаунт подтвержден',
        message='Ваш аккаунт был подтвержден администратором. Теперь вы можете делать ставки.'
    )
    
    send_notification(profile.user.id, {
        'id': notification.id,
        'type': 'approval',
        'title': notification.title,
        'message': notification.message,
        'created_at': notification.created_at.isoformat()
    })

    messages.success(request, f'Пользователь {profile} подтвержден.')
    return redirect('admin_users')

@user_passes_test(is_admin)
def admin_chats(request):
    chats = Chat.objects.filter(admin=request.user).order_by('-created_at')
    return render(request, 'auction/admin_chats.html', {'chats': chats})

@user_passes_test(is_admin)
def create_chat(request, user_id):
    user = get_object_or_404(User, id=user_id)
    
    if request.method == 'POST':
        subject = request.POST.get('subject')
        chat = Chat.objects.create(
            user=user,
            admin=request.user,
            subject=subject
        )
        
        # Отправляем уведомление пользователю
        notification = Notification.objects.create(
            user=user,
            type='message',
            title='Новый чат',
            message=f'Администратор создал чат: {subject}'
        )


        
        messages.success(request, 'Чат создан!')
        return redirect('chat_detail', chat_id=chat.id)
    
    return render(request, 'auction/create_chat.html', {'user': user})
@login_required
def chat_detail(request, chat_id):
    chat = get_object_or_404(Chat, id=chat_id)
    
    # Проверяем права доступа
    if not (chat.user == request.user or chat.admin == request.user):
        messages.error(request, 'У вас нет доступа к этому чату.')
        return redirect('home')
    
    if request.method == 'POST':
        form = ChatMessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.chat = chat
            message.sender = request.user
            message.save()
            
            # Отправляем уведомление получателю
            recipient = chat.admin if chat.user == request.user else chat.user
            notification = Notification.objects.create(
                user=recipient,
                type='message',
                title=f'Новое сообщение в чате "{chat.subject}"',
                message=message.message[:100] + '...' if len(message.message) > 100 else message.message
            )
            
            send_notification(recipient.id, {
                'id': notification.id,
                'type': 'chat_message',
                'title': notification.title,
                'message': notification.message,
                'chat_id': chat.id,
                'chat_subject': chat.subject,
                'sender_name': request.user.username,
                'sender_id': request.user.id,
                'full_message': message.message,
                'created_at': notification.created_at.isoformat()
            })
            
            send_chat_message(chat.id, {
                'message_id': message.id,
                'message': message.message,
                'sender_name': request.user.username,
                'sender_id': request.user.id,
                'created_at': message.created_at.isoformat()
            })

            return redirect('chat_detail', chat_id=chat_id)
    else:
        form = ChatMessageForm()
    
    # 🔥 ПРАВИЛЬНО - используем четкие имена
    chat_messages = chat.messages.all().order_by('created_at')
    
    return render(request, 'auction/chat_detail.html', {
        'chat': chat,
        'chat_messages': chat_messages,  # Переименовали
        'form': form
    })


@login_required
def user_chats(request):
    chats = Chat.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'auction/user_chats.html', {'chats': chats})

def get_wishlist_lot_ids(user):
    """Получить ID лотов в списке желаемого пользователя"""
    if user.is_authenticated:
        return list(Wishlist.objects.filter(user=user).values_list('lot_id', flat=True))
    return []

def get_tracking_lot_ids(user):
    """Получить ID отслеживаемых лотов пользователя"""
    if user.is_authenticated:
        return list(LotTracking.objects.filter(user=user).values_list('lot_id', flat=True))
    return []

def search_lots(request):
    query = request.GET.get('q', '')
    category = request.GET.get('category', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    
    lots = Lot.objects.filter(
        status='active',
        start_date__lte=timezone.now(),
        end_date__gte=timezone.now()
    )
    
    if query:
        lots = lots.filter(
            Q(title__iregex=query) | 
            Q(description__iregex=query)
        )
    
    if category:
        lots = lots.filter(category_id=category)
    
    if min_price:
        lots = lots.filter(current_price__gte=min_price)
    
    if max_price:
        lots = lots.filter(current_price__lte=max_price)
    
    lots = lots.order_by('-created_at')
    
    paginator = Paginator(lots, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    categories = Category.objects.all()
    
    context = {
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'category': category,
        'min_price': min_price,
        'max_price': max_price,
        'wishlist_lot_ids': get_wishlist_lot_ids(request.user),
        'tracking_lot_ids': get_tracking_lot_ids(request.user),
    }
    return render(request, 'auction/search_results.html', context)
@login_required
def notification_counts(request):
    """API для получения количества непрочитанных уведомлений и сообщений"""
    try:
        user = request.user
        print(f"Получаем счетчики для пользователя: {user}")
        
        # Пока у вас нет моделей Notification и Message, используем заглушки
        unread_notifications = 0
        unread_messages = 0
        
        # Когда создадите модели, раскомментируйте и исправьте:
        # try:
        #     from .models import Notification, Message
        #     unread_notifications = Notification.objects.filter(
        #         user=user, 
        #         is_read=False
        #     ).count()
        #     
        #     # Для сообщений нужно правильно настроить связи
        #     unread_messages = Message.objects.filter(
        #         chat__participants=user,
        #         is_read=False
        #     ).exclude(sender=user).count()
        # except ImportError:
        #     # Модели еще не созданы
        #     pass
        
        print(f"Счетчики: уведомления={unread_notifications}, сообщения={unread_messages}")
        
        return JsonResponse({
            'notifications': unread_notifications,
            'messages': unread_messages,
            'success': True
        })
        
    except Exception as e:
        print(f"Ошибка в notification_counts: {e}")
        return JsonResponse({
            'notifications': 0,
            'messages': 0,
            'success': False,
            'error': str(e)
        })

@login_required
@csrf_exempt
def mark_notifications_read(request):
    """Пометить все уведомления как прочитанные"""
    try:
        if request.method == 'POST':
            user = request.user
            print(f"Помечаем уведомления как прочитанные для: {user}")
            
            # Когда создадите модель Notification:
            # from .models import Notification
            # updated = Notification.objects.filter(
            #     user=user, 
            #     is_read=False
            # ).update(is_read=True)
            # print(f"Помечено как прочитанные: {updated} уведомлений")
            
            return JsonResponse({
                'success': True,
                'message': 'Уведомления помечены как прочитанные'
            })
        
        return JsonResponse({
            'success': False,
            'error': 'Метод не поддерживается'
        })
        
    except Exception as e:
        print(f"Ошибка в mark_notifications_read: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
@login_required
@csrf_exempt
def mark_messages_read(request):
    """Пометить все сообщения как прочитанные"""

@login_required
@require_http_methods(["GET"])
def check_new_messages(request, chat_id):
    """AJAX endpoint для проверки новых сообщений"""
    chat = get_object_or_404(Chat, id=chat_id)
    
    # Проверяем права доступа
    if request.user != chat.user and request.user != chat.admin:
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    last_message_id = request.GET.get('last_id', 0)
    try:
        last_message_id = int(last_message_id)
    except (ValueError, TypeError):
        last_message_id = 0
    
    # Получаем новые сообщения
    new_messages = ChatMessage.objects.filter(
        chat=chat,
        id__gt=last_message_id
    ).order_by('created_at')
    
    messages_data = []
    for message in new_messages:
        messages_data.append({
            'id': message.id,
            'message': message.message,
            'sender_id': message.sender.id,
            'sender_name': message.sender.username,
            'created_at': message.created_at.isoformat(),
        })
    
    # Исправленное обращение к связанным объектам
    total_messages_count = ChatMessage.objects.filter(chat=chat).count()
    
    return JsonResponse({
        'has_new_messages': len(messages_data) > 0,
        'new_messages': messages_data,
        'total_messages': total_messages_count
    })

@login_required
def logout_view(request):
    """Выход из аккаунта"""
    username = request.user.username
    logout(request)
    messages.success(request, f'Вы успешно вышли из аккаунта, {username}!')
    return redirect('/')

# Альтернативный вариант с POST запросом для безопасности
@login_required
@require_POST
def logout_post_view(request):
    """Выход из аккаунта через POST запрос"""
    username = request.user.username
    logout(request)
    messages.success(request, f'До свидания, {username}! Вы успешно вышли из системы.')
    return redirect('home')