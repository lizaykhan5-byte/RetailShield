"""Cloud version: runs on Vercel after every build (after `migrate`).

1. If the database is empty, it loads the demo data (same as reset_demo).
2. It makes sure a Super Admin exists. The username and password come from the
   Vercel settings SUPERADMIN_USERNAME and SUPERADMIN_PASSWORD (never written in GitHub).
"""
import os

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import BaseCommand

from inventory.models import Branch, Profile


class Command(BaseCommand):
    help = "Prepare the cloud database (demo data + Super Admin)"

    def handle(self, *args, **options):
        if not Branch.objects.exists():
            self.stdout.write("Empty database: loading demo data...")
            call_command("reset_demo", "--yes")
        else:
            self.stdout.write("Database already has data: demo data not changed.")

        username = os.environ.get("SUPERADMIN_USERNAME", "superadmin")
        password = os.environ.get("SUPERADMIN_PASSWORD")
        if not password:
            self.stdout.write("SUPERADMIN_PASSWORD is not set: no Super Admin created.")
            return
        user, created = User.objects.get_or_create(username=username, defaults={"first_name": "Super", "last_name": "Admin"})
        if created:
            user.set_password(password)
            user.save()
            Profile.objects.update_or_create(user=user, defaults={"role": Profile.SUPER_ADMIN, "branch": None})
            self.stdout.write(f"Super Admin '{username}' created.")
        else:
            self.stdout.write(f"Super Admin '{username}' already exists (password not changed).")
