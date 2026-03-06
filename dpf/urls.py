from django.urls import path

from dpf import views

urlpatterns = [
    path('list/', views.gallery_list, name='gallery_list'),
    path('upload/', views.multi_upload, name='multi_upload'),
    path('gui/', views.upload_page)
]