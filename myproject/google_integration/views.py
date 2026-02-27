from django.shortcuts import render,redirect, reverse
from django.contrib.auth.decorators import login_required
from django.conf import settings
from memoria.models import Contact
from memoria.forms import TaskForm
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from allauth.socialaccount.models import SocialToken, SocialApp
from django.utils.dateparse import parse_datetime
from django.contrib import messages

def login(request):
    return redirect('accounts/')

@login_required
def update_contacts(request):
    token = SocialToken.objects.get(account__user=request.user, account__provider='google')

    credentials = Credentials(
        token=token.token,
        refresh_token=token.token_secret,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET
    )
    #https://developers.google.com/people/api/rest/v1/people.connections/list
    #https://developers.google.com/people/api/rest/v1/people
    #personFields="addresses,ageRanges,biographies,birthdays,calendarUrls,clientData,coverPhotos,emailAddresses,events,externalIds,genders,imClients,interests,locales,locations,memberships,metadata,miscKeywords,names,nicknames,occupations,organizations,phoneNumbers,photos,relations,sipAddresses,skills,urls,userDefined"

    service = build('people', 'v1', credentials=credentials)

    personFields = "biographies,birthdays,emailAddresses,genders,names,nicknames,occupations,organizations,phoneNumbers,photos,relations,skills,urls"
    connections = service.people().connections().list(resourceName='people/me', personFields=personFields).execute()
    contacts = connections.get('connections', [])

    while connections.get('nextPageToken'):
        connections = service.people().connections().list(
            resourceName='people/me', personFields=personFields, pageToken=connections['nextPageToken']).execute()
        contacts.extend(connections.get('connections', []))

    for contact in contacts:
        try:
            resource_name = contact["resourceName"].split('/')[-1]
            existing_contact = Contact.objects.filter(user=request.user, resource_name=resource_name).first()

            if existing_contact:
                # Update the existing contact, keeping the 'follow' field intact
                existing_contact.display_name = contact["names"][0].get("displayName", existing_contact.display_name)
                existing_contact.given_name = contact["names"][0].get("givenName", existing_contact.given_name)
                existing_contact.family_name = contact["names"][0].get("familyName", existing_contact.family_name)
                existing_contact.photo_url = contact.get("photos", [{}])[0].get("url", existing_contact.photo_url)
                existing_contact.primary_phone = contact.get("phoneNumbers", [{}])[0].get("value", existing_contact.primary_phone) if contact.get("phoneNumbers") else existing_contact.primary_phone
                existing_contact.primary_email = contact.get("emailAddresses", [{}])[0].get("value", existing_contact.primary_email) if contact.get("emailAddresses") else existing_contact.primary_email
                existing_contact.organization_name = contact.get("organizations", [{}])[0].get("name", existing_contact.organization_name) if contact.get("organizations") else existing_contact.organization_name
                existing_contact.organization_title = contact.get("organizations", [{}])[0].get("title", existing_contact.organization_title) if contact.get("organizations") else existing_contact.organization_title
                existing_contact.birthday_day = contact.get("birthdays", [{}])[0].get("date", {}).get("day", existing_contact.birthday_day) if contact.get("birthdays") else existing_contact.birthday_day
                existing_contact.birthday_month = contact.get("birthdays", [{}])[0].get("date", {}).get("month", existing_contact.birthday_month) if contact.get("birthdays") else existing_contact.birthday_month
                existing_contact.birthday_year = contact.get("birthdays", [{}])[0].get("date", {}).get("year", existing_contact.birthday_year) if contact.get("birthdays") else existing_contact.birthday_year
                existing_contact.gender = contact.get("genders", [{}])[0].get("value", existing_contact.gender) if contact.get("genders") else existing_contact.gender
                existing_contact.biography = contact.get("biographies", [{}])[0].get("value", existing_contact.biography) if contact.get("biographies") else existing_contact.biography
                existing_contact.nickname = contact.get("nicknames", [{}])[0].get("value", existing_contact.nickname) if contact.get("nicknames") else existing_contact.nickname
                existing_contact.occupation = contact.get("occupations", [{}])[0].get("value", existing_contact.occupation) if contact.get("occupations") else existing_contact.occupation
                existing_contact.skill = contact.get("skills", [{}])[0].get("value", existing_contact.skill) if contact.get("skills") else existing_contact.skill
                existing_contact.url = contact.get("urls", [{}])[0].get("value", existing_contact.url) if contact.get("urls") else existing_contact.url
                existing_contact.save()
            else:
                # Create a new contact
                Contact.objects.create(
                    user=request.user,
                    resource_name=resource_name,
                    display_name=contact["names"][0].get("displayName"),
                    given_name=contact["names"][0].get("givenName"),
                    family_name=contact["names"][0].get("familyName"),
                    photo_url=contact.get("photos", [{}])[0].get("url"),
                    primary_phone=contact.get("phoneNumbers", [{}])[0].get("value") if contact.get("phoneNumbers") else None,
                    primary_email=contact.get("emailAddresses", [{}])[0].get("value") if contact.get("emailAddresses") else None,
                    organization_name=contact.get("organizations", [{}])[0].get("name") if contact.get("organizations") else None,
                    organization_title=contact.get("organizations", [{}])[0].get("title") if contact.get("organizations") else None,
                    birthday_day=contact.get("birthdays", [{}])[0].get("date", {}).get("day") if contact.get("birthdays") else None,
                    birthday_month=contact.get("birthdays", [{}])[0].get("date", {}).get("month") if contact.get("birthdays") else None,
                    birthday_year=contact.get("birthdays", [{}])[0].get("date", {}).get("year") if contact.get("birthdays") else None,
                    gender=contact.get("genders", [{}])[0].get("value") if contact.get("genders") else None,
                    biography=contact.get("biographies", [{}])[0].get("value") if contact.get("biographies") else None,
                    nickname=contact.get("nicknames", [{}])[0].get("value") if contact.get("nicknames") else None,
                    occupation=contact.get("occupations", [{}])[0].get("value") if contact.get("occupations") else None,
                    skill=contact.get("skills", [{}])[0].get("value") if contact.get("skills") else None,
                    url=contact.get("urls", [{}])[0].get("value") if contact.get("urls") else None,
                )

        except Exception as e:
            print(e)

    redirect_url = request.POST.get('redirect_url', reverse('memoria-contacts_table'))
    messages.success(request, "Your contacts have been successfully updated!")
    return redirect(redirect_url)


