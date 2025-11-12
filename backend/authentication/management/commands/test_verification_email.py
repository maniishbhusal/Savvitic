"""
Management command to test email verification sending
Usage: python manage.py test_verification_email <user_id>
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = 'Send a test verification email to a user'

    def add_arguments(self, parser):
        parser.add_argument('user_id', type=int, help='User ID to send verification email to')
        parser.add_argument(
            '--async',
            action='store_true',
            help='Send via Celery (async) instead of synchronously'
        )

    def handle(self, *args, **options):
        user_id = options['user_id']
        use_async = options.get('async', False)

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User {user_id} not found'))
            return

        if not user.notification_email:
            self.stdout.write(self.style.ERROR(f'User {user_id} has no notification email set'))
            return

        self.stdout.write(self.style.WARNING(f'Sending verification email to {user.notification_email}...'))

        # Generate token
        token = user.generate_verification_token()
        self.stdout.write(self.style.SUCCESS(f'Token generated: {token[:20]}...'))

        # Send email
        if use_async:
            from authentication.tasks import send_verification_email_task
            result = send_verification_email_task.delay(user_id)
            self.stdout.write(self.style.SUCCESS(f'Email queued via Celery (task_id: {result.id})'))
            self.stdout.write(self.style.WARNING('Check Celery worker console for email output'))
        else:
            from authentication.tasks import send_verification_email_task
            result = send_verification_email_task(user_id)

            if result['success']:
                self.stdout.write(self.style.SUCCESS('Email sent successfully!'))
                self.stdout.write(self.style.SUCCESS('Check console output above for email content'))
            else:
                self.stdout.write(self.style.ERROR(f'Email sending failed: {result.get("error")}'))
