from django.core.management.base import BaseCommand
from apps.companies.models import ServerCheckConfig
from apps.companies.server_check import start_batch_server_check


class Command(BaseCommand):
    help = 'Запускает проверку доступности iiko-серверов по сохранённым настройкам ServerCheckConfig.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Запуск проверки доступности серверов...'))
        res = start_batch_server_check(trigger='manual', blocking=True)
        if not res.get('started'):
            self.stdout.write(self.style.WARNING(f"Проверка не запущена: {res.get('reason')}"))
            return

        cfg = ServerCheckConfig.get_solo()
        self.stdout.write(
            self.style.SUCCESS(
                f'Готово! Проверено: {cfg.checked_count}/{cfg.total_targets} '
                f'(online: {cfg.online_count}, offline: {cfg.offline_count}).'
            )
        )
