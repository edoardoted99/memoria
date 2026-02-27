from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('memoria', '0018_populate_remind_from_follow'),
    ]

    operations = [
        migrations.AddField(
            model_name='contact',
            name='reminder_days',
            field=models.IntegerField(default=10),
        ),
    ]
