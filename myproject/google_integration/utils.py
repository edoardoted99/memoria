from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from allauth.socialaccount.models import SocialToken, SocialApp
from datetime import timedelta
from django.utils import timezone
from django.conf import settings


def get_tasks(user):
    token = SocialToken.objects.get(account__user=user, account__provider='google')
    credentials = Credentials(
        token=token.token,
        refresh_token=token.token_secret,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET)
    try:
        service = build('tasks', 'v1', credentials=credentials)
        results = service.tasklists().list().execute()
        tasklists = results.get("items", [])

        while results.get("nextPageToken"):
            results = service.tasklists().list(pageToken=results.get("nextPageToken")).execute()
            tasklists = tasklists + results.get("items", [])

        id_list_memoria = next((tasklist['id'] for tasklist in tasklists if tasklist['title'] == "memoria"), None)
        if not id_list_memoria:
            id_list_memoria = service.tasklists().insert(body={"title": "memoria"}).execute().get('id')

        connections = service.tasks().list(tasklist=id_list_memoria).execute()
        tasks = connections.get('items')

        while connections.get('nextPageToken'):
            connections = service.tasks().list(tasklist=id_list_memoria,pageToken=connections['nextPageToken']).execute()
            tasks = tasks + connections.get('items')

        return tasks
    except Exception as e:
        print(e)
    return None


def get_all_tasks(user):
    token = SocialToken.objects.get(account__user=user, account__provider='google')
    credentials = Credentials(
        token=token.token,
        refresh_token=token.token_secret,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET
    )

    try:
        service = build('tasks', 'v1', credentials=credentials)

        results = service.tasklists().list().execute()
        tasklists = results.get("items", [])

        while results.get("nextPageToken"):
            results = service.tasklists().list(pageToken=results.get("nextPageToken")).execute()
            tasklists += results.get("items", [])

        all_tasks = []

        for tasklist in tasklists:
            tasklist_id = tasklist['id']
            tasklist_title = tasklist['title']

            connections = service.tasks().list(tasklist=tasklist_id).execute()
            tasks = connections.get('items', [])

            while connections.get('nextPageToken'):
                connections = service.tasks().list(tasklist=tasklist_id, pageToken=connections['nextPageToken']).execute()
                tasks += connections.get('items', [])

            all_tasks.append({'tasklist_title': tasklist_title, 'tasks': tasks, 'tasklist_id': tasklist_id})

        if not any(tasklist['tasklist_title'] == 'memoria' for tasklist in all_tasks):
            new_tasklist = service.tasklists().insert(body={"title": "memoria"}).execute()
            id_tasklist_memoria = new_tasklist['id']
            all_tasks.append({'tasklist_title': 'memoria', 'tasks': [], 'tasklist_id': id_tasklist_memoria})

        return all_tasks

    except Exception as e:
        print(f"An error occurred: {e}")
        return None


import requests
from rest_framework.exceptions import ValidationError

def refresh_google_token(refresh_token: str) -> str:
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'refresh_token': refresh_token,
        'grant_type': 'refresh_token',
    }
    response = requests.post(token_url, data=data)
    if not response.ok:
        print(f"Failed response: {response.status_code} - {response.text}")
        raise ValidationError('Failed to refresh access token from Google.')

    return response.json()


def post_google_task(user, body, tasklist_name='memoria'):
    token = SocialToken.objects.get(account__user=user, account__provider='google')
    credentials = Credentials(
        token=token.token,
        refresh_token=token.token_secret,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET
    )

    try:
        service = build('tasks', 'v1', credentials=credentials)
        results = service.tasklists().list().execute()
        tasklists = results.get("items", [])

        while results.get("nextPageToken"):
            results = service.tasklists().list(pageToken=results.get("nextPageToken")).execute()
            tasklists.extend(results.get("items", []))

        id_list = next((tasklist['id'] for tasklist in tasklists if tasklist['title'] == tasklist_name), None)
        if not id_list:
            id_list = service.tasklists().insert(body={"title": tasklist_name}).execute().get('id')

        task_response = service.tasks().insert(tasklist=id_list, body=body).execute()
        return task_response
    except Exception as e:
        print(e)
        return False


def refresh_token(user):
    try:
        token = SocialToken.objects.get(account__user=user, account__provider='google')

        if token.expires_at <= timezone.now():
            new_token = refresh_google_token(token.token_secret)
            token.token = new_token['access_token']
            token.token_secret = token.token_secret
            token.expires_at = timezone.now() + timedelta(seconds=int(new_token['expires_in']))
            token.save()
        return True
    except SocialToken.DoesNotExist:
        return False


def get_google_task_given_user_and_id_task(user, task_id):
    token = SocialToken.objects.get(account__user=user, account__provider='google')
    credentials = Credentials(
        token=token.token,
        refresh_token=token.token_secret,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET)
    try:
        service = build('tasks', 'v1', credentials=credentials)
        results = service.tasklists().list().execute()
        tasklists = results.get("items", [])
        while results.get("nextPageToken"):
            results = service.tasklists().list(pageToken=results.get("nextPageToken")).execute()
            tasklists = tasklists + results.get("items", [])

        id_list_memoria = next((tasklist['id'] for tasklist in tasklists if tasklist['title'] == "memoria"), None)
        if not id_list_memoria:
            id_list_memoria = service.tasklists().insert(body={"title": "memoria"}).execute().get('id')
        task = service.tasks().get(task=task_id, tasklist = id_list_memoria).execute()
        return task
    except Exception as e:
        print(e)
    return None

def get_calendar_events(user, start_date, end_date):
    """
    Fetches events from the user's primary Google Calendar between start_date and end_date.
    start_date and end_date should be datetime objects.
    """
    try:
        token = SocialToken.objects.get(account__user=user, account__provider='google')
        credentials = Credentials(
            token=token.token,
            refresh_token=token.token_secret,
            token_uri='https://oauth2.googleapis.com/token',
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET
        )

        service = build('calendar', 'v3', credentials=credentials)

        timeMin = start_date.isoformat() + 'Z'
        timeMax = end_date.isoformat() + 'Z'

        events_result = service.events().list(
            calendarId='primary',
            timeMin=timeMin,
            timeMax=timeMax,
            singleEvents=True,
            orderBy='startTime'
        ).execute()

        events = events_result.get('items', [])
        return events

    except SocialToken.DoesNotExist:
        print("Google SocialToken not found for user.")
        return None
    except Exception as e:
        print(f"An error occurred fetching calendar events: {e}")
        return None
