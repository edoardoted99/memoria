from django.db import migrations


def copy_follow_to_remind(apps, schema_editor):
    Contact = apps.get_model('memoria', 'Contact')
    Contact.objects.filter(follow=True).update(remind=True)


def reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('memoria', '0017_contact_remind'),
    ]

    operations = [
        migrations.RunPython(copy_follow_to_remind, reverse),
    ]
