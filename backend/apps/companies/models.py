from django.db import models
from django.conf import settings
from apps.common.crypto import encrypt_password, decrypt_password
from .utils import clean_iiko_version, invalidate_distribution_cache

class City(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название города')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        verbose_name = 'Город'
        verbose_name_plural = 'Города'
        ordering = ['name']

    def __str__(self):
        return self.name


class BusinessType(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Тип заведения')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        verbose_name = 'Тип заведения'
        verbose_name_plural = 'Типы заведений'
        ordering = ['name']

    def __str__(self):
        return self.name


class LicenceType(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Тип лицензии')
    requires_tech_access = models.BooleanField(default=False, verbose_name='Технический доступ')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        verbose_name = 'Тип лицензии'
        verbose_name_plural = 'Типы лицензий'
        ordering = ['name']

    def __str__(self):
        return self.name


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Департамент')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    class Meta:
        verbose_name = 'Департамент'
        verbose_name_plural = 'Департаменты'
        ordering = ['name']

    def __str__(self):
        return self.name


class Company(models.Model):
    class SoftwareType(models.TextChoices):
        IIKO = 'IIKO', 'iiko'
        ROSTA = 'ROSTA', 'Rosta'

    class NodeType(models.TextChoices):
        CHAIN = 'CHAIN', 'Chain (Сеть / ГО)'
        RMS = 'RMS', 'RMS (Точка / Филиал)'

    # Основная идентификация системы и типа узла
    software_type = models.CharField(
        max_length=20,
        choices=SoftwareType.choices,
        default=SoftwareType.IIKO,
        db_index=True,
        verbose_name='Система автоматизации'
    )
    node_type = models.CharField(
        max_length=20,
        choices=NodeType.choices,
        default=NodeType.RMS,
        db_index=True,
        verbose_name='Тип узла (Chain/RMS)'
    )
    parent_chain = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='branches',
        verbose_name='Головная организация сети (Chain)'
    )

    place_name = models.CharField(max_length=255, verbose_name='Название заведения')
    company_name = models.CharField(max_length=255, blank=True, verbose_name='Юр. лицо / Компания')
    bin = models.CharField(max_length=20, blank=True, db_index=True, verbose_name='БИН / ИИН')
    cabinet_name = models.CharField(max_length=255, blank=True, verbose_name='Название кабинета')
    crm_id = models.CharField(max_length=100, blank=True, db_index=True, verbose_name='CRM ID')
    uid = models.CharField(max_length=100, blank=True, db_index=True, verbose_name='UID')
    pp_id = models.CharField(max_length=50, blank=True, default='', db_index=True, verbose_name='Partners Portal ID')
    system_admin_name = models.CharField(max_length=100, blank=True, default='iikoadm', verbose_name='Логин сисадмина')
    system_admin_password_enc = models.TextField(blank=True, verbose_name='Зашифрованный пароль сисадмина')
    business_type = models.CharField(max_length=100, blank=True, db_index=True, verbose_name='Тип заведения')
    licence_type = models.CharField(max_length=100, blank=True, db_index=True, verbose_name='Тип лицензии')
    iiko_version = models.CharField(max_length=100, blank=True, verbose_name='Версия iiko')
    server_name = models.CharField(max_length=255, blank=True, db_index=True, verbose_name='Сервер / Домен')
    port_number = models.CharField(max_length=20, blank=True, default='443', verbose_name='Порт')
    image_link = models.TextField(blank=True, verbose_name='Ссылка на изображение')
    no_ip = models.CharField(max_length=50, blank=True, verbose_name='No-IP / DDNS')
    iiko_rosta = models.CharField(max_length=50, blank=True, db_index=True, verbose_name='iiko Rosta')
    sort_number = models.IntegerField(null=True, blank=True, db_index=True, verbose_name='Порядок сортировки / ID сети')
    helpdesk_its = models.CharField(max_length=50, blank=True, verbose_name='HelpDesk ITS')
    its_expires_at = models.DateField(null=True, blank=True, db_index=True, verbose_name='Срок действия ИТС')
    its_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='Стоимость ИТС (₸)')
    city = models.CharField(max_length=100, blank=True, db_index=True, verbose_name='Город')
    department = models.CharField(max_length=100, default='Запад', blank=True, db_index=True, verbose_name='Департамент')
    status = models.BooleanField(default=True, db_index=True, verbose_name='Активен')
    launch_date = models.DateField(null=True, blank=True, db_index=True, verbose_name='Дата запуска заведения')
    deactivation_date = models.DateField(null=True, blank=True, db_index=True, verbose_name='Дата деактивации')
    deactivation_comment = models.TextField(blank=True, default='', verbose_name='Причина/комментарий деактивации')
    iiko_web_address = models.TextField(blank=True, verbose_name='Адрес iikoWeb')
    license_data = models.JSONField(default=dict, blank=True, verbose_name='Информация о лицензиях')
    license_updated_at = models.DateTimeField(null=True, blank=True, verbose_name='Дата обновления лицензии')
    last_license_error = models.TextField(blank=True, verbose_name='Последняя ошибка обновления лицензии')
    server_status = models.CharField(max_length=16, blank=True, default='', verbose_name='Статус сервера')
    server_status_reason = models.CharField(max_length=255, blank=True, default='', verbose_name='Причина статуса сервера')
    server_latency_ms = models.IntegerField(null=True, blank=True, verbose_name='Задержка ответа сервера (мс)')
    server_checked_at = models.DateTimeField(null=True, blank=True, verbose_name='Время последней проверки сервера')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_companies',
        verbose_name='Автор обновления'
    )

    class Meta:
        verbose_name = 'Заведение (Клиент)'
        verbose_name_plural = 'Заведения (Клиенты)'
        ordering = ['place_name', 'id']

    def __str__(self):
        type_str = f"[{self.node_type}] " if self.node_type == self.NodeType.CHAIN else ""
        return f"{type_str}{self.place_name} ({self.city or 'Без города'})"

    def set_password(self, plain_password: str):
        self.system_admin_password_enc = encrypt_password(plain_password)

    def get_password(self) -> str:
        return decrypt_password(self.system_admin_password_enc)

    def save(self, *args, **kwargs):
        if not self.pk and not self.launch_date:
            from django.utils import timezone
            self.launch_date = timezone.now().date()

        if not self.status:
            self.helpdesk_its = 'Нет'
            self.its_expires_at = None
            self.its_cost = 0
            if not self.deactivation_date:
                from django.utils import timezone
                self.deactivation_date = timezone.now().date()
            if 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                kwargs['update_fields'] = list(set(kwargs['update_fields']) | {'helpdesk_its', 'its_expires_at', 'its_cost', 'deactivation_date', 'deactivation_comment'})
        else:
            if self.deactivation_date is not None or self.deactivation_comment:
                self.deactivation_date = None
                self.deactivation_comment = ''
                if 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                    kwargs['update_fields'] = list(set(kwargs['update_fields']) | {'deactivation_date', 'deactivation_comment'})
            if self.its_cost is None:
                self.its_cost = 0
                if 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                    kwargs['update_fields'] = list(set(kwargs['update_fields']) | {'its_cost'})
            if self.pk:
                try:
                    # If activating an establishment that has active ITS subscriptions, restore ITS parameters
                    active_its = self.company_services.filter(status=True, service__is_its=True).order_by('-expires_at').first()
                    if active_its:
                        self.helpdesk_its = 'Да'
                        if not self.its_expires_at:
                            self.its_expires_at = active_its.expires_at
                        self.its_cost = active_its.total_cost
                        if 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                            kwargs['update_fields'] = list(set(kwargs['update_fields']) | {'helpdesk_its', 'its_expires_at', 'its_cost'})
                    elif self.node_type == self.NodeType.RMS and self.parent_chain and self.parent_chain.helpdesk_its == 'Да':
                        self.helpdesk_its = 'Да'
                        if not self.its_expires_at:
                            self.its_expires_at = self.parent_chain.its_expires_at
                        if 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                            kwargs['update_fields'] = list(set(kwargs['update_fields']) | {'helpdesk_its', 'its_expires_at'})
                except Exception:
                    pass

        if self.iiko_version:
            self.iiko_version = clean_iiko_version(self.iiko_version)
        super().save(*args, **kwargs)


