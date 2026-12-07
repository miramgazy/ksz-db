import base64
from django.utils import timezone
from django.db.models import F, Value, IntegerField, Case, When
from django.db.models.functions import Coalesce
from rest_framework import viewsets, permissions, status, pagination
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.common.permissions import ReadOnlyForViewer
from .models import Company, AnydeskStation, IikoDistribution, City, BusinessType, LicenceType, Department, AnydeskVersion, ServiceType, CompanyService, QuickAnydeskHistory
from .utils import (
    version_sort_key,
    clean_iiko_version,
    sync_iiko_version_with_distributions,
    get_distribution_link,
    cascade_update_company_versions,
    extract_base_iiko_version,
    invalidate_distribution_cache,
)
from .serializers import (
    CompanyListSerializer,
    CompanyDetailSerializer,
    AnydeskStationSerializer,
    IikoDistributionSerializer,
    CitySerializer,
    BusinessTypeSerializer,
    LicenceTypeSerializer,
    DepartmentSerializer,
    ChainOptionSerializer,
    AnydeskVersionSerializer,
    ServiceTypeSerializer,
    CompanyServiceSerializer,
    QuickAnydeskHistorySerializer,
)

class CityViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Cities directory.
    """
    queryset = City.objects.all().order_by('name')
    serializer_class = CitySerializer
    permission_classes = (ReadOnlyForViewer,)
    search_fields = ('name',)

    def perform_update(self, serializer):
        old_name = self.get_object().name
        instance = serializer.save()
        new_name = instance.name
        if old_name != new_name:
            # Synchronize companies with this city
            Company.objects.filter(city=old_name).update(city=new_name)


class BusinessTypeViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Business Types directory (Кафе, Ресторан, etc.).
    """
    queryset = BusinessType.objects.all().order_by('name')
    serializer_class = BusinessTypeSerializer
    permission_classes = (ReadOnlyForViewer,)
    search_fields = ('name',)

    def perform_update(self, serializer):
        old_name = self.get_object().name
        instance = serializer.save()
        new_name = instance.name
        if old_name != new_name:
            Company.objects.filter(business_type=old_name).update(business_type=new_name)


class LicenceTypeViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Licence Types directory (Cloud, LifeTime, etc.).
    """
    queryset = LicenceType.objects.all().order_by('name')
    serializer_class = LicenceTypeSerializer
    permission_classes = (ReadOnlyForViewer,)
    search_fields = ('name',)

    def perform_update(self, serializer):
        old_name = self.get_object().name
        instance = serializer.save()
        new_name = instance.name
        if old_name != new_name:
            Company.objects.filter(licence_type=old_name).update(licence_type=new_name)


class DepartmentViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Departments directory (Запад, Алматы, etc.).
    """
    queryset = Department.objects.all().order_by('name')
    serializer_class = DepartmentSerializer
    permission_classes = (ReadOnlyForViewer,)
    search_fields = ('name',)

    def perform_update(self, serializer):
        old_name = self.get_object().name
        instance = serializer.save()
        new_name = instance.name
        if old_name != new_name:
            Company.objects.filter(department=old_name).update(department=new_name)


