# auction/utils.py
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json

def send_notification(user_id, notification_data):
    """Отправка уведомления через WebSocket"""
    print(f"🔔 ОТПРАВЛЯЕМ УВЕДОМЛЕНИЕ user_id={user_id}: {notification_data}")
    
    channel_layer = get_channel_layer()
    if not channel_layer:
        print("❌ CHANNEL LAYER НЕ НАЙДЕН!")
        return False
    
    group_name = f"notifications_{user_id}"
    print(f"🔔 ОТПРАВЛЯЕМ В ГРУППУ: {group_name}")
    
    try:
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                'type': 'send_notification',
                'message': notification_data.get('message', ''),
                'data': notification_data
            }
        )
        print(f"✅ УВЕДОМЛЕНИЕ ОТПРАВЛЕНО В {group_name}")
        return True
    except Exception as e:
        print(f"❌ ОШИБКА ОТПРАВКИ: {e}")
        return False

def send_chat_message(chat_id, message_data):
    """Отправка сообщения в чат через WebSocket"""
    print(f"💬 ОТПРАВЛЯЕМ СООБЩЕНИЕ В ЧАТ chat_id={chat_id}: {message_data}")
    
    channel_layer = get_channel_layer()
    if not channel_layer:
        print("❌ CHANNEL LAYER НЕ НАЙДЕН!")
        return False
    
    # Группа для конкретного чата
    group_name = f"notifications_{chat_id}"
    print(f"💬 ОТПРАВЛЯЕМ В ГРУППУ ЧАТА: {group_name}")
    
    try:
        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                'type': 'send_chat_message',
                'message': message_data
            }
        )
        print(f"✅ СООБЩЕНИЕ ОТПРАВЛЕНО В ЧАТ {group_name}")
        return True
    except Exception as e:
        print(f"❌ ОШИБКА ОТПРАВКИ В ЧАТ: {e}")
        return False
