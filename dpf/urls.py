from django.urls import path

from dpf import views

urlpatterns = [
    path('list/', views.gallery_list, name='gallery_list'),
    path('upload/', views.multi_upload, name='multi_upload'),
    path('mobile/', views.mobile_explorer, name='mobile_explorer'),
    path('mobile/all/', views.mobile_explorer_all, name='mobile_explorer_all'),
    path('gui/', views.upload_page)
]