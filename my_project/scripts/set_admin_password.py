import os
import sys
# Ensure project root is on sys.path
sys.path.insert(0, r'd:\mon app\my_project')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'my_project.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
username = 'admin_test'
password = 'adminpass123'
try:
    u = User.objects.get(username=username)
    u.set_password(password)
    u.save()
    print('OK: password set for', username)
except User.DoesNotExist:
    print('ERROR: user not found:', username)