class AnydeskStation(models.Model):
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='anydesk_stations',
        verbose_name='Заведение'
    )
    description = models.CharField(max_length=255, blank=True, verbose_name='Описание рабочего места')
    anydesk_id = models.CharField(max_length=50, db_index=True, verbose_name='AnyDesk ID')
    any_pass = models.CharField(max_length=100, blank=True, verbose_name='Пароль AnyDesk')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создан')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлен')

    class Meta:
        verbose_name = 'Станция AnyDesk'
        verbose_name_plural = 'Станции AnyDesk'
        ordering = ['company', 'description', 'id']

    def __str__(self):
        return f"{self.company.place_name} — {self.description or self.anydesk_id}"


class IikoDistribution(models.Model):
    iiko_version = models.CharField(max_length=100, db_index=True, verbose_name='Версия iiko')
    type = models.CharField(max_length=50, default='RMS', verbose_name='Тип (RMS / Chain)')
    link_ya = models.TextField(verbose_name='Ссылка на Яндекс.Диск')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создан')

    class Meta:
        verbose_name = 'Дистрибутив iiko'
        verbose_name_plural = 'Дистрибутивы iiko'
        ordering = ['-iiko_version']

    def __str__(self):
        return f"iiko {self.iiko_version} ({self.type})"

    def save(self, *args, **kwargs):
        if self.iiko_version:
            self.iiko_version = clean_iiko_version(self.iiko_version)
        invalidate_distribution_cache()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        invalidate_distribution_cache()
        super().delete(*args, **kwargs)


