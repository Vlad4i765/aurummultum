# auction_project/asgi.py
import os
from django.core.asgi import get_asgi_application

# Установите переменную окружения ПЕРЕД импортом routing
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auction.settings')

# Инициализируйте Django ASGI приложение рано, чтобы убедиться, что AppRegistry заполнен
django_asgi_app = get_asgi_application()
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import auction.routing


application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(
            auction.routing.websocket_urlpatterns
        )
    ),
})
