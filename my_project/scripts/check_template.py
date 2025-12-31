import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','my_project.settings')
import django
django.setup()
from django.template.loader import get_template
try:
    t = get_template('base.html')
    print('FOUND', t)
except Exception as e:
    print('ERROR', repr(e))
    from django.template import engines
    tpl_engine = engines['django']
    print('DIRS:', tpl_engine.dirs)
    print('APP_DIRS:', tpl_engine.app_dirs)
    print('TEMPLATE DIRS list:')
    for d in tpl_engine.dirs:
        print('-', d)
    print('INSTALLED_APPS:', __import__('django.conf').conf.settings.INSTALLED_APPS)
