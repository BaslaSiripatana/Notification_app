from django.urls import path
from .views import (
    webhook, send_news,
    line_signup, line_callback,
    line_login, line_callback_login,   # << เพิ่มสองอันนี้
    complete_profile, get_news_feed,
    me, logout_view                    # ถ้าใช้ helper
)
from . import views

urlpatterns = [
    path('webhook/', webhook),
    path('send-news/', send_news),

    # SIGNUP (ของเดิม)
    path('line_signup/', line_signup, name='line_signup'),
    path('line_callback/', line_callback, name='line_callback'),

    # LOGIN (ใหม่)
    path('line_login/', line_login, name='line_login'),
    path('line_callback_login/', line_callback_login, name='line_callback_login'),

    path('complete-profile/', complete_profile, name='complete_profile'),
    path('news-feed/', get_news_feed),

    # helper
    path('me/', me),
    path('logout/', logout_view),
]

