import accounts.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.RemoveField(model_name='user', name='email_verified'),
        migrations.RemoveField(model_name='user', name='phone_number'),
        migrations.RemoveField(model_name='user', name='phone_verified'),
        migrations.RemoveField(model_name='user', name='firebase_uid'),
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(max_length=254, unique=True),
        ),
        migrations.AddField(
            model_name='user',
            name='profile_picture',
            field=models.ImageField(
                blank=True, null=True,
                help_text='Square photos work best.',
                upload_to=accounts.models._avatar_upload_path,
            ),
        ),
    ]
