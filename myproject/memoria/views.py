from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from .models import Contact, Log, Tool, ToolStatus, Note
from django.shortcuts import redirect
from django.core.paginator import Paginator

from google_integration.utils import get_tasks, get_all_tasks, get_calendar_events
from google_integration.views import create_task
from .utils import prepare_task
from .forms import TaskForm, LogForm, NoteForm
from datetime import datetime
from allauth.socialaccount.models import SocialToken
from django.utils import timezone
from django.contrib import messages
from .models import EveningPlan  # Modello da creare per gli impegni serali


def redirect_to_google_login(request):
    return redirect('/accounts/google/login/?process=login')

def home(request):
    if request.user.is_authenticated:
        token = SocialToken.objects.get(account__user=request.user, account__provider='google')
        if token.expires_at <= timezone.now():
            messages.warning(request, "Your session has expired. Please log in again.")
            return redirect('account_logout')

        # Logica esistente
        all_tasks = get_all_tasks(request.user)
        for i in range(len(all_tasks)):
            all_tasks[i]['tasks'] = sorted([prepare_task(task) for task in all_tasks[i]['tasks']], key=lambda task: task['is_to_do_today'], reverse=True)

        form = TaskForm(user=request.user)
        log_form = LogForm()
        task_form = TaskForm()
        resource_name = request.POST.get('contact_resource_name')

        # Aggiunta del form delle note
        note_form = NoteForm()
        if request.method == "POST":# and 'note_submit' in request.POST:
            note_form = NoteForm(request.POST)
            if note_form.is_valid():
                Note.objects.create(
                    text = note_form.cleaned_data['text'],
                    owner = request.user
                )
                return redirect('memoria-home')  # Redirect dopo l'invio della nota

        # Usa il paginator per dividere le note in blocchi di 21
        notes = Note.objects.filter(owner=request.user).order_by('-created_at')
        paginator = Paginator(notes, 3)  # 21 note per pagina
        page_number = request.GET.get('page', 1)
        page_number = int(page_number)
        
        # Get all the notes up to the requested page
        loaded_notes = []
        for page in range(1, page_number + 1):
            loaded_notes += paginator.page(page).object_list

        contacts_to_call = [
            contact for contact in Contact.objects.filter(user=request.user, remind=True).all()
            if contact.progress_remind_perc() == 100
        ]

        tool_ids = [tool.id for tool in Tool.objects.filter(toolstatus__user=request.user, toolstatus__status=True)]

        return render(request, 'memoria/home.html', context={
            'all_tasks': all_tasks,
            'form': form,
            'contacts': contacts_to_call,
            'log_form': log_form,
            'task_form': task_form,
            'tool_ids': tool_ids,
            'note_form': note_form,  # Form delle note
            'loaded_notes': loaded_notes,  # Pass all loaded notes
            'page_number': page_number,  # Pass the current page number
            'paginator': paginator  # Pass the paginator for future pagination
        })

    return render(request, 'memoria/welcome.html')

@login_required
def tasks_view(request):

    token = SocialToken.objects.get(account__user=request.user, account__provider='google')
    if token.expires_at <= timezone.now():
        messages.warning(request, "Your session has expired. Please log in again.")
        return redirect('account_logout')
    all_tasks = get_all_tasks(request.user)


    # Prepara la lista delle tasklists per il form
    #tasklists = [{'tasklist_id': tasklist['tasklist_id'], 'tasklist_title': tasklist['tasklist_title']} for tasklist in all_tasks]
    #print(tasklists)
    #print(all_tasks)
    for i in range(len(all_tasks)):
        all_tasks[i]['tasks'] = sorted([prepare_task(task) for task in all_tasks[i]['tasks']], key=lambda task: task['is_to_do_today'], reverse=True)

    form = TaskForm(user=request.user)
    log_form = LogForm()
    task_form = TaskForm()
    

    resource_name = request.POST.get('contact_resource_name')
    
    if request.method == "POST":
        
        log_form = LogForm(request.POST)
        if log_form.is_valid():
            contact = get_object_or_404(Contact, resource_name=resource_name)
            Log.objects.create(
                contact=contact,
                notes=log_form.cleaned_data['notes'],
                date=log_form.cleaned_data['date']
            )
            messages.success(request, "Log created successfully for contact " + contact.display_name)



    contacts_to_call = [
        contact for contact in Contact.objects.filter(user=request.user, remind=True).all()
        if contact.progress_remind_perc() == 100
    ]

    tool_ids = [tool.id for tool in Tool.objects.filter(toolstatus__user=request.user, toolstatus__status=True)]
    return render(request, 'memoria/tasks_view.html', context={
        'all_tasks': all_tasks,
        'form': form,
        'contacts': contacts_to_call,
        'log_form': log_form,
        'task_form': task_form,
        'tool_ids': tool_ids,  # Pass tools to the template
    })




