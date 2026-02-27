from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('memoria', '0016_eveningplan'),
    ]

    operations = [
        migrations.AddField(
            model_name='contact',
            name='remind',
            field=models.BooleanField(default=False),
        ),
    ]