class AnydeskVersion(models.Model):
    name = models.CharField(max_length=100, verbose_name='Название профиля')
    exe_path = models.CharField(
        max_length=500,
        blank=True,
        default=r'C:\Program Files (x86)\AnyDesk\AnyDesk.exe',
        verbose_name='Путь к AnyDesk.exe'
    )
    is_sandbox = models.BooleanField(default=False, verbose_name='Запуск через песочницу (Sandboxie)')
    sandbox_params = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Параметры песочницы (/box:...)'
    )
    is_default = models.BooleanField(default=False, verbose_name='По умолчанию')
    order = models.IntegerField(default=0, verbose_name='Порядок сортировки')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создан')

    class Meta:
        verbose_name = 'Версия / Профиль AnyDesk'
        verbose_name_plural = 'Версии / Профили AnyDesk'
        ordering = ['order', 'id']

    def __str__(self):
        sandbox_tag = f" [Sandbox: {self.sandbox_params}]" if self.is_sandbox else ""
        return f"{self.name}{sandbox_tag}"


class ServiceType(models.Model):
    name = models.CharField(max_length=150, unique=True, verbose_name='Название услуги')
    code = models.CharField(max_length=50, blank=True, verbose_name='Код услуги')
    is_its = models.BooleanField(default=False, db_index=True, verbose_name='Является базовым ИТС')
    description = models.TextField(blank=True, verbose_name='Описание услуги')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    class Meta:
        verbose_name = 'Вид услуги'
        verbose_name_plural = 'Каталог услуг'
        ordering = ['-is_its', 'name']

    def __str__(self):
        return self.name


