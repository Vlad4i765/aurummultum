# auction/consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        print(f"WebSocket подключение от: {self.scope['user']}")
        
        if self.scope["user"].is_anonymous:
            print("Анонимный пользователь - отклоняем соединение")
            await self.close()
            return
        
        # Создаем группу для пользователя
        self.user = self.scope["user"]
        self.group_name = f"notifications_{self.user.id}"
        
        print(f"Добавляем пользователя {self.user.username} в группу {self.group_name}")
        
        # Присоединяемся к группе
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
        
        # Отправляем подтверждение подключения
        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'message': f'Подключен к группе {self.group_name}',
            'user_id': self.user.id,
            'username': self.user.username
        }))
        
        print(f"WebSocket соединение установлено для {self.user.username}")

    async def disconnect(self, close_code):
        print(f"WebSocket отключение для {self.user.username}, код: {close_code}")
        
        # Покидаем группу
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )

    # Получение сообщения от WebSocket
    async def receive(self, text_data):
        print(f"Получено сообщение от клиента: {text_data}")
        
        try:
            text_data_json = json.loads(text_data)
            message = text_data_json.get('message', '')
            
            print(f"Обрабатываем сообщение: {message}")
            
            # Эхо обратно клиенту для тестирования
            await self.send(text_data=json.dumps({
                'type': 'echo',
                'message': f'Эхо: {message}',
                'timestamp': str(timezone.now()) if 'timezone' in globals() else 'unknown'
            }))
            
        except json.JSONDecodeError as e:
            print(f"Ошибка парсинга JSON: {e}")
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Invalid JSON format'
            }))

    # Обработчик уведомлений из группы
    async def notification_message(self, event):
        print(f"Отправляем уведомление: {event}")
        
        message = event.get('message', '')
        notification_type = event.get('notification_type', 'notification')
        sender = event.get('sender', 'System')
        
        # Отправляем уведомление клиенту
        await self.send(text_data=json.dumps({
            'type': notification_type,
            'message': message,
            'sender': sender,
            'timestamp': event.get('timestamp', ''),
            'data': event.get('data', {})
        }))
        
        print(f"Уведомление отправлено клиенту: {message}")

    # Обработчик сообщений чата
    async def chat_message(self, event):
        print(f"Отправляем сообщение чата: {event}")
        
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
            'sender': event.get('sender', 'Unknown'),
            'chat_id': event.get('chat_id', ''),
            'timestamp': event.get('timestamp', '')
        }))
