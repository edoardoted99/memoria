from datetime import datetime
import re
from .models import Contact
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
from django.utils import timezone

def get_id_contact(text):
    match = re.match(r"^\((.*?)\)", text)
    if match:
        return match.group(1)
    return None

def transform_datetime(task):
    task['due'] = datetime.strptime(task['due'], "%Y-%m-%dT%H:%M:%S.%fZ")
    return task


def prepare_task(task):
    # Converti il campo 'updated' in un oggetto datetime
    task['updated'] = datetime.strptime(task['updated'], "%Y-%m-%dT%H:%M:%S.%fZ")
    
    # Se c'è una data di scadenza, convertila in datetime e verifica le condizioni
    if task.get('due'):
        task['due'] = datetime.strptime(task['due'], "%Y-%m-%dT%H:%M:%S.%fZ")
        # Rendere il datetime aware
        task['due'] = timezone.make_aware(task['due'], timezone.get_current_timezone())
        
        today = timezone.localdate()
        task_due_date = task['due'].date()

        if task_due_date == today:
            task['is_late'] = False
            task['is_to_do_today'] = True
        elif task['due'] < timezone.now():
            task['is_late'] = True
            task['is_to_do_today'] = False
        else:
            task['is_late'] = False
            task['is_to_do_today'] = False
    else:
        task['is_late'] = False
        task['is_to_do_today'] = False
    
    # Verifica se ci sono note e associa il contatto se esiste
    if task.get('notes'):
        match = re.match(r"^\((.*?)\)", task['notes'])
        if match:
            task['contact'] = Contact.objects.filter(resource_name=match.group(1)).first()
    

    return task
