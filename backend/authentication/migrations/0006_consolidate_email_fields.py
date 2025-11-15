# Generated manually for email consolidation

from django.db import migrations, models


def migrate_notification_email_to_email(apps, schema_editor):
    """
    Migrate existing notification_email data to the main email field.
    This preserves user data during the consolidation.
    """
    User = apps.get_model('authentication', 'User')

    for user in User.objects.all():
        if user.notification_email:
            # Move notification_email to email
            user.email = user.notification_email
            user.email_collection_completed = True
            user.save(update_fields=['email', 'email_collection_completed'])
        elif '@reddit.placeholder.com' in user.email or '@reddit-user.savvitic.com' in user.email:
            # User has placeholder email - needs to complete email collection
            user.email = ''
            user.email_collection_completed = False
            user.email_verified = False
            user.save(update_fields=['email', 'email_collection_completed', 'email_verified'])
        else:
            # User has real email from Django's email field
            user.email_collection_completed = True
            user.save(update_fields=['email_collection_completed'])


class Migration(migrations.Migration):

    dependencies = [
        ('authentication', '0005_add_email_verification_fields'),
    ]

    operations = [
        # Step 1: Add email_collection_completed field
        migrations.AddField(
            model_name='user',
            name='email_collection_completed',
            field=models.BooleanField(
                default=False,
                help_text='Whether user has completed email collection during onboarding'
            ),
        ),

        # Step 2: Make email field allow blank temporarily (for migration)
        migrations.AlterField(
            model_name='user',
            name='email',
            field=models.EmailField(
                blank=True,
                max_length=254,
                verbose_name='email address',
                help_text='Primary email for account, billing, and notifications'
            ),
        ),

        # Step 3: Migrate data from notification_email to email
        migrations.RunPython(
            migrate_notification_email_to_email,
            reverse_code=migrations.RunPython.noop,
        ),

        # Step 4: Remove notification_email field (no longer needed)
        migrations.RemoveField(
            model_name='user',
            name='notification_email',
        ),

        # Step 5: Update email_verified help text
        migrations.AlterField(
            model_name='user',
            name='email_verified',
            field=models.BooleanField(
                default=False,
                help_text='Whether the user email has been verified'
            ),
        ),
    ]
