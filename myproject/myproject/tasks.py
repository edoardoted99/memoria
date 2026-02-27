from celery import shared_task
from celery.utils.log import get_task_logger
from datetime import datetime, timedelta
from django.template.loader import render_to_string
from django.utils import timezone


logger = get_task_logger(__name__)


@shared_task
def sample_task():
    logger.info("The sample task just ran at %s", datetime.now())


@shared_task
def refresh_all_tokens():
    from django.contrib.auth.models import User
    users = User.objects.all()
    for user in users:
        update_google_token.delay(user.id)


@shared_task
def send():
    from django.utils import timezone
    from allauth.socialaccount.models import SocialToken
    from google_integration.utils import refresh_google_token
    from google_integration.utils import get_tasks
    from memoria.models import User, Contact
    from memoria.utils import prepare_task
    from django.template.loader import render_to_string
    from datetime import datetime, timedelta
    from groq import Groq
    from .utils import send_email

    for user in User.objects.all():
        try:
            response_content = ""
            contacts_summary = ""
            tasks_today = []
            past_tasks = []

            try:
                token = SocialToken.objects.get(account__user=user, account__provider='google')

                if token.expires_at <= timezone.now():
                    new_token = refresh_google_token(token.token_secret)
                    token.token = new_token['access_token']
                    token.expires_at = timezone.now() + timedelta(seconds=int(new_token['expires_in']))
                    token.save()

                tasks = get_tasks(user)
                tasks = tasks if tasks is not None else []

                today = timezone.now().date()

                for task in tasks:
                    due_date_str = task.get('due')
                    if due_date_str:
                        due_date = datetime.fromisoformat(due_date_str.replace("Z", "+00:00")).date()

                        if due_date == today:
                            tasks_today.append({
                                'title': task['title'],
                                'due_date': due_date.strftime('%d %B %Y'),
                                'notes': task.get('notes', 'No description available')
                            })
                        elif due_date < today:
                            past_tasks.append({
                                'title': task['title'],
                                'due_date': due_date.strftime('%d %B %Y'),
                                'notes': task.get('notes', 'No description available')
                            })

                contacts_to_call = Contact.objects.filter(user=user, remind=True)
                contacts_to_call = [contact for contact in contacts_to_call if contact.progress_remind_perc() == 100]

                contact_logs = {}
                for contact in contacts_to_call:
                    logs = contact.logs.order_by('-date')[:3]
                    logs_summary = "\n".join([f"{format(log.date, 'Y-m-d')}: {log.notes}" for log in logs])
                    contact_logs[contact] = logs_summary

                contacts_summary = "\n".join([
                    f"{contact.display_name}: {contact_logs[contact]}"
                    for contact in contacts_to_call
                ]) if contacts_to_call else "No contacts to call."

            except Exception as e:
                response_content += f"Error processing user tasks or contacts: {str(e)}\n"

            context = {
                'user_name': user.socialaccount_set.all()[0].extra_data.get('name', user.username),
                'tasks_today': tasks_today,
                'past_tasks': past_tasks,
                'contacts_summary': contacts_summary,
                'current_year': timezone.now().year,
                'assistant_message': response_content
            }

            rendered_html = render_to_string('memoria/mails/morning_mail.html', context)

            send_email(
                to_email=user.email,
                subject='Good Morning from your Memoria',
                body=rendered_html,
                is_html=True
            )

        except Exception as e:
            print(f"An error occurred for user {user.email}: {e}")
            continue


@shared_task
def check_keep_in_touch():
    from datetime import timedelta
    from django.utils import timezone
    from memoria.models import User, Contact, Log
    from google_integration.utils import refresh_token, post_google_task, get_google_task_given_user_and_id_task
    from groq import Groq
    from myproject.settings import GROQ_API_KEY

    client = Groq(api_key=GROQ_API_KEY)
    for user in User.objects.all():
        if refresh_token(user):
            for contact in Contact.objects.filter(user=user, remind=True).all():
                if contact.progress_remind_perc() == 100:
                    if contact.google_task_id:
                        task = get_google_task_given_user_and_id_task(user,contact.google_task_id)
                        if task is None:
                            contact.google_task_id = None
                            contact.save()
                            Log.objects.create(
                                contact=contact,
                                notes="Log automatico",
                                date=datetime.now()
                            )

                        elif task["status"] == "completed":
                            contact.google_task_id = None
                            contact.save()
                            Log.objects.create(
                                contact=contact,
                                notes="Log automatico",
                                date=datetime.now()
                            )
                        else:
                            pass

                    else:
                        recent_logs = list(contact.logs.order_by('-date')[:10])

                        log_text = " ".join([f"{log.date}: {log.notes}" for log in recent_logs])
                        prompt_content = f"Analizza i seguenti log e suggerisci di cosa potremmo parlare o cosa potrei chiedere a {contact.display_name} la prossima volta che ci sentiamo. I log sono: {log_text}. Rispondi in lingua italiana e sinteticamente."

                        chat_completion = client.chat.completions.create(
                            messages=[
                                {
                                    "role": "user",
                                    "content": prompt_content,
                                }
                            ],
                            model="llama3-groq-70b-8192-tool-use-preview",
                        )

                        suggestion = chat_completion.choices[0].message.content

                        due = (timezone.now() + timedelta(minutes=1)).isoformat()

                        task = {
                            'title': f"Contact {contact.display_name or 'No display name'}",
                            'notes': suggestion,
                            'due': due,
                        }

                        task_response = post_google_task(user, task)
                        if task_response:
                            contact.google_task_id = task_response['id']
                            contact.save()