class CompanyPagination(pagination.PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 200


class CompanyViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Companies / Places of service.
    - Read operations available to VIEWER, MANAGER, SUPERADMIN.
    - Write operations restricted to MANAGER and SUPERADMIN.
    """
    permission_classes = (ReadOnlyForViewer,)
    pagination_class = CompanyPagination
    search_fields = (
        'place_name', 'company_name', 'bin', 'cabinet_name',
        'crm_id', 'uid', 'server_name', 'city'
    )
    filterset_fields = (
        'status', 'iiko_rosta', 'business_type',
        'software_type', 'node_type', 'parent_chain',
        'helpdesk_its'
    )
    ordering_fields = (
        'place_name', 'city', 'status', 'updated_at', 'id', 'created_at',
        'software_type', 'node_type', 'sort_number', 'helpdesk_its', 'iiko_version', 'licence_type'
    )

    def get_queryset(self):
        # Annotate with effective_chain_id to group Chain + Branches together
        # If company has parent_chain, group by parent_chain_id. If it is Chain, group by its own id.
        from django.db.models import Q
        qs = Company.objects.select_related('parent_chain').prefetch_related('anydesk_stations', 'branches', 'cash_registers').annotate(
            effective_chain_id=Coalesce('parent_chain_id', 'id'),
            is_branch=Case(
                When(node_type='CHAIN', then=Value(0)),
                default=Value(1),
                output_field=IntegerField()
            )
        )

        chain_id = self.request.query_params.get('chain_id')
        if chain_id:
            qs = qs.filter(Q(id=chain_id) | Q(parent_chain_id=chain_id))

        its = self.request.query_params.get('its')
        if its == 'yes':
            qs = qs.filter(helpdesk_its='Да', status=True)
        elif its == 'no':
            qs = qs.filter(Q(helpdesk_its='Нет') | Q(status=False) | Q(helpdesk_its__isnull=True) | Q(helpdesk_its=''))
        elif its in ['over_month', 'week_month', 'week', 'day', 'expired']:
            from datetime import date, timedelta
            today = date.today()
            qs = qs.filter(helpdesk_its='Да', status=True)
            if its == 'over_month':
                qs = qs.filter(its_expires_at__gt=today + timedelta(days=30))
            elif its == 'week_month':
                qs = qs.filter(
                    its_expires_at__gte=today + timedelta(days=8),
                    its_expires_at__lte=today + timedelta(days=30)
                )
            elif its == 'week':
                qs = qs.filter(
                    its_expires_at__gte=today + timedelta(days=1),
                    its_expires_at__lte=today + timedelta(days=7)
                )
            elif its == 'day':
                qs = qs.filter(its_expires_at=today)
            elif its == 'expired':
                qs = qs.filter(its_expires_at__lt=today)

        # Filter by city (supports single or comma-separated multiple cities)
        city_param = self.request.query_params.get('city')
        if city_param:
            city_list = [c.strip() for c in city_param.split(',') if c.strip()]
            if city_list:
                qs = qs.filter(city__in=city_list)

        # Filter by licence_type (supports single or comma-separated multiple licence types)
        licence_type_param = self.request.query_params.get('licence_type')
        if licence_type_param:
            licence_type_list = [lt.strip() for lt in licence_type_param.split(',') if lt.strip()]
            if licence_type_list:
                qs = qs.filter(licence_type__in=licence_type_list)

        # Filter by department (supports single or comma-separated multiple departments)
        department_param = self.request.query_params.get('department')
        if department_param:
            department_list = [d.strip() for d in department_param.split(',') if d.strip()]
            if department_list:
                qs = qs.filter(department__in=department_list)

        # Filter by iiko_version
        versions_param = self.request.query_params.get('iiko_version')
        if versions_param:
            version_list = [v.strip() for v in versions_param.split(',') if v.strip()]
            if version_list:
                ver_q = Q(iiko_version__in=version_list)
                for v in version_list:
                    parts = v.split('.')
                    if len(parts) == 3:
                        ver_q |= Q(iiko_version__startswith=f"{v}.")
                qs = qs.filter(ver_q)

        # Filter by license_status
        license_status_param = self.request.query_params.get('license_status')
        if license_status_param:
            from .license_parser import is_license_active
            selected_statuses = set(s.strip() for s in license_status_param.split(',') if s.strip())
            if 'none' in selected_statuses:
                selected_statuses.add('not_requested')

            matched_ids = []
            candidates = qs.values_list('id', 'last_license_error', 'license_data', 'license_updated_at')
            for cid, err, lic, updated_at in candidates:
                if err:
                    c_status = 'error'
                elif not lic or not isinstance(lic, dict) or (not lic.get('success') and not lic.get('modules') and not lic.get('expiration') and not updated_at):
                    c_status = 'not_requested'
                elif is_license_active(lic):
                    c_status = 'active'
                else:
                    c_status = 'expired'

                if c_status in selected_statuses:
                    matched_ids.append(cid)
            qs = qs.filter(id__in=matched_ids)

        ordering = self.request.query_params.get('ordering', '')
        if not ordering or ordering == 'chain_smart':
            # Default smart sort:
            # 1. Newest chains and single establishments first (-effective_chain_id)
            # 2. Inside chain: Head Office (CHAIN) always first (is_branch=0), then branches (is_branch=1)
            # 3. Oldest to newest branch order (id)
            return qs.order_by('-effective_chain_id', 'is_branch', 'id')
        elif ordering == '-created_at':
            return qs.order_by('-created_at', '-id')
        elif ordering == 'place_name':
            return qs.order_by('place_name', 'id')
        elif ordering == '-place_name':
            return qs.order_by('-place_name', '-id')
        elif ordering == 'city':
            return qs.order_by('city', 'place_name')
        elif ordering == 'department':
            return qs.order_by('department', 'place_name')
        elif ordering == '-department':
            return qs.order_by('-department', 'place_name')
        elif ordering in ('iiko_version', '-iiko_version'):
            from django.db import connection
            from django.db.models.expressions import RawSQL
            if connection.vendor == 'postgresql':
                # Semantic version array [9, 5, 8] for proper numerical comparison (e.g. 9.10 > 9.9)
                version_arr = RawSQL(
                    "CASE WHEN iiko_version ~ '^([0-9]+\\.)*[0-9]+$' THEN string_to_array(iiko_version, '.')::int[] ELSE NULL END",
                    ()
                )
                if ordering == 'iiko_version':
                    return qs.order_by(version_arr.asc(nulls_last=True), 'place_name', 'id')
                else:
                    return qs.order_by(version_arr.desc(nulls_last=True), 'place_name', 'id')
            else:
                if ordering == 'iiko_version':
                    return qs.order_by(F('iiko_version').asc(nulls_last=True), 'place_name', 'id')
                else:
                    return qs.order_by(F('iiko_version').desc(nulls_last=True), 'place_name', 'id')

        return qs.order_by(ordering)

    def get_serializer_class(self):
        if self.action == 'list':
            return CompanyListSerializer
        return CompanyDetailSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['tech_access_licence_types'] = {
            name.strip().lower()
            for name in LicenceType.objects.filter(requires_tech_access=True).values_list('name', flat=True)
            if name
        }
        return context

    @action(detail=False, methods=['get'])
    def chains(self, request):
        """
        Returns all CHAIN companies to populate Chain selector in create/edit modal.
        """
        chains = Company.objects.filter(
            node_type=Company.NodeType.CHAIN
        ).prefetch_related('branches').order_by('place_name')
        serializer = ChainOptionSerializer(chains, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def filter_options(self, request):
        """
        Returns distinct values for dropdown filters on the frontend.
        """
        cities = list(City.objects.values_list('name', flat=True).order_by('name'))
        if not cities:
            cities = list(Company.objects.exclude(city='').values_list('city', flat=True).distinct().order_by('city'))

        business_types = list(BusinessType.objects.values_list('name', flat=True).order_by('name'))
        if not business_types:
            business_types = list(Company.objects.exclude(business_type='').values_list('business_type', flat=True).distinct().order_by('business_type'))

        licence_types = list(LicenceType.objects.values_list('name', flat=True).order_by('name'))
        if not licence_types:
            licence_types = list(Company.objects.exclude(licence_type='').values_list('licence_type', flat=True).distinct().order_by('licence_type'))

        departments = list(Department.objects.values_list('name', flat=True).order_by('name'))
        if not departments:
            departments = list(Company.objects.exclude(department='').values_list('department', flat=True).distinct().order_by('department'))
        if not departments:
            departments = ['Запад', 'Алматы', 'Шымкент', 'Астана', 'Караганды']

        raw_versions = set()
        for v in IikoDistribution.objects.values_list('iiko_version', flat=True):
            cleaned = clean_iiko_version(v)
            if cleaned:
                raw_versions.add(cleaned)
        for v in Company.objects.exclude(iiko_version='').values_list('iiko_version', flat=True):
            cleaned = clean_iiko_version(v)
            if cleaned:
                raw_versions.add(cleaned)
        iiko_versions = sorted(list(raw_versions), key=version_sort_key, reverse=True)

        iiko_rosta_values = list(Company.objects.exclude(iiko_rosta='').values_list('iiko_rosta', flat=True).distinct().order_by('iiko_rosta'))

        chains = list(Company.objects.filter(node_type=Company.NodeType.CHAIN).values('id', 'place_name').order_by('place_name'))

        # Counts by software_type, status and its (both total establishments and unique companies/chains)
        def count_its_companies(qs):
            return qs.filter(helpdesk_its='Да', status=True).annotate(gid=Coalesce('parent_chain_id', 'id')).values('gid').distinct().count()

        total_count = Company.objects.count()
        active_count = Company.objects.filter(status=True).count()
        its_count = Company.objects.filter(helpdesk_its='Да', status=True).count()
        its_companies_count = count_its_companies(Company.objects.all())

        iiko_qs = Company.objects.filter(software_type=Company.SoftwareType.IIKO)
        iiko_count = iiko_qs.count()
        iiko_active_count = iiko_qs.filter(status=True).count()
        iiko_its_count = iiko_qs.filter(helpdesk_its='Да', status=True).count()
        iiko_its_companies_count = count_its_companies(iiko_qs)

        rosta_qs = Company.objects.filter(software_type=Company.SoftwareType.ROSTA)
        rosta_count = rosta_qs.count()
        rosta_active_count = rosta_qs.filter(status=True).count()
        rosta_its_count = rosta_qs.filter(helpdesk_its='Да', status=True).count()
        rosta_its_companies_count = count_its_companies(rosta_qs)

        return Response({
            'cities': cities,
            'departments': departments,
            'business_types': business_types,
            'licence_types': licence_types,
            'iiko_versions': iiko_versions,
            'iiko_rosta': iiko_rosta_values,
            'chains': chains,
            'total_count': total_count,
            'active_count': active_count,
            'its_count': its_count,
            'its_companies_count': its_companies_count,
            'iiko_count': iiko_count,
            'iiko_active_count': iiko_active_count,
            'iiko_its_count': iiko_its_count,
            'iiko_its_companies_count': iiko_its_companies_count,
            'rosta_count': rosta_count,
            'rosta_active_count': rosta_active_count,
            'rosta_its_count': rosta_its_count,
            'rosta_its_companies_count': rosta_its_companies_count,
        })

    @action(detail=False, methods=['get'], url_path='export-excel')
    def export_excel(self, request):
        """
        Exports all companies matching active filters & ordering into an Excel (.xlsx) file.
        Columns: Название, ИТС, CRMID, UID, Сервер, Лицензия, Версия, Департамент, Статус.
        """
        from django.http import HttpResponse
        from django.utils import timezone
        from .xlsx_export import build_xlsx_bytes

        qs = self.filter_queryset(self.get_queryset())

        headers = ['Название', 'ИТС', 'CRMID', 'UID', 'Сервер', 'Лицензия', 'Версия', 'Департамент', 'Статус']
        rows = []
        for c in qs:
            has_its = bool(c.status and c.helpdesk_its == 'Да')
            if has_its:
                if c.its_expires_at:
                    its_val = f"Да (до {c.its_expires_at.strftime('%d.%m.%Y')})"
                else:
                    its_val = 'Да'
                its_style = 2
            else:
                its_val = ''
                its_style = 0

            server_val = (c.server_name or '').strip()
            port_val = (c.port_number or '').strip()
            if server_val and port_val and port_val != '443':
                server_display = f'{server_val}:{port_val}'
            else:
                server_display = server_val

            licence_val = c.licence_type or ('Rosta' if c.software_type == 'ROSTA' else '')
            version_val = c.iiko_version or ('Rosta' if c.software_type == 'ROSTA' else '')
            department_val = c.department or 'Запад'
            status_val = 'Активный' if c.status else 'Неактивный'
            status_style = 4 if c.status else 3

            rows.append([
                (c.place_name or '', 0),
                (its_val, its_style),
                (c.crm_id or '', 0),
                (c.uid or '', 0),
                (server_display, 0),
                (licence_val, 0),
                (version_val, 0),
                (department_val, 0),
                (status_val, status_style),
            ])

        xlsx_bytes = build_xlsx_bytes(headers, rows, sheet_name='Заведения')
        stamp = timezone.localtime(timezone.now()).strftime('%Y-%m-%d_%H-%M')
        filename = f'ksz_companies_{stamp}.xlsx'

        response = HttpResponse(
            xlsx_bytes,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(updated_by=user)

    def perform_update(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(updated_by=user)

    def destroy(self, request, *args, **kwargs):
        if request.user.role != 'SUPERADMIN':
            return Response(
                {"detail": "Удаление заведений разрешено только суперадминистратору."},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['get'])
    def clearbat_params(self, request, pk=None):
        """
        Calculates and returns pre-encoded parameters for ClearBat protocol and helper launch.
        ClearBat SQLite database (Entities table) strictly requires passwords to be Base64-encoded.
        """
        company = self.get_object()
        server = company.server_name or ''
        port = company.port_number or '443'
        login = company.system_admin_name or 'iikoadm'
        password = company.get_password() or ''

        # Base64 encrypted/encoded password for ClearBat Entities SQLite
        clearbat_password = base64.b64encode(password.encode('utf-8')).decode('ascii') if password else ''

        # V2 parameter format from MS Access: ?type=iiko?url=host:port?login=user?password=pass
        raw_params = f"?type=iiko?url={server}:{port}?login={login}?password={password}"
        final_base64 = base64.b64encode(raw_params.encode('utf-8')).decode('ascii')
        full_url = f"clearbat:/{final_base64}?encode=full"

        # License updater URL: clearbat:/type=license?url=host:port?login=user?password=pass
        license_url = f"clearbat:/type=license?url={server}:{port}?login={login}?password={password}"

        return Response({
            'server': server,
            'port': port,
            'login': login,
            'password': password,
            'clearbat_password': clearbat_password,
            'raw_params': raw_params,
            'base64_params': final_base64,
            'clearbat_url': full_url,
            'license_url': license_url,
        })

    @action(detail=True, methods=['get'], url_path='check-server')
    def check_server(self, request, pk=None):
        """
        Probes the company's iiko Server URL (https://{server}:{port}/resto)
        with shared DB caching across all users:
        - online status is cached for 1 hour
        - offline status is cached for 10 minutes
        Pass ?force=1 to bypass cache and re-probe immediately.
        """
        import ipaddress
        import socket
        import ssl
        import time
        import urllib.error
        import urllib.request
        from datetime import timedelta
        from urllib.parse import urlparse
        from django.utils import timezone

        company = self.get_object()
        raw_server = (company.server_name or '').strip()
        port = (company.port_number or '443').strip() or '443'
        force = str(request.query_params.get('force', '')).lower() in ('1', 'true', 'yes')

        if not raw_server:
            return Response({
                'status': 'unknown',
                'available': False,
                'reason': 'Адрес сервера не указан',
                'http_status': None,
                'latency_ms': None,
                'checked_at': None,
                'checked_url': '',
                'cached': False,
            })

        # Shared DB cache check (online: 1 hour, offline: 10 minutes)
        if not force and company.server_checked_at and company.server_status in ('online', 'offline'):
            ttl = timedelta(hours=1) if company.server_status == 'online' else timedelta(minutes=10)
            if (timezone.now() - company.server_checked_at) < ttl:
                return Response({
                    'status': company.server_status,
                    'available': company.server_status == 'online',
                    'reason': company.server_status_reason or ('HTTP 200' if company.server_status == 'online' else 'Сервер недоступен'),
                    'http_status': None,
                    'latency_ms': company.server_latency_ms,
                    'checked_at': company.server_checked_at.isoformat(),
                    'checked_url': '',
                    'cached': True,
                })

        def save_and_respond(status_val, available, reason, http_status=None, latency_ms=None, checked_url='', persist=True):
            checked_at = timezone.now()
            if persist and status_val in ('online', 'offline'):
                Company.objects.filter(pk=company.pk).update(
                    server_status=status_val,
                    server_status_reason=(reason or '')[:255],
                    server_latency_ms=latency_ms,
                    server_checked_at=checked_at,
                )
            return Response({
                'status': status_val,
                'available': available,
                'reason': reason,
                'http_status': http_status,
                'latency_ms': latency_ms,
                'checked_at': checked_at.isoformat() if persist else None,
                'checked_url': checked_url,
                'cached': False,
            })

        preferred_scheme = 'https'
        host = raw_server
        if host.startswith('http://'):
            preferred_scheme = 'http'
            parsed = urlparse(host)
            host = parsed.hostname or host[len('http://'):].split('/')[0].split(':')[0]
            if parsed.port:
                port = str(parsed.port)
        elif host.startswith('https://'):
            parsed = urlparse(host)
            host = parsed.hostname or host[len('https://'):].split('/')[0].split(':')[0]
            if parsed.port:
                port = str(parsed.port)
        else:
            host = host.split('/')[0]
            if ':' in host and host.count(':') == 1:
                host, inline_port = host.split(':', 1)
                if inline_port.isdigit():
                    port = inline_port

        host = host.strip()
        if not host:
            return save_and_respond('unknown', False, 'Некорректный адрес сервера', persist=False)

        # SSRF guard: block loopback and link-local metadata endpoints
        if host.lower() in ('localhost', 'localhost.localdomain'):
            return save_and_respond('offline', False, 'Проверка локального адреса запрещена', persist=False)

        try:
            ip_obj = ipaddress.ip_address(host)
            if ip_obj.is_loopback or ip_obj.is_link_local:
                return save_and_respond('offline', False, 'Проверка служебного IP запрещена', persist=False)
        except ValueError:
            pass

        def probe(target_url):
            t0 = time.monotonic()
            ctx = ssl._create_unverified_context()
            req = urllib.request.Request(
                target_url,
                method='GET',
                headers={'User-Agent': 'KSZ-DB-ServerCheck/1.0'},
            )
            with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
                http_code = resp.getcode()
                resp.read(512)
                latency = int(round((time.monotonic() - t0) * 1000))
                return http_code, latency

        url = f"{preferred_scheme}://{host}:{port}/resto"
        t_start = time.monotonic()
        try:
            http_code, latency_ms = probe(url)
            available = 200 <= http_code < 400
            return save_and_respond(
                'online' if available else 'offline',
                available,
                f'HTTP {http_code}' if available else f'Сервер вернул код HTTP {http_code}',
                http_status=http_code,
                latency_ms=latency_ms,
                checked_url=url,
            )
        except urllib.error.HTTPError as e:
            latency_ms = int(round((time.monotonic() - t_start) * 1000))
            code = e.code
            if code == 401:
                return save_and_respond(
                    'online', True, 'HTTP 401 (Сервер отвечает)',
                    http_status=code, latency_ms=latency_ms, checked_url=url,
                )
            reason_map = {
                404: 'HTTP 404 (Сервер не найден или остановлен)',
                500: 'HTTP 500 (Внутренняя ошибка сервера)',
                502: 'HTTP 502 (Bad Gateway — сервер не запущен)',
                503: 'HTTP 503 (Сервис недоступен)',
                504: 'HTTP 504 (Таймаут шлюза — сервер не отвечает)',
            }
            return save_and_respond(
                'offline', False, reason_map.get(code, f'HTTP {code}'),
                http_status=code, latency_ms=latency_ms, checked_url=url,
            )
        except urllib.error.URLError as e:
            if preferred_scheme == 'https' and port != '443' and isinstance(e.reason, ssl.SSLError):
                http_url = f"http://{host}:{port}/resto"
                try:
                    http_code, latency_ms = probe(http_url)
                    available = 200 <= http_code < 400
                    return save_and_respond(
                        'online' if available else 'offline',
                        available,
                        f'HTTP {http_code}' if available else f'Сервер вернул код HTTP {http_code}',
                        http_status=http_code,
                        latency_ms=latency_ms,
                        checked_url=http_url,
                    )
                except Exception:
                    pass

            latency_ms = int(round((time.monotonic() - t_start) * 1000))
            err_reason = e.reason
            if isinstance(err_reason, socket.gaierror):
                msg = 'Домен не найден (сервер не запущен или удалён)'
            elif isinstance(err_reason, (socket.timeout, TimeoutError)):
                msg = 'Превышено время ожидания ответа (5 сек)'
            elif isinstance(err_reason, ConnectionRefusedError):
                msg = 'Соединение отклонено сервером'
            else:
                msg = f'Сервер недоступен ({err_reason})'
            return save_and_respond('offline', False, msg, latency_ms=latency_ms, checked_url=url)
        except (socket.timeout, TimeoutError):
            latency_ms = int(round((time.monotonic() - t_start) * 1000))
            return save_and_respond(
                'offline', False, 'Превышено время ожидания ответа (5 сек)',
                latency_ms=latency_ms, checked_url=url,
            )
        except Exception as e:
            latency_ms = int(round((time.monotonic() - t_start) * 1000))
            return save_and_respond(
                'offline', False, f'Ошибка подключения: {e}',
                latency_ms=latency_ms, checked_url=url,
            )

    @action(detail=True, methods=['get', 'post'], url_path='license-data')
    def license_data(self, request, pk=None):
        company = self.get_object()

        if request.method == 'GET':
            return Response({
                'id': company.id,
                'place_name': company.place_name,
                'license_data': company.license_data or {},
                'license_updated_at': company.license_updated_at,
                'last_license_error': company.last_license_error or '',
            })

        # POST
        data = request.data
        task_id = data.get('task_id')
        log_text = data.get('log_text', '')

        # Direct error passed from agent
        if not data.get('success', True) or data.get('error'):
            err_msg = data.get('error', 'Неизвестная ошибка получения лицензии')
            company.last_license_error = err_msg
            company.save(update_fields=['last_license_error'])
            if task_id:
                try:
                    from apps.companion.services import set_task_status
                    set_task_status(task_id, {
                        'status': 'error',
                        'error': err_msg,
                        'company_id': company.id
                    })
                except Exception:
                    pass
            return Response({
                'success': False,
                'error': err_msg,
                'last_license_error': company.last_license_error
            }, status=status.HTTP_400_BAD_REQUEST)

        # Parse log_text if provided, or use provided license_data dict
        parsed = None
        if log_text:
            from .license_parser import parse_clearbat_license_log, is_license_active
            parsed = parse_clearbat_license_log(log_text)
        elif isinstance(data.get('license_data'), dict):
            from .license_parser import is_license_active
            parsed = data.get('license_data')
            if 'success' not in parsed:
                parsed['success'] = True
        else:
            from .license_parser import is_license_active

        if not parsed:
            return Response({
                'success': False,
                'error': 'Не переданы данные лицензии или текст лога'
            }, status=status.HTTP_400_BAD_REQUEST)

        if not parsed.get('success'):
            err_msg = parsed.get('error', 'Ошибка разбора лога лицензий')
            company.last_license_error = err_msg
            company.save(update_fields=['last_license_error'])
            if task_id:
                try:
                    from apps.companion.services import set_task_status
                    set_task_status(task_id, {
                        'status': 'error',
                        'error': err_msg,
                        'company_id': company.id
                    })
                except Exception:
                    pass
            return Response({
                'success': False,
                'error': err_msg,
                'last_license_error': company.last_license_error
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if license is active/valid
        key_modules = data.get('key_modules')
        license_is_active = is_license_active(parsed, key_modules=key_modules)

        # Success - save license_data
        company.license_data = parsed
        company.license_updated_at = timezone.now()
        company.last_license_error = ''

        update_fields = ['license_data', 'license_updated_at', 'last_license_error']

        # Auto-activate company if active license is obtained successfully
        was_inactive = not company.status
        auto_activated = False
        if license_is_active and was_inactive:
            company.status = True
            update_fields.append('status')
            auto_activated = True

        # Auto-fill missing or blank company attributes from parsed license
        crm_val = (company.crm_id or '').strip()
        if (not crm_val or crm_val in ('-', '—', '0')) and parsed.get('crm_id'):
            company.crm_id = str(parsed['crm_id']).strip()
            if 'crm_id' not in update_fields:
                update_fields.append('crm_id')

        uid_val = (company.uid or '').strip()
        if (not uid_val or uid_val in ('-', '—', '0')) and parsed.get('uid'):
            company.uid = str(parsed['uid']).strip()
            if 'uid' not in update_fields:
                update_fields.append('uid')

        # Synchronize and update iiko_version in company and IikoDistribution
        is_new_version = False
        if parsed.get('iiko_version'):
            raw_ver = str(parsed['iiko_version']).strip()
            synced_ver, is_new_version = sync_iiko_version_with_distributions(raw_ver, company.node_type)
            if company.iiko_version != synced_ver:
                company.iiko_version = synced_ver
                if 'iiko_version' not in update_fields:
                    update_fields.append('iiko_version')

        company.save(update_fields=update_fields)

        if task_id:
            try:
                from apps.companion.services import set_task_status
                set_task_status(task_id, {
                    'status': 'completed',
                    'company_id': company.id,
                    'modules_count': parsed.get('modules_count', 0),
                    'expiration': parsed.get('expiration'),
                    'is_active': company.status,
                    'auto_activated': auto_activated,
                    'is_new_version': is_new_version,
                    'iiko_version': company.iiko_version,
                    'crm_id': company.crm_id,
                    'uid': company.uid,
                })
            except Exception:
                pass

        return Response({
            'success': True,
            'message': 'Данные лицензии успешно сохранены' + (' (заведение автоматически активировано)' if auto_activated else ''),
            'is_active': company.status,
            'auto_activated': auto_activated,
            'is_new_version': is_new_version,
            'iiko_version': company.iiko_version,
            'license_data': company.license_data,
            'license_updated_at': company.license_updated_at,
            'company': {
                'id': company.id,
                'status': company.status,
                'crm_id': company.crm_id,
                'uid': company.uid,
                'iiko_version': company.iiko_version,
            }
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='sync-version')
    def sync_version(self, request, pk=None):
        """
        Синхронизирует версию iiko заведения с таблицей дистрибутивов IikoDistribution.
        """
        company = self.get_object()
        raw_version = request.data.get('iiko_version')
        if not raw_version:
            if company.license_data and isinstance(company.license_data, dict):
                raw_version = company.license_data.get('iiko_version')
            if not raw_version:
                raw_version = company.iiko_version

        if not raw_version:
            return Response({
                'success': False,
                'error': 'Версия iiko не указана в данных заведения или лицензии'
            }, status=status.HTTP_400_BAD_REQUEST)

        synced_ver, is_new_version = sync_iiko_version_with_distributions(
            str(raw_version).strip(), company.node_type
        )

        update_fields = []
        if company.iiko_version != synced_ver:
            company.iiko_version = synced_ver
            update_fields.append('iiko_version')

        if update_fields:
            company.save(update_fields=update_fields)

        dist_link = get_distribution_link(company.iiko_version, company.node_type)
        serializer = CompanyDetailSerializer(company)

        return Response({
            'success': True,
            'iiko_version': company.iiko_version,
            'is_new_version': is_new_version,
            'distribution_link': dist_link,
            'company': serializer.data,
            'message': (
                f"Версия iiko новая ({company.iiko_version}) — добавлена в справочник дистрибутивов, необходимо заполнить поле со ссылкой!"
                if is_new_version else
                f"Версия iiko ({company.iiko_version}) успешно синхронизирована с реестром дистрибутивов!"
            )
        }, status=status.HTTP_200_OK)


class AnydeskStationViewSet(viewsets.ModelViewSet):
    """
    CRUD API for AnyDesk Stations.
    """
    queryset = AnydeskStation.objects.select_related('company').all()
    serializer_class = AnydeskStationSerializer
    permission_classes = (ReadOnlyForViewer,)
    pagination_class = CompanyPagination
    search_fields = (
        'anydesk_id', 'description',
        'company__place_name', 'company__company_name', 'company__city'
    )
    filterset_fields = ('company',)
    ordering_fields = ('id', 'description', 'anydesk_id', 'company__place_name')
    ordering = ('-id',)

    def get_queryset(self):
        import re
        from django.db.models import Q
        qs = super().get_queryset()
        search = self.request.query_params.get('search', '').strip()
        if search:
            clean_search = re.sub(r'\s+', '', search)
            if clean_search and clean_search != search:
                qs = qs.filter(
                    Q(anydesk_id__icontains=clean_search) |
                    Q(anydesk_id__icontains=search) |
                    Q(company__place_name__icontains=search) |
                    Q(description__icontains=search)
                )
        return qs


class IikoDistributionViewSet(viewsets.ModelViewSet):
    """
    Registry of iiko Office distributions and Yandex Disk links.
    """
    queryset = IikoDistribution.objects.all()
    serializer_class = IikoDistributionSerializer
    permission_classes = (ReadOnlyForViewer,)
    pagination_class = None
    search_fields = ('iiko_version', 'type')
    filterset_fields = ('type', 'iiko_version')
    ordering = ('-iiko_version',)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        items = list(queryset)
        items.sort(key=lambda x: version_sort_key(x.iiko_version), reverse=True)
        serializer = self.get_serializer(items, many=True)
        return Response(serializer.data)

    def perform_update(self, serializer):
        old_ver = self.get_object().iiko_version
        instance = serializer.save()
        new_ver = instance.iiko_version
        invalidate_distribution_cache()
        if old_ver and new_ver and old_ver != new_ver:
            Company.objects.filter(iiko_version=old_ver).update(iiko_version=new_ver)
            base_old = extract_base_iiko_version(old_ver)
            if base_old and base_old != new_ver:
                cascade_update_company_versions(base_old, new_ver)

    @action(detail=False, methods=['get'])
    def versions(self, request):
        """
        Returns list of distinct available iiko versions for dropdowns.
        """
        versions = list(
            IikoDistribution.objects.values_list('iiko_version', flat=True).distinct()
        )
        versions = sorted(versions, key=version_sort_key, reverse=True)
        return Response(versions)


class AnydeskVersionViewSet(viewsets.ModelViewSet):
    """
    CRUD API for AnyDesk profiles and Sandboxie configurations.
    """
    queryset = AnydeskVersion.objects.all().order_by('order', 'id')
    serializer_class = AnydeskVersionSerializer
    permission_classes = (ReadOnlyForViewer,)
    pagination_class = None
    search_fields = ('name', 'sandbox_params', 'exe_path')
    ordering_fields = ('order', 'id', 'name', 'is_sandbox')


class ServiceTypeViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Service Catalog types (ИТС, Сервер noIP, WhatsApp рассылка, etc.)
    """
    queryset = ServiceType.objects.all().order_by('-is_its', 'name')
    serializer_class = ServiceTypeSerializer
    permission_classes = (ReadOnlyForViewer,)
    pagination_class = None
    search_fields = ('name', 'code', 'description')


class CompanyServiceViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Company Services / Subscriptions.
    """
    queryset = CompanyService.objects.select_related('company', 'company__parent_chain', 'service').all()
    serializer_class = CompanyServiceSerializer
    permission_classes = (ReadOnlyForViewer,)
    pagination_class = None
    search_fields = (
        'company__place_name', 'company__company_name', 'company__city',
        'service_name', 'service__name', 'comment'
    )
    filterset_fields = ('company', 'service', 'status', 'period_type', 'pricing_type')
    ordering_fields = ('expires_at', 'company__place_name', 'total_cost', 'created_at')
    ordering = ('expires_at',)

    def get_queryset(self):
        # Services are rendered ONLY to active establishments
        qs = super().get_queryset().filter(company__status=True)

        exp_status = self.request.query_params.get('exp_status')
        from datetime import date, timedelta
        today = date.today()
        if exp_status == 'over_month':
            qs = qs.filter(expires_at__gt=today + timedelta(days=30), status=True)
        elif exp_status == 'week_month':
            qs = qs.filter(expires_at__gte=today + timedelta(days=8), expires_at__lte=today + timedelta(days=30), status=True)
        elif exp_status == 'week':
            qs = qs.filter(expires_at__gte=today + timedelta(days=1), expires_at__lte=today + timedelta(days=7), status=True)
        elif exp_status == 'day':
            qs = qs.filter(expires_at=today, status=True)
        elif exp_status == 'expired':
            qs = qs.filter(expires_at__lt=today)
        elif exp_status == 'active':
            qs = qs.filter(expires_at__gte=today, status=True)

        is_its = self.request.query_params.get('is_its')
        if is_its == 'true':
            qs = qs.filter(service__is_its=True)
        elif is_its == 'false':
            qs = qs.filter(service__is_its=False)

        node_type = self.request.query_params.get('node_type')
        if node_type:
            qs = qs.filter(company__node_type=node_type)

        return qs

    @action(detail=True, methods=['post'])
    def renew(self, request, pk=None):
        """
        Quick renewal of a subscription:
        Payload options:
          - months: integer (1, 3, 6, 12)
          - new_date: 'YYYY-MM-DD'
        """
        sub = self.get_object()
        from datetime import date
        import calendar

        months = request.data.get('months')
        new_date_str = request.data.get('new_date')

        if new_date_str:
            from datetime import datetime
            new_date = datetime.strptime(new_date_str, '%Y-%m-%d').date()
        elif months:
            months = int(months)
            base_date = sub.expires_at if sub.expires_at and sub.expires_at >= date.today() else date.today()
            month = base_date.month - 1 + months
            year = base_date.year + month // 12
            month = month % 12 + 1
            day = min(base_date.day, calendar.monthrange(year, month)[1])
            new_date = date(year, month, day)
        else:
            return Response({'error': 'Укажите months или new_date'}, status=status.HTTP_400_BAD_REQUEST)

        sub.expires_at = new_date
        sub.status = True
        sub.save()

        serializer = self.get_serializer(sub)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Returns KPI statistics for ITS and services dashboard.
        """
        from datetime import date, timedelta
        from django.db.models import Sum
        today = date.today()

        all_subs = CompanyService.objects.filter(status=True, company__status=True)
        its_subs = all_subs.filter(service__is_its=True)

        over_month = its_subs.filter(expires_at__gt=today + timedelta(days=30)).count()
        week_month = its_subs.filter(expires_at__gte=today + timedelta(days=8), expires_at__lte=today + timedelta(days=30)).count()
        week = its_subs.filter(expires_at__gte=today + timedelta(days=1), expires_at__lte=today + timedelta(days=7)).count()
        day = its_subs.filter(expires_at=today).count()
        expired = CompanyService.objects.filter(service__is_its=True, company__status=True, expires_at__lt=today).count()

        total_points = 0
        its_companies_count = its_subs.values('company').distinct().count()
        for s in its_subs.select_related('company'):
            if s.pricing_type in [CompanyService.PricingType.PER_RMS, CompanyService.PricingType.PER_FRONT]:
                total_points += s.quantity if (s.quantity and s.quantity > 0) else 1
            elif s.company.node_type == Company.NodeType.CHAIN:
                total_points += max(s.company.branches.filter(status=True).count(), 1)
            else:
                total_points += 1

        total_monthly_sum = None
        user = request.user
        if user and user.is_authenticated and getattr(user, 'role', '') in ['SUPERADMIN', 'MANAGER']:
            total_monthly_sum = float(all_subs.aggregate(s=Sum('total_cost'))['s'] or 0)

        return Response({
            'total_its_companies': its_companies_count,
            'total_its_points': total_points,
            'over_month': over_month,
            'week_month': week_month,
            'week': week,
            'day': day,
            'expired': expired,
            'total_monthly_sum': total_monthly_sum,
        })


class QuickAnydeskHistoryViewSet(viewsets.ModelViewSet):
    """
    API for managing recently entered Quick AnyDesk IDs buffer (max 500 records).
    """
    queryset = QuickAnydeskHistory.objects.all().order_by('-updated_at')
    serializer_class = QuickAnydeskHistorySerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        import re
        from django.db.models import Q
        qs = super().get_queryset()
        if hasattr(self, 'request') and self.request:
            search = self.request.query_params.get('search', '').strip()
            if search:
                KZ_MAP = {
                    '"': '1', '«': '1', '»': '1', '“': '1', '”': '1',
                    'ә': '2', 'Ә': '2', 'і': '3', 'І': '3',
                    'ң': '4', 'Ң': '4', 'ғ': '5', 'Ғ': '5',
                    'ү': '6', 'Ү': '6', 'ұ': '7', 'Ұ': '7',
                    'қ': '8', 'Қ': '8', 'ө': '9', 'Ө': '9',
                    'һ': '0', 'Һ': '0',
                }
                search_converted = ''.join(KZ_MAP.get(c, c) for c in search)
                clean_search = re.sub(r'\s+', '', search_converted)
                qs = qs.filter(
                    Q(anydesk_id__icontains=clean_search) |
                    Q(anydesk_id__icontains=search) |
                    Q(company_name__icontains=search) |
                    Q(company_name__icontains=search_converted)
                )
        return qs

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        limit = request.query_params.get('limit')
        if limit and limit.isdigit():
            queryset = queryset[:int(limit)]
        else:
            queryset = queryset[:500]
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        raw_id = request.data.get('anydesk_id', '')
        company_name = request.data.get('company_name', '')
        obj = QuickAnydeskHistory.record_usage(raw_id, company_name)
        if not obj:
            return Response({'detail': 'Некорректный AnyDesk ID'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(obj)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

