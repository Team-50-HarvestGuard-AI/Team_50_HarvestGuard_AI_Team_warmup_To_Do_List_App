from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from tasks.samples import load_samples


class Command(BaseCommand):
    help = "Create (or refresh) a demo account with sample lists and tasks."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument("--email", default="demo@example.com")
        parser.add_argument("--password", default="Demo-pass-2026")

    def handle(self, *args, **opts):
        user, _ = User.objects.get_or_create(username=opts["username"], defaults={"email": opts["email"]})
        user.set_password(opts["password"])
        user.save()
        user.task_lists.all().delete()
        load_samples(user)
        self.stdout.write(self.style.SUCCESS(f"Demo ready: {opts['username']} / {opts['password']}"))