@login_required
def contacts_table(request):

    log_form = LogForm()
    task_form = TaskForm()
    
    resource_name = request.POST.get('contact_resource_name')
    if request.method == "POST":
        log_form = LogForm(request.POST)
        if log_form.is_valid():
            contact = get_object_or_404(Contact, resource_name=resource_name)
            Log.objects.create(
                contact=contact,
                notes=log_form.cleaned_data['notes'],
                date=log_form.cleaned_data['date']
            )
            messages.success(request, "Log created successfully for contact: " + contact.display_name)
        else:
            messages.error(request, "There was an error creating the log. Please check the form inputs.")

    contacts_list = Contact.objects.filter(
        user=request.user,
        follow=True
    ).order_by('display_name')

    # Prepare all tasks and index by contact resource_name
    all_tasks = [prepare_task(task) for task in get_tasks(request.user)]
    tasks_by_contact = {}
    for task in all_tasks:
        contact_obj = task.get('contact')
        if contact_obj:
            rn = contact_obj.resource_name
            tasks_by_contact.setdefault(rn, []).append(task)

    for contact in contacts_list:
        # Last interaction
        try:
            latest_log = contact.logs.latest('date')
            contact.last_interaction_days = (timezone.now().date() - latest_log.date).days
            contact.last_log = latest_log
        except:
            contact.last_interaction_days = None
            contact.last_log = None

        # Tasks for this contact
        contact.contact_tasks = tasks_by_contact.get(contact.resource_name, [])
        contact.pending_tasks_count = sum(
            1 for t in contact.contact_tasks if t.get('status') != 'completed'
        )

    contacts_birthday = [
        contact for contact in contacts_list
        if contact.is_his_birthday()
    ]

    return render(request, 'memoria/contacts_table.html', context={
        'contacts': contacts_list,
        'log_form': log_form,
        'task_form': task_form,
        'tasks': all_tasks,
        'contacts_birthday': contacts_birthday
    })


@login_required
def follow(request, resource_name):
    contact = Contact.objects.filter(user=request.user).filter(resource_name=resource_name).first()

    contact.follow = not contact.follow

    if contact.follow:
        if not contact.logs.exists():
            Log.objects.create(
                contact=contact,
                notes=f"Started following {contact.display_name or 'this contact'}.",
                date=timezone.now().date()
            )
        message = f"You are now following {contact.display_name}."
    else:
        contact.remind = False
        message = f"You have unfollowed {contact.display_name}."

    contact.save()
    messages.success(request, message)
    return redirect('memoria-contacts_table')


@login_required
def search_followed_contacts(request):
    """AJAX endpoint: search followed contacts for the navbar search."""
    from django.http import JsonResponse
    q = request.GET.get('q', '').strip()
    if len(q) < 1:
        return JsonResponse({'contacts': []})

    results = Contact.objects.filter(
        user=request.user,
        follow=True,
        display_name__icontains=q
    ).order_by('display_name')[:8]

    contacts_data = [
        {
            'resource_name': c.resource_name,
            'display_name': c.display_name or 'No name',
            'photo_url': c.photo_url or '',
            'organization_name': c.organization_name or '',
        }
        for c in results
    ]
    return JsonResponse({'contacts': contacts_data})


@login_required
def search_contacts(request):
    """AJAX endpoint: search unfollowed contacts for the 'Add Contact' modal."""
    from django.http import JsonResponse
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'contacts': [], 'has_contacts': Contact.objects.filter(user=request.user).exists()})

    results = Contact.objects.filter(
        user=request.user,
        follow=False,
        display_name__icontains=q
    ).order_by('display_name')[:20]

    contacts_data = [
        {
            'resource_name': c.resource_name,
            'display_name': c.display_name or 'No name',
            'photo_url': c.photo_url or '',
            'organization_name': c.organization_name or '',
        }
        for c in results
    ]

    has_contacts = Contact.objects.filter(user=request.user).exists()
    return JsonResponse({'contacts': contacts_data, 'has_contacts': has_contacts})


@login_required
def remind_toggle(request, resource_name):
    contact = Contact.objects.filter(user=request.user, resource_name=resource_name).first()
    if contact:
        contact.remind = not contact.remind
        if contact.remind and not contact.logs.exists():
            Log.objects.create(
                contact=contact,
                notes=f"Started reminders for {contact.display_name or 'this contact'}.",
                date=timezone.now().date()
            )
        contact.save()
        if contact.remind:
            messages.success(request, f"Reminders enabled for {contact.display_name}.")
        else:
            messages.success(request, f"Reminders disabled for {contact.display_name}.")

    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url:
        return redirect(next_url)
    return redirect('memoria-contacts_table')


