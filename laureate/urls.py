from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='bihar_laureate'),
    path('nominate/', views.nominate, name='laureate_nominate'),
    path('partner-with-us/', views.partner, name='laureate_partner'),
]
