import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Cria o usuário administrador a partir das variáveis DJANGO_SUPERUSER_*.'

    def handle(self, *args, **options):
        usuario = os.getenv('DJANGO_SUPERUSER_USERNAME')
        senha = os.getenv('DJANGO_SUPERUSER_PASSWORD')
        if not usuario or not senha:
            self.stdout.write('DJANGO_SUPERUSER_USERNAME/PASSWORD ausentes; nada a fazer.')
            return

        User = get_user_model()
        if User.objects.filter(username=usuario).exists():
            self.stdout.write('Administrador já existe; senha mantida.')
            return

        User.objects.create_superuser(username=usuario, password=senha)
        self.stdout.write('Administrador criado.')
