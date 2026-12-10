# Generated manually — resets every pre-existing User's password to a known
# placeholder ("password"), hashed, now that login checks a Django password
# hash instead of comparing plaintext.

from django.contrib.auth.hashers import make_password
from django.db import migrations


def reset_passwords(apps, schema_editor):
    User = apps.get_model('project', 'User')
    for user in User.objects.all():
        user.password = make_password('password')
        user.save(update_fields=['password'])


class Migration(migrations.Migration):

    dependencies = [
        ('project', '0003_seed_more_recipes'),
    ]

    operations = [
        migrations.RunPython(reset_passwords, migrations.RunPython.noop),
    ]
