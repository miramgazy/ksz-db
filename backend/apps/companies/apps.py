from django.apps import AppConfig


class CompaniesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.companies'
    verbose_name = 'Заведения и клиенты'

    def ready(self):
        from .server_check import start_scheduler_if_needed
        start_scheduler_if_needed()
