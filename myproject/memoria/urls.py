from django.contrib import admin
from django.urls import path, include
from .views import home, tasks_view, contacts_table, follow, tools, tool_status, contact_detail, email_debug, redirect_to_google_login, evening_planner, delete_evening_plan, search_contacts, search_followed_contacts, remind_toggle

urlpatterns = [
    path('', home, name='memoria-home'),
    path('contacts_table', contacts_table, name='memoria-contacts_table'),
    path('follow/<resource_name>', follow, name='memoria-follow'),
    path('remind/<resource_name>', remind_toggle, name='memoria-remind_toggle'),
    path('search_contacts/', search_contacts, name='memoria-search_contacts'),
    path('search_followed/', search_followed_contacts, name='memoria-search_followed'),
    path('tools', tools, name='memoria-tools'),
    path('tool-status/<int:tool_id>/', tool_status, name='memoria-tool_status'),
    path('contact/<str:resource_name>/', contact_detail, name='memoria-contact-detail'),
    path('email-debug/', email_debug, name='email_debug'),
    path('redirect_google_login/', redirect_to_google_login, name='redirect-google-login'),
    path('tasks', tasks_view, name='memoria-tasks'),
    path('evening-planner/', evening_planner, name='memoria-evening-planner'),
    path('evening-planner/<int:year>/<int:month>/', evening_planner, name='memoria-evening-planner'),
    path('delete-plan/<int:plan_id>/', delete_evening_plan, name='memoria-delete-evening-plan'),
]