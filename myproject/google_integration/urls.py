from django.contrib import admin
from django.urls import path, include
from .views import login, update_contacts, delete_task, create_task

urlpatterns = [
    path('', view=login, name='google-login'),
    path('update_contacts/', view=update_contacts, name='google-update_contacts'),
    path('create_task/', view=create_task, name='google-create_task'),
    path('delete_task/<task_id>', view= delete_task, name='google-delete_task'),
]
#http://127.0.0.1:8000/google/update_contacts