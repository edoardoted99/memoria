from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

from datetime import date

class Contact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    resource_name = models.CharField(max_length=255, unique=True, primary_key=True)
    display_name = models.CharField(max_length=255, blank=True, null=True)
    given_name = models.CharField(max_length=255, blank=True, null=True)
    family_name = models.CharField(max_length=255, blank=True, null=True)
    photo_url = models.URLField(blank=True, null=True)
    primary_phone = models.CharField(max_length=50, blank=True, null=True)
    primary_email = models.EmailField(blank=True, null=True)
    organization_name = models.CharField(max_length=255, blank=True, null=True)
    organization_title = models.CharField(max_length=255, blank=True, null=True)
    birthday_day = models.IntegerField(blank=True, null=True)
    birthday_month = models.IntegerField(blank=True, null=True)
    birthday_year = models.IntegerField(blank=True, null=True)
    gender = models.CharField(max_length=50, blank=True, null=True)
    biography = models.TextField(blank=True, null=True)
    nickname = models.CharField(max_length=255, blank=True, null=True)
    occupation = models.CharField(max_length=255, blank=True, null=True)
    skill = models.CharField(max_length=255, blank=True, null=True)
    url = models.URLField(blank=True, null=True)
    follow = models.BooleanField(default=False)
    remind = models.BooleanField(default=False)
    reminder_days = models.IntegerField(default=10)
    google_task_id = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.display_name if self.display_name else 'No display name available'

    def is_his_birthday(self):
        if self.birthday_day and self.birthday_month:
            today = date.today()
            return today.day == self.birthday_day and today.month == self.birthday_month
        return False

    def has_birthday(self):
        return self.birthday_day is not None and self.birthday_month is not None

    def progress_remind_perc(self):
        try:
            latest_log = self.logs.latest('date')
            days_since_latest_log = (timezone.now().date() - latest_log.date).days
            return min(int((days_since_latest_log) / self.reminder_days * 100), 100)
        except Exception as e:
            return 0

    def progress_remind_length(self):
        return int(self.progress_remind_perc() * 75 / 100 + 25)

class Log(models.Model):
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE,related_name='logs')
    notes = models.TextField(blank=True, null=True)
    date = models.DateField(blank=False, null=False)



class Tool(models.Model):
    title = models.CharField(max_length=200, blank=True, null=True)
    description_tool = models.TextField(blank=True, null=True)
    book = models.CharField(max_length=200, blank=True, null=True)
    description_book = models.TextField(blank=True, null=True)
    image_book_url = models.URLField(max_length=200, blank=True, null=True)
    link_book = models.URLField(max_length=200, blank=True, null=True)
    video_link = models.URLField(max_length=200, blank=True, null=True)  # Aggiungi questo campo per il link al video


    def __str__(self):
        return self.title or self.book

    def get_status_for_user(self, user):
        try:
            return self.toolstatus_set.get(user=user).status
        except ToolStatus.DoesNotExist:
            return None

class ToolStatus(models.Model):
    status = models.BooleanField(default=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    tool = models.ForeignKey(Tool, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.user} - {self.tool} - {'Active' if self.status else 'Inactive'}"
    

"""class TaskContact(models.Model):
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE)
    task_id = models.CharField(max_length=200, blank=True, null=True)"""


class Note(models.Model):
    text = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(User,on_delete=models.CASCADE,related_name='notes')

    def __str__(self):
        return f'Note {self.id}: {self.text[:50]}...'



class EveningPlan(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    description = models.TextField()

    def __str__(self):
        return f"Plan on {self.date} by {self.user}"