def tools(request):
    tools = Tool.objects.all()
    tool_statuses = []
    
    if request.user.is_authenticated:
        for tool in tools:
            status = tool.get_status_for_user(request.user)
            tool_statuses.append((tool, status))
        messages.info(request, "Tool statuses loaded successfully.")
    else:
        for tool in tools:
            tool_statuses.append((tool, None))
        messages.warning(request, "You need to log in to see your tool statuses.")
    
    return render(request, 'memoria/tools.html', {'tool_statuses': tool_statuses})


@login_required
def tool_status(request, tool_id):
    tool = get_object_or_404(Tool, id=tool_id)
    tool_status, created = ToolStatus.objects.get_or_create(user=request.user, tool=tool)
    tool_status.status = not tool_status.status
    tool_status.save()
    messages.success(request, f"Tool status for '{tool.title}' updated successfully.")
    return redirect('memoria-tools')


@login_required
def contact_detail(request, resource_name):
    contact = get_object_or_404(Contact, resource_name=resource_name, user=request.user)
    log_form = LogForm()
    task_form = TaskForm()

    if request.method == "POST":
        action = request.POST.get('action')

        if action == 'update_reminder_days':
            try:
                days = int(request.POST.get('reminder_days', 10))
                if 1 <= days <= 365:
                    contact.reminder_days = days
                    contact.save()
                    messages.success(request, f"Reminder frequency updated to {days} days.")
                else:
                    messages.error(request, "Reminder days must be between 1 and 365.")
            except (ValueError, TypeError):
                messages.error(request, "Invalid number.")
            return redirect('memoria-contact-detail', resource_name=resource_name)

        elif action == 'add_log':
            log_form = LogForm(request.POST)
            if log_form.is_valid():
                Log.objects.create(
                    contact=contact,
                    notes=log_form.cleaned_data['notes'],
                    date=log_form.cleaned_data['date']
                )
                messages.success(request, f"Log added for {contact.display_name}.")
                return redirect('memoria-contact-detail', resource_name=resource_name)

    logs = Log.objects.filter(contact=contact).order_by('-date')

    # Get tasks associated with this contact
    all_tasks = [prepare_task(task) for task in get_tasks(request.user)]
    contact_tasks = [t for t in all_tasks if t.get('contact') and t['contact'].resource_name == contact.resource_name]

    return render(request, 'memoria/contact_detail.html', {
        'contact': contact,
        'logs': logs,
        'contact_tasks': contact_tasks,
        'log_form': log_form,
        'task_form': task_form,
    })

from django.contrib.auth.models import User
from allauth.socialaccount.models import SocialToken
from google_integration.utils import refresh_google_token
from datetime import datetime, timedelta
from django.utils import timezone
from django.shortcuts import render
from django.http import HttpResponse
from django.utils.dateformat import format

  # Ensure you import your Contact model
  # Ensure you import your get_tasks utility function

@login_required
def email_debug(request):
    user = request.user

    # Initialize variables to prevent UnboundLocalError
    contacts_summary = ""
    tasks_today = []
    past_tasks = []

    try:
        token = SocialToken.objects.get(account__user=user, account__provider='google')

        # Refresh token if expired or near expiration
        if token.expires_at <= timezone.now():
            new_token = refresh_google_token(token.token_secret)
            token.token = new_token['access_token']
            token.expires_at = timezone.now() + timedelta(seconds=int(new_token['expires_in']))
            token.save()

        # Assuming you have a get_tasks function to retrieve tasks for the user
        tasks = get_tasks(user)
        tasks = tasks if tasks is not None else []

        # Get today's date
        today = timezone.now().date()

        # Prepare task details for each task
        for task in tasks:
            # Extract and parse the due date if available
            due_date_str = task.get('due')
            if due_date_str:
                due_date = datetime.fromisoformat(due_date_str.replace("Z", "+00:00")).date()
                
                # Classify tasks based on due date
                if due_date == today:
                    tasks_today.append({
                        'title': task['title'],
                        'due_date': due_date.strftime('%d %B %Y'),  # Format date as 'DD Month YYYY'
                        'notes': task.get('notes', 'No description available')
                    })
                elif due_date < today:
                    past_tasks.append({
                        'title': task['title'],
                        'due_date': due_date.strftime('%d %B %Y'),  # Format date as 'DD Month YYYY'
                        'notes': task.get('notes', 'No description available')
                    })

        # Filter contacts to call based on progress_remind_perc() == 100
        contacts_to_call = Contact.objects.filter(user=user, remind=True)
        contacts_to_call = [contact for contact in contacts_to_call if contact.progress_remind_perc() == 100]

        # Prepare log summaries for each contact
        contact_logs = {}
        for contact in contacts_to_call:
            logs = contact.logs.order_by('-date')[:3]
            logs_summary = "\n".join([f"{format(log.date, 'Y-m-d')}: {log.notes}" for log in logs])
            contact_logs[contact] = logs_summary

        # Prepare bullet point list for contacts
        contacts_summary = "\n".join([
            f"{contact.display_name}: {contact_logs[contact]}"
            for contact in contacts_to_call
        ]) if contacts_to_call else "No contacts to call."

    except Exception as e:
        pass

    context = {
        'user_name': user.username,
        'tasks_today': tasks_today,
        'past_tasks': past_tasks,
        'contacts_summary': contacts_summary,
        'current_year': timezone.now().year,
    }

    return render(request, 'memoria/mails/morning_mail.html', context)


