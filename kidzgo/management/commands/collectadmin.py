import os
import shutil
import django
from django.core.management.base import BaseCommand
from django.contrib import admin
from django.conf import settings

class Command(BaseCommand):
    help = 'Copies Django admin static files directly to the staticfiles directory'

    def handle(self, *args, **options):
        # Get admin static files source path from Django
        admin_module = admin.__path__[0]
        admin_static_src = os.path.join(admin_module, 'static', 'admin')
        
        # Target path in staticfiles directory
        admin_static_dst = os.path.join(settings.STATIC_ROOT, 'admin')
        
        # Ensure staticfiles directory exists
        os.makedirs(settings.STATIC_ROOT, exist_ok=True)
        
        if os.path.exists(admin_static_src):
            self.stdout.write(f"Copying admin static files from {admin_static_src} to {admin_static_dst}")
            
            # Remove existing admin static files first if they exist
            if os.path.exists(admin_static_dst):
                shutil.rmtree(admin_static_dst)
            
            # Copy files recursively
            shutil.copytree(admin_static_src, admin_static_dst)
            
            # Create favicon.ico if it doesn't exist
            favicon_src = os.path.join(admin_static_dst, 'img', 'favicon.ico')
            if not os.path.exists(favicon_src):
                img_dir = os.path.join(admin_static_dst, 'img')
                os.makedirs(img_dir, exist_ok=True)
                with open(favicon_src, 'wb') as f:
                    # Create a small empty favicon
                    f.write(b'\x00\x00\x01\x00\x01\x00\x10\x10\x00\x00\x01\x00\x04\x00\x28\x01\x00\x00\x16\x00\x00\x00\x28\x00\x00\x00\x10\x00\x00\x00\x20\x00\x00\x00\x01\x00\x04\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00')
            
            self.stdout.write(self.style.SUCCESS("Admin static files copied successfully"))
        else:
            self.stdout.write(self.style.WARNING(f"Admin static files not found at {admin_static_src}")) 