class CompanyService(models.Model):
    class PricingType(models.TextChoices):
        MANUAL = 'MANUAL', 'Фиксированная сумма'
        PER_RMS = 'PER_RMS', 'За каждую точку (RMS)'
        PER_FRONT = 'PER_FRONT', 'За каждый Front'

    class PeriodType(models.TextChoices):
        MONTHLY = 'MONTHLY', 'Ежемесячная подписка'
        QUARTERLY = 'QUARTERLY', 'Квартальная'
        YEARLY = 'YEARLY', 'Годовая'
        ONE_TIME = 'ONE_TIME', 'Разовая'

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='company_services',
        verbose_name='Компания / Заведение'
    )
    service = models.ForeignKey(
        ServiceType,
        on_delete=models.CASCADE,
        related_name='subscriptions',
        verbose_name='Услуга'
    )
    service_name = models.CharField(max_length=150, blank=True, verbose_name='Название услуги')
    period_type = models.CharField(
        max_length=20,
        choices=PeriodType.choices,
        default=PeriodType.MONTHLY,
        verbose_name='Период / Тариф'
    )
    pricing_type = models.CharField(
        max_length=20,
        choices=PricingType.choices,
        default=PricingType.MANUAL,
        verbose_name='Метод расчёта стоимости'
    )
    cost_per_rms = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Ставка за 1 ед. (RMS / Front) (₸)'
    )
    quantity = models.PositiveIntegerField(
        default=1,
        verbose_name='Количество точек / касс'
    )
    total_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Итоговая стоимость (₸)'
    )
    start_date = models.DateField(null=True, blank=True, verbose_name='Дата начала')
    expires_at = models.DateField(db_index=True, verbose_name='Срок действия до')
    status = models.BooleanField(default=True, db_index=True, verbose_name='Активна')
    comment = models.TextField(blank=True, verbose_name='Комментарий / Договор')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Создано')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')

    class Meta:
        verbose_name = 'Услуга компании'
        verbose_name_plural = 'Услуги компаний'
        ordering = ['expires_at', 'company__place_name']

    def __str__(self):
        return f"{self.company.place_name} — {self.service_name or self.service.name} (до {self.expires_at})"

    def calculate_cost(self):
        if self.pricing_type in [self.PricingType.PER_RMS, self.PricingType.PER_FRONT]:
            qty = self.quantity if (self.quantity is not None and self.quantity > 0) else 1
            return self.cost_per_rms * qty
        return self.total_cost

    def save(self, *args, **kwargs):
        old_company_id = None
        if self.pk:
            try:
                old_inst = CompanyService.objects.only('company_id').get(pk=self.pk)
                if old_inst.company_id != self.company_id:
                    old_company_id = old_inst.company_id
            except CompanyService.DoesNotExist:
                pass

        if not self.service_name and self.service_id:
            self.service_name = self.service.name
        if self.pricing_type in [self.PricingType.PER_RMS, self.PricingType.PER_FRONT] and self.cost_per_rms > 0:
            qty = self.quantity if (self.quantity is not None and self.quantity > 0) else 1
            self.total_cost = self.cost_per_rms * qty
        super().save(*args, **kwargs)

        # Synchronize Company.helpdesk_its and its_expires_at if this is an ITS service
        if self.service and self.service.is_its:
            if self.status and self.company.status:
                Company.objects.filter(id=self.company_id, status=True).update(
                    helpdesk_its='Да',
                    its_expires_at=self.expires_at,
                    its_cost=self.total_cost
                )
                if self.company.node_type == Company.NodeType.CHAIN:
                    # ONLY active branches receive ITS! Inactive branches must not get ITS.
                    self.company.branches.filter(status=True).update(
                        helpdesk_its='Да',
                        its_expires_at=self.expires_at
                    )
                    self.company.branches.filter(status=False).update(
                        helpdesk_its='Нет',
                        its_expires_at=None,
                        its_cost=0
                    )
            else:
                has_active = CompanyService.objects.filter(company_id=self.company_id, service__is_its=True, status=True).exclude(pk=self.pk).exists()
                if not has_active:
                    Company.objects.filter(id=self.company_id).update(
                        helpdesk_its='Нет',
                        its_expires_at=None,
                        its_cost=0
                    )
                    if self.company.node_type == Company.NodeType.CHAIN:
                        self.company.branches.update(
                            helpdesk_its='Нет',
                            its_expires_at=None,
                            its_cost=0
                        )

            if old_company_id:
                has_active_old = CompanyService.objects.filter(company_id=old_company_id, service__is_its=True, status=True).exists()
                if not has_active_old:
                    Company.objects.filter(id=old_company_id).update(
                        helpdesk_its='Нет',
                        its_expires_at=None,
                        its_cost=0
                    )
                    old_comp = Company.objects.filter(id=old_company_id).first()
                    if old_comp and old_comp.node_type == Company.NodeType.CHAIN:
                        old_comp.branches.update(
                            helpdesk_its='Нет',
                            its_expires_at=None,
                            its_cost=0
                        )

    def delete(self, *args, **kwargs):
        cid = self.company_id
        is_its = bool(self.service and self.service.is_its)
        super().delete(*args, **kwargs)
        if is_its:
            has_other = CompanyService.objects.filter(company_id=cid, service__is_its=True, status=True).exists()
            if not has_other:
                Company.objects.filter(id=cid).update(
                    helpdesk_its='Нет',
                    its_expires_at=None,
                    its_cost=0
                )
                comp = Company.objects.filter(id=cid).first()
                if comp and comp.node_type == Company.NodeType.CHAIN:
                    comp.branches.update(
                        helpdesk_its='Нет',
                        its_expires_at=None,
                        its_cost=0
                    )