@login_required
def delete_task(request, task_id):
    redirect_url = request.POST.get('redirect_url', reverse('memoria-home'))

    token = SocialToken.objects.get(account__user=request.user, account__provider='google')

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

        id_list_memoria = next((tasklist['id'] for tasklist in tasklists if tasklist['title'] == "memoria"), None)
        if not id_list_memoria:
            id_list_memoria = service.tasklists().insert(body={"title": "memoria"}).execute().get('id')

        # Delete the task
        service.tasks().delete(tasklist=id_list_memoria, task=task_id).execute()

        # Add success message
        messages.success(request, "Task was successfully deleted.")
    except Exception as e:
        print(e)
        # Add error message
        messages.error(request, "An error occurred while deleting the task.")

    return redirect(redirect_url)

@login_required
def create_task(request):
    redirect_url = request.POST.get('redirect_url', reverse('memoria-home'))
    if request.method == 'POST':
        resource_name = request.POST.get('contact')
        tasklist_id = request.POST.get('tasklist_id')
        contact = None
        
        if resource_name:
            contact = Contact.objects.filter(resource_name=resource_name).first()

        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            title = form.cleaned_data['title']
            notes = ""  # form.cleaned_data['notes']
            due = form.cleaned_data['due']

            if contact:
                notes = f"({contact.resource_name})-({contact.display_name})"  # : {notes}"

            if due:
                due = due.astimezone().isoformat()  # Convert to RFC3339

            token = SocialToken.objects.get(account__user=request.user, account__provider='google')
            credentials = Credentials(
                token=token.token,
                refresh_token=token.token_secret,
                token_uri='https://oauth2.googleapis.com/token',
                client_id=settings.GOOGLE_CLIENT_ID,
                client_secret=settings.GOOGLE_CLIENT_SECRET
            )

            try:
                service = build('tasks', 'v1', credentials=credentials)

                # Usa il tasklist_id fornito dal form
                if tasklist_id:
                    id_list_memoria = tasklist_id
                else:
                    # Se il tasklist_id non è fornito, usa il tasklist 'memoria' come fallback
                    results = service.tasklists().list().execute()
                    tasklists = results.get("items", [])
                    id_list_memoria = next((tasklist['id'] for tasklist in tasklists if tasklist['title'] == "memoria"), None)
                    if not id_list_memoria:
                        id_list_memoria = service.tasklists().insert(body={"title": "memoria"}).execute().get('id')

                task = {
                    'title': title,
                    'notes': notes,
                    'due': due,
                }
                service.tasks().insert(tasklist=id_list_memoria, body=task).execute()

                messages.success(request, f"Task '{title}' has been successfully added!")

            except Exception as e:
                print("error: ", e)
                messages.error(request, "An error occurred while creating the task.")

    return redirect(redirect_url)