from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta, date
import calendar
from .models import EveningPlan
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import timedelta, date
import calendar
from .models import EveningPlan

@login_required
def evening_planner(request, year=None, month=None):
    import calendar
    from datetime import date, datetime, time

    today = timezone.now().date()

    # Se anno o mese non sono forniti, usa il mese corrente
    if year is None:
        year = today.year
    if month is None:
        month = today.month

    # Trova il primo e l'ultimo giorno del mese
    first_day_of_month = date(year, month, 1)
    last_day_of_month = date(year, month, calendar.monthrange(year, month)[1])

    # Convert to datetime for Google API
    start_dt = datetime.combine(first_day_of_month, datetime.min.time())
    end_dt = datetime.combine(last_day_of_month, datetime.max.time())

    # Ottieni gli impegni da Google Calendar
    google_events = get_calendar_events(request.user, start_dt, end_dt)
    
    events_by_day = {}
    if google_events:
        for event in google_events:
            start = event.get('start')
            if not start: continue
            
            dt_str = start.get('dateTime', start.get('date'))
            if not dt_str: continue
            
            try:
                # Handle ISO format with potential timezone Z
                # Simple parsing logic
                if 'T' in dt_str:
                    dt_str_clean = dt_str.replace('Z', '+00:00')
                    event_dt = datetime.fromisoformat(dt_str_clean)
                    day_key = event_dt.day
                else: 
                     # YYYY-MM-DD
                    event_dt = date.fromisoformat(dt_str)
                    day_key = event_dt.day
                
                # Filter ensure valid day
                if day_key not in events_by_day:
                    events_by_day[day_key] = []
                
                events_by_day[day_key].append({
                    'description': event.get('summary', '(No Title)'),
                    'id': event.get('id')
                })
            except ValueError:
                continue

    # Crea una lista con ogni giorno del mese e i relativi impegni
    days_with_plans = []
    # itermonthdays yields 0 for days outside the month in the full weeks grid
    # but existing code seemed to rely on 0s? 
    # Let's check existing implementation.
    # existing: calendar.Calendar().itermonthdays(year, month)
    # The existing template seems to iterate over "week in month_days". 
    # Wait, month_days = cal.monthdatescalendar(year, month) returns date objects for full weeks.
    # But days_with_plans was constructed using itermonthdays (integers).
    # The template iterates: {% for week in month_days %} ... {% for day in week %}
    # And then: {% for day_plan in days_with_plans %} {% if day_plan.day == day.day %}
    # This logic matches integer day numbers.
    
    for day in calendar.Calendar().itermonthdays(year, month):
         # Skip 0s? No, the list needs to match something?
         # Wait, the template iterates days_with_plans inside...
         # If day is 0, it won't match day.day (which is a real day number of the date object).
         # Actually monthdatescalendar returns date objects for padding days too (from prev/next month).
         # Their day attribute is correct (e.g. 30, 31, 1, 2).
         # BUT `day_plan.day` comes from `itermonthdays` which returns 0 for padding.
         # So if `day_plan.day` is 0, it won't match `day.day` (which is never 0).
         # So 0s are safe to include or exclude as they won't match.
         # However, if we want to show events for current month only, using itermonthdays is correct for the focus month.
         
        day_plans = events_by_day.get(day, [])
        days_with_plans.append({'day': day, 'plans': day_plans})


    # Logica per navigare tra i mesi
    prev_month = (first_day_of_month - timedelta(days=1)).replace(day=1)
    next_month = (last_day_of_month + timedelta(days=1)).replace(day=1)

    # Costruisci un calendario mensile con i giorni della settimana
    cal = calendar.Calendar()
    month_days = cal.monthdatescalendar(year, month)

    return render(request, 'memoria/evening_planner.html', {
        'month_days': month_days,
        'days_with_plans': days_with_plans,
        'current_month': month,
        'current_year': year,
        'prev_month': prev_month,
        'next_month': next_month,
    })

@login_required
def delete_evening_plan(request, plan_id):
    plan = get_object_or_404(EveningPlan, id=plan_id, user=request.user)
    plan.delete()
    return redirect('memoria-evening-planner', year=plan.date.year, month=plan.date.month)