import re
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.companies.models import Company


# Matches trailing "ИНН: 123456789012" / "ИИН: ..." / "БИН: ..." / "БИН/ИИН: ..."
# Supports repeated labels ("ИНН: ИНН: 123456789012"), newlines, and spaces.
STANDARD_BIN_RE = re.compile(
    r'^(?P<name>.*?)(?:[\s,;/-]*(?:ИНН|ИИН|БИН|БИН\s*/\s*ИИН)\s*:?\s*)+(?P<bin>\d{12})\s*$',
    re.IGNORECASE | re.DOTALL,
)

# Matches trailing dangling empty label ("ТОО «...» ИНН:") when bin is already populated
TRAILING_EMPTY_LABEL_RE = re.compile(
    r'^(?P<name>.*?)(?:[\s,;/-]+(?:ИНН|ИИН|БИН|БИН\s*/\s*ИИН)\s*:?)+\s*$',
    re.IGNORECASE | re.DOTALL,
)

# Detects any candidate record that mentions ИНН/ИИН/БИН or has 10+ consecutive digits
CANDIDATE_RE = re.compile(r'(?:инн|иин|бин|\d{10,})', re.IGNORECASE)


class Command(BaseCommand):
    help = (
        'Разделяет поле company_name вида "«ТОО BS-Groups» ИНН: 231240026634" на '
        'company_name ("«ТОО BS-Groups»") и bin ("231240026634"). '
        'По умолчанию запускается в режиме предпросмотра (dry-run). '
        'Для записи в базу передайте флаг --apply.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--apply',
            action='store_true',
            default=False,
            help='Применить изменения в базе данных (без этого флага выполняется только предпросмотр).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            default=False,
            help='Явно включить режим предпросмотра без изменения базы данных (режим по умолчанию).',
        )
        parser.add_argument(
            '--show-all',
            action='store_true',
            default=False,
            help='Показать все обновляемые записи (по умолчанию выводятся первые 20 примеров).',
        )

    def handle(self, *args, **options):
        apply_changes = bool(options['apply']) and not bool(options['dry_run'])
        show_all = bool(options['show_all'])

        to_update = []
        preview_rows = []
        conflicts = []
        non_standard = []

        companies = Company.objects.all().order_by('id')
        total_checked = companies.count()

        for company in companies:
            raw_name = company.company_name or ''
            if not raw_name or not CANDIDATE_RE.search(raw_name):
                continue

            match = STANDARD_BIN_RE.match(raw_name)
            if not match:
                # Check if company_name ends with a dangling empty "ИНН:" / "ИИН:" / "БИН:" label when bin is already filled
                dangling = TRAILING_EMPTY_LABEL_RE.match(raw_name)
                existing_bin = (company.bin or '').strip()
                if dangling and existing_bin and dangling.group('name').strip():
                    new_name = dangling.group('name').strip()
                    preview_rows.append((
                        company.id,
                        company.place_name,
                        raw_name,
                        new_name,
                        existing_bin,
                        existing_bin,
                    ))
                    company.company_name = new_name
                    to_update.append(company)
                    continue
                non_standard.append(company)
                continue

            new_name = match.group('name').strip()
            extracted_bin = match.group('bin').strip()
            existing_bin = (company.bin or '').strip()

            if not new_name:
                non_standard.append(company)
                continue

            # If BIN already filled with a different value -> conflict, skip for manual review
            if existing_bin and existing_bin != extracted_bin:
                conflicts.append((company, new_name, extracted_bin))
                continue

            preview_rows.append((
                company.id,
                company.place_name,
                raw_name,
                new_name,
                existing_bin,
                extracted_bin,
            ))

            company.company_name = new_name
            company.bin = extracted_bin
            to_update.append(company)

        mode_label = 'ПРИМЕНЕНИЕ ИЗМЕНЕНИЙ (--apply)' if apply_changes else 'ПРЕДПРОСМОТР (dry-run, БД не изменена)'
        self.stdout.write(self.style.NOTICE(f'=== {mode_label} ==='))
        self.stdout.write(f'Всего проверено заведений: {total_checked}')
        self.stdout.write(f'Будет обновлено (стандартный 12-значный БИН/ИИН): {len(to_update)}')
        self.stdout.write(f'Пропущено из-за конфликта (в поле БИН уже другое значение): {len(conflicts)}')
        self.stdout.write(f'Пропущено нестандартных записей (телефоны / не 12 цифр): {len(non_standard)}')

        if preview_rows:
            self.stdout.write('')
            limit = len(preview_rows) if show_all else 20
            self.stdout.write(self.style.SUCCESS(f'Примеры изменений (показано {min(limit, len(preview_rows))} из {len(preview_rows)}):'))
            for cid, place, old_n, new_n, old_b, new_b in preview_rows[:limit]:
                old_disp = old_n.replace('\n', '\\n')
                self.stdout.write(
                    f'  [ID {cid}] {place}\n'
                    f'    БЫЛО : company_name={old_disp!r} | bin={old_b!r}\n'
                    f'    СТАНЕТ: company_name={new_n!r} | bin={new_b!r}'
                )
            if not show_all and len(preview_rows) > limit:
                self.stdout.write(f'  ... и ещё {len(preview_rows) - limit} записей (используйте --show-all для полного списка)')

        if conflicts:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING(f'КОНФЛИКТЫ — оставлены без изменений для ручной проверки ({len(conflicts)}):'))
            for company, new_name, extracted_bin in conflicts:
                old_disp = (company.company_name or '').replace('\n', '\\n')
                self.stdout.write(
                    f'  [ID {company.id}] {company.place_name} | '
                    f'company_name={old_disp!r} | текущий bin={company.bin!r} != найденный {extracted_bin!r}'
                )

        if non_standard:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING(f'НЕСТАНДАРТНЫЕ ЗАПИСИ — оставлены без изменений для ручной проверки ({len(non_standard)}):'))
            for company in non_standard:
                old_disp = (company.company_name or '').replace('\n', '\\n')
                self.stdout.write(
                    f'  [ID {company.id}] {company.place_name} | '
                    f'company_name={old_disp!r} | bin={company.bin!r}'
                )

        if apply_changes:
            if to_update:
                with transaction.atomic():
                    Company.objects.bulk_update(to_update, ['company_name', 'bin'])
                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS(f'Готово! Успешно обновлено записей: {len(to_update)}.'))
            else:
                self.stdout.write('')
                self.stdout.write(self.style.SUCCESS('Нет записей для обновления.'))
        else:
            self.stdout.write('')
            self.stdout.write(self.style.NOTICE('База данных НЕ изменена. Для применения выполните: python manage.py split_company_bin --apply'))
