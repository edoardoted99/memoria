from django import forms
from .models import Contact
from django.utils import timezone
from datetime import timedelta
from django.utils.translation import gettext_lazy as _


class TaskForm(forms.Form):
    title = forms.CharField(
        required=True,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'id': 'title',
            'placeholder': 'Enter title',
        })
    )
    due = forms.DateTimeField(
        required=False,
        initial=timezone.now() + timedelta(hours=24),
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control',
            'id': 'due',
            'type': 'datetime-local',
            'step': 1  # Assicura che l'input accetti secondi
        })
    )
    contact = forms.ModelChoiceField(
        queryset=Contact.objects.none(),
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control select2',
            'id': 'contact',
            'style': 'width: 100%;',
        })
    )
    tasklist = forms.ChoiceField(
        choices=[],  # Sarà popolato nel metodo __init__
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control select2',
            'id': 'tasklist',
            'style': 'width: 100%;',
        })
    )



    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        tasklists = kwargs.pop('tasklists', [])  # Nuovo parametro per tasklists
        super(TaskForm, self).__init__(*args, **kwargs)
        if user:
            self.fields['contact'].queryset = Contact.objects.filter(user=user)

    def clean_due(self):
        due = self.cleaned_data.get('due')
        if due:
            # Imposta i secondi a 00 se non sono specificati
            due = due.replace(second=0, microsecond=0)
        return due
    
"""
<form action="{% url 'google-create_task' %}" method="POST" class="row g-3">
        {% csrf_token %}
        <div class="col-md-6">
            {{ form.title.label_tag }}
            {{ form.title }}
        </div>
        <div class="col-md-6">
            {{ form.due.label_tag }}
            {{ form.due }}
        </div>
        <div class="col-md-6">
            {{ form.contact.label_tag }}
            {{ form.contact }}
        </div>
        <div class="col-md-6">
            {{ form.tasklist.label_tag }}
            {{ form.tasklist }}
        </div>
        <div class="col-md-6">
            <label class="form-label"></label>
            <button type="submit" class="btn btn-outline-dark w-100">Create Task</button>
        </div>
    </form>
"""

    
class LogForm(forms.Form):
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': _('What did you talk about? Any news or updates? Adding a log resets the reminder counter.'),
        })
    )
    date = forms.DateField(
        widget=forms.DateInput(
            attrs={
                'class': 'form-control',
                'type': 'date',
            }
        ),
        initial=timezone.now(),
    )

class NoteForm(forms.Form):
    text = forms.CharField(
        widget=forms.Textarea(attrs={
            'placeholder': 'Write your note here...',
            'rows': 3,
            'cols': 40
        }),
        label='Note',
        max_length=1000,
        required=True
    )