class QuickAnydeskHistory(models.Model):
    anydesk_id = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        verbose_name='AnyDesk ID'
    )
    company_name = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name='Заведение / примечание'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Создан'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        db_index=True,
        verbose_name='Последнее использование'
    )

    class Meta:
        verbose_name = 'История быстрого AnyDesk'
        verbose_name_plural = 'История быстрого AnyDesk'
        ordering = ['-updated_at']

    def __str__(self):
        if self.company_name:
            return f"{self.anydesk_id} ({self.company_name})"
        return self.anydesk_id

    @classmethod
    def record_usage(cls, anydesk_id, company_name=''):
        import re
        from django.utils import timezone

        # Convert Kazakh number-row keys if present
        raw_str = str(anydesk_id or '')
        KZ_MAP = {
            '"': '1', '«': '1', '»': '1', '“': '1', '”': '1',
            'ә': '2', 'Ә': '2', 'і': '3', 'І': '3',
            'ң': '4', 'Ң': '4', 'ғ': '5', 'Ғ': '5',
            'ү': '6', 'Ү': '6', 'ұ': '7', 'Ұ': '7',
            'қ': '8', 'Қ': '8', 'ө': '9', 'Ө': '9',
            'һ': '0', 'Һ': '0',
        }
        converted = ''.join(KZ_MAP.get(c, c) for c in raw_str)
        # Strip all whitespace from the ID
        cleaned_id = re.sub(r'\s+', '', converted).strip()
        if not cleaned_id:
            return None

        # If company_name is not provided, look it up in AnydeskStation
        if not company_name:
            station = AnydeskStation.objects.filter(anydesk_id=cleaned_id).select_related('company').first()
            if station and station.company:
                company_name = station.company.place_name
                if station.description:
                    company_name += f" ({station.description})"

        obj, created = cls.objects.update_or_create(
            anydesk_id=cleaned_id,
            defaults={
                'company_name': company_name or '',
                'updated_at': timezone.now(),
            }
        )
        if not created:
            obj.updated_at = timezone.now()
            if company_name and not obj.company_name:
                obj.company_name = company_name
            obj.save(update_fields=['updated_at', 'company_name'])

        # Buffer limit: maximum 500 records
        # If total records exceed 500, delete oldest records
        MAX_RECORDS = 500
        total = cls.objects.count()
        if total > MAX_RECORDS:
            keep_ids = list(
                cls.objects.order_by('-updated_at')
                .values_list('id', flat=True)[:MAX_RECORDS]
            )
            cls.objects.exclude(id__in=keep_ids).delete()

        return obj


def default_schedule_times():
    return ['06:00', '13:00']


class ServerCheckConfig(models.Model):
    """
    Singleton configuration and run state for scheduled (06:00 / 13:00) and manual
    batch iiko server availability checks.
    Empty filter list [] means "All values selected".
    """
    schedule_enabled = models.BooleanField(default=True, verbose_name='Расписание включено')
    schedule_times = models.JSONField(default=default_schedule_times, blank=True, verbose_name='Время запуска (Asia/Almaty)')
    timeout_seconds = models.PositiveSmallIntegerField(default=3, verbose_name='Таймаут на 1 сервер (сек)')

    # Filter criteria (empty list = all selected)
    departments = models.JSONField(default=list, blank=True, verbose_name='Департаменты')
    statuses = models.JSONField(default=list, blank=True, verbose_name='Статусы заведений (active/inactive)')
    license_statuses = models.JSONField(default=list, blank=True, verbose_name='Состояние лицензии')
    iiko_versions = models.JSONField(default=list, blank=True, verbose_name='Версии iiko')

    # Batch run tracking
    is_running = models.BooleanField(default=False, verbose_name='Проверка выполняется')
    last_run_started_at = models.DateTimeField(null=True, blank=True, verbose_name='Начало последнего запуска')
    last_run_finished_at = models.DateTimeField(null=True, blank=True, verbose_name='Завершение последнего запуска')
    last_run_trigger = models.CharField(max_length=20, blank=True, default='', verbose_name='Тип запуска (scheduled/manual)')
    last_scheduled_slot = models.CharField(max_length=32, blank=True, default='', verbose_name='Последний выполненный слот расписания')
    total_targets = models.IntegerField(default=0, verbose_name='Всего серверов к проверке')
    checked_count = models.IntegerField(default=0, verbose_name='Проверено серверов')
    online_count = models.IntegerField(default=0, verbose_name='Доступно (online)')
    offline_count = models.IntegerField(default=0, verbose_name='Недоступно (offline)')

    updated_at = models.DateTimeField(auto_now=True, verbose_name='Обновлено')
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='updated_server_check_configs',
        verbose_name='Изменил'
    )

    class Meta:
        verbose_name = 'Настройки проверки серверов'
        verbose_name_plural = 'Настройки проверки серверов'

    def __str__(self):
        return f"ServerCheckConfig (running={self.is_running}, times={self.schedule_times})"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj



