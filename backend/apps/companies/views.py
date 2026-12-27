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
    page_size = 50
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
        'crm_id', 'uid', 'pp_id', 'server_name', 'city'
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

        # Filter by server_status (online, offline, unchecked)
        server_status_param = self.request.query_params.get('server_status')
        if server_status_param:
            ss_list = [s.strip().lower() for s in server_status_param.split(',') if s.strip()]
            if ss_list:
                ss_q = Q()
                if 'online' in ss_list:
                    ss_q |= Q(server_status='online', server_checked_at__isnull=False)
                if 'offline' in ss_list:
                    ss_q |= Q(server_status='offline', server_checked_at__isnull=False)
                if 'unchecked' in ss_list:
                    ss_q |= Q(server_status='') | Q(server_status__isnull=True) | Q(server_checked_at__isnull=True)
                if ss_q:
                    qs = qs.filter(ss_q)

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

    def _build_chain_summary(self, chain_id):
        from django.db.models import Q
        from .license_parser import extract_front_count

        try:
            chain_pk = int(chain_id)
        except (TypeError, ValueError):
            return None

        rows = list(
            Company.objects.filter(Q(id=chain_pk) | Q(parent_chain_id=chain_pk)).values(
                'id',
                'status',
                'node_type',
                'software_type',
                'server_status',
                'server_checked_at',
                'license_data',
            )
        )
        total = len(rows)
        active = sum(1 for r in rows if r['status'])
        inactive = total - active
        online_servers = sum(
            1 for r in rows
            if r.get('server_checked_at') is not None and (r.get('server_status') or '').lower() == 'online'
        )
        offline_servers = sum(
            1 for r in rows
            if r.get('server_checked_at') is not None and (r.get('server_status') or '').lower() == 'offline'
        )
        fronts_active = 0
        fronts_total = 0
        for r in rows:
            if r.get('software_type') == Company.SoftwareType.IIKO:
                cnt = extract_front_count(r.get('license_data'))
                fronts_total += cnt
                if r['status']:
                    fronts_active += cnt

        return {
            'total': total,
            'active': active,
            'inactive': inactive,
            'online_servers': online_servers,
            'offline_servers': offline_servers,
            'fronts_active': fronts_active,
            'fronts_total': fronts_total,
        }

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        chain_id = request.query_params.get('chain_id')
        if chain_id and isinstance(response.data, dict):
            summary = self._build_chain_summary(chain_id)
            if summary is not None:
                response.data['chain_summary'] = summary
        return response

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
        Probes the company's iiko Server URL (https://{server}:{port}/resto) with 3s timeout.
        - Without ?force=1: returns last saved DB status immediately if already checked once;
          probes live only if the server has never been checked yet.
        - With ?force=1: probes live immediately and updates DB.
        """
        from .models import ServerCheckConfig
        from .server_check import probe_and_save_company, DEFAULT_TIMEOUT_SECONDS

        company = self.get_object()
        raw_server = (company.server_name or '').strip()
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

        if not force and company.server_checked_at and company.server_status in ('online', 'offline'):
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

        cfg = ServerCheckConfig.get_solo()
        timeout = cfg.timeout_seconds or DEFAULT_TIMEOUT_SECONDS
        result = probe_and_save_company(company, timeout=timeout)
        return Response(result)

    @action(detail=False, methods=['get', 'patch', 'put'], url_path='server-check-config')
    def server_check_config(self, request):
        """
        GET: returns singleton ServerCheckConfig + matching_count + live run progress.
        PATCH/PUT (MANAGER & SUPERADMIN only): updates filter parameters & schedule_enabled.
        """
        from .models import ServerCheckConfig
        from .serializers import ServerCheckConfigSerializer

        cfg = ServerCheckConfig.get_solo()
        if request.method == 'GET':
            return Response(ServerCheckConfigSerializer(cfg).data)

        if getattr(request.user, 'role', '') not in ('SUPERADMIN', 'MANAGER'):
            return Response(
                {'detail': 'Изменение настроек проверки серверов доступно только менеджеру и администратору.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = ServerCheckConfigSerializer(cfg, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='server-check-config/preview-count')
    def server_check_preview_count(self, request):
        """Returns live count of companies matching unsaved filter selections in the settings modal."""
        from .server_check import filter_companies_for_server_check

        count = filter_companies_for_server_check(
            departments=request.data.get('departments', []),
            statuses=request.data.get('statuses', []),
            license_statuses=request.data.get('license_statuses', []),
            iiko_versions=request.data.get('iiko_versions', []),
        ).count()
        return Response({'matching_count': count})

    @action(detail=False, methods=['post'], url_path='server-check-config/run-now')
    def server_check_run_now(self, request):
        """Manually starts a background threaded batch server check using saved ServerCheckConfig."""
        from .models import ServerCheckConfig
        from .serializers import ServerCheckConfigSerializer
        from .server_check import start_batch_server_check

        if getattr(request.user, 'role', '') not in ('SUPERADMIN', 'MANAGER'):
            return Response(
                {'detail': 'Запуск массовой проверки серверов доступен только менеджеру и администратору.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        res = start_batch_server_check(trigger='manual')
        cfg = ServerCheckConfig.get_solo()
        data = ServerCheckConfigSerializer(cfg).data
        data['started'] = res.get('started', False)
        data['start_reason'] = res.get('reason', '')
        return Response(data)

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

        # Update company attributes (CRM ID, UID) from parsed license when valid values are present
        parsed_crm = str(parsed.get('crm_id') or '').strip()
        if parsed_crm and parsed_crm not in ('-', '—', '0') and (company.crm_id or '').strip() != parsed_crm:
            company.crm_id = parsed_crm
            if 'crm_id' not in update_fields:
                update_fields.append('crm_id')

        parsed_uid = str(parsed.get('uid') or '').strip()
        if parsed_uid and parsed_uid not in ('-', '—', '0') and (company.uid or '').strip() != parsed_uid:
            company.uid = parsed_uid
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
        Синхронизирует версию iiko (с таблицей дистрибутивов IikoDistribution),
        а также UID и CRM ID заведения из сохранённых данных лицензии.
        """
        company = self.get_object()
        lic_data = company.license_data if isinstance(company.license_data, dict) else {}

        raw_version = request.data.get('iiko_version') or lic_data.get('iiko_version') or company.iiko_version
        raw_uid = request.data.get('uid') if request.data.get('uid') else lic_data.get('uid')
        raw_crm_id = request.data.get('crm_id') if request.data.get('crm_id') else lic_data.get('crm_id')

        parsed_version = str(raw_version or '').strip()
        parsed_uid = str(raw_uid or '').strip()
        parsed_crm_id = str(raw_crm_id or '').strip()

        if parsed_uid in ('-', '—', '0'):
            parsed_uid = ''
        if parsed_crm_id in ('-', '—', '0'):
            parsed_crm_id = ''

        if not parsed_version and not parsed_uid and not parsed_crm_id:
            return Response({
                'success': False,
                'error': 'В данных лицензии отсутствуют версия iiko, UID и CRM ID для синхронизации'
            }, status=status.HTTP_400_BAD_REQUEST)

        update_fields = []
        updated_labels = []
        is_new_version = False

        if parsed_version:
            synced_ver, is_new_version = sync_iiko_version_with_distributions(
                parsed_version, company.node_type
            )
            if (company.iiko_version or '').strip() != synced_ver:
                company.iiko_version = synced_ver
                update_fields.append('iiko_version')
                updated_labels.append(f'Версия ({synced_ver})')

        if parsed_crm_id and (company.crm_id or '').strip() != parsed_crm_id:
            company.crm_id = parsed_crm_id
            update_fields.append('crm_id')
            updated_labels.append(f'CRM ID ({parsed_crm_id})')

        if parsed_uid and (company.uid or '').strip() != parsed_uid:
            company.uid = parsed_uid
            update_fields.append('uid')
            updated_labels.append(f'UID ({parsed_uid})')

        if update_fields:
            company.save(update_fields=update_fields)

        dist_link = get_distribution_link(company.iiko_version, company.node_type) if company.iiko_version else None
        serializer = CompanyDetailSerializer(company)

        if is_new_version:
            other_updates = [lbl for lbl in updated_labels if not lbl.startswith('Версия')]
            extra = f" • Также обновлено: {', '.join(other_updates)}" if other_updates else ''
            msg = f"Версия iiko новая ({company.iiko_version}) — добавлена в справочник дистрибутивов, необходимо заполнить поле со ссылкой!{extra}"
        elif updated_labels:
            msg = f"Обновлено в базе: {', '.join(updated_labels)}"
        else:
            msg = "Данные актуальны — версия iiko, CRM ID и UID уже синхронизированы"

        return Response({
            'success': True,
            'iiko_version': company.iiko_version,
            'crm_id': company.crm_id,
            'uid': company.uid,
            'updated_fields': update_fields,
            'is_new_version': is_new_version,
            'distribution_link': dist_link,
            'company': serializer.data,
            'message': msg,
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='dashboard', permission_classes=[permissions.IsAuthenticated])
    def dashboard(self, request):
        """
        Aggregated analytics for the Dashboard page:
        - Block 1: Establishments overview (active/inactive, RMS/Chain, by department, fronts) with iiko/Rosta switch
        - Block 2: Monthly comparative analysis (connections by launch_date, deactivations by deactivation_date, fronts)
        - Block 3: ITS & additional services summary
        - Block 4: WebKassa summary
        """
        from datetime import date, timedelta
        from collections import defaultdict
        from django.db.models import Sum, Q
        from .license_parser import extract_front_count
        from apps.webkassa.models import WebkassaCashRegister

        today = date.today()
        ru_month_short = ['', 'Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек']

        software_type = (request.query_params.get('software_type') or 'IIKO').strip().upper()
        if software_type not in (Company.SoftwareType.IIKO, Company.SoftwareType.ROSTA):
            software_type = Company.SoftwareType.IIKO

        period = (request.query_params.get('period') or '12m').strip().lower()
        dept_filter = (request.query_params.get('department') or '').strip()
        if dept_filter.lower() == 'all':
            dept_filter = ''

        node_filter = (request.query_params.get('node_type') or 'ALL').strip().upper()
        if node_filter not in ('ALL', Company.NodeType.RMS, Company.NodeType.CHAIN):
            node_filter = 'ALL'
        if software_type == Company.SoftwareType.ROSTA:
            node_filter = 'ALL'

        all_companies = list(
            Company.objects.values(
                'id', 'software_type', 'node_type', 'status',
                'department', 'licence_type', 'launch_date', 'deactivation_date',
                'license_data', 'server_status', 'server_checked_at'
            )
        )

        # Systems summary (always returned for both iiko and Rosta toggle badges)
        sys_summary = {
            'iiko': {'total': 0, 'active': 0, 'inactive': 0},
            'rosta': {'total': 0, 'active': 0, 'inactive': 0},
        }
        for c in all_companies:
            key = 'rosta' if c['software_type'] == Company.SoftwareType.ROSTA else 'iiko'
            sys_summary[key]['total'] += 1
            if c['status']:
                sys_summary[key]['active'] += 1
            else:
                sys_summary[key]['inactive'] += 1

        # Filter companies by selected software_type
        scoped = [c for c in all_companies if c['software_type'] == software_type]

        # Precompute front counts for scoped companies (relevant for iiko)
        fronts_by_id = {}
        if software_type == Company.SoftwareType.IIKO:
            for c in scoped:
                fronts_by_id[c['id']] = extract_front_count(c.get('license_data'))
        else:
            for c in scoped:
                fronts_by_id[c['id']] = 0

        # Block 1: Overview
        total_cnt = len(scoped)
        active_cnt = sum(1 for c in scoped if c['status'])
        inactive_cnt = total_cnt - active_cnt
        active_pct = round((active_cnt / total_cnt) * 100, 1) if total_cnt else 0.0

        rms_total = sum(1 for c in scoped if c['node_type'] == Company.NodeType.RMS)
        rms_active = sum(1 for c in scoped if c['node_type'] == Company.NodeType.RMS and c['status'])
        chain_total = sum(1 for c in scoped if c['node_type'] == Company.NodeType.CHAIN)
        chain_active = sum(1 for c in scoped if c['node_type'] == Company.NodeType.CHAIN and c['status'])

        fronts_active = sum(fronts_by_id[c['id']] for c in scoped if c['status'])
        fronts_all = sum(fronts_by_id[c['id']] for c in scoped)
        companies_with_fronts = sum(1 for c in scoped if c['status'] and fronts_by_id[c['id']] > 0)
        overview_without_launch = sum(1 for c in scoped if not c['launch_date'])

        servers_online = sum(
            1 for c in scoped
            if c['status'] and c.get('server_checked_at') is not None and (c.get('server_status') or '').lower() == 'online'
        )
        servers_offline = sum(
            1 for c in scoped
            if c['status'] and c.get('server_checked_at') is not None and (c.get('server_status') or '').lower() == 'offline'
        )
        servers_unchecked = max(active_cnt - servers_online - servers_offline, 0)

        # Department breakdown
        dept_map = {}
        for d_name in Department.objects.values_list('name', flat=True):
            if d_name:
                dept_map[d_name] = {
                    'name': d_name,
                    'total': 0,
                    'active': 0,
                    'inactive': 0,
                    'rms_total': 0,
                    'rms_active': 0,
                    'chain_total': 0,
                    'chain_active': 0,
                    'fronts_active': 0,
                    'servers_online': 0,
                    'servers_offline': 0,
                    'servers_unchecked': 0,
                }

        for c in scoped:
            d_name = (c['department'] or '').strip() or 'Без департамента'
            if d_name not in dept_map:
                dept_map[d_name] = {
                    'name': d_name,
                    'total': 0,
                    'active': 0,
                    'inactive': 0,
                    'rms_total': 0,
                    'rms_active': 0,
                    'chain_total': 0,
                    'chain_active': 0,
                    'fronts_active': 0,
                    'servers_online': 0,
                    'servers_offline': 0,
                    'servers_unchecked': 0,
                }
            entry = dept_map[d_name]
            entry['total'] += 1
            if c['status']:
                entry['active'] += 1
                entry['fronts_active'] += fronts_by_id[c['id']]
                srv_status = (c.get('server_status') or '').lower()
                if c.get('server_checked_at') is not None and srv_status == 'online':
                    entry['servers_online'] += 1
                elif c.get('server_checked_at') is not None and srv_status == 'offline':
                    entry['servers_offline'] += 1
                else:
                    entry['servers_unchecked'] += 1
            else:
                entry['inactive'] += 1
            if c['node_type'] == Company.NodeType.CHAIN:
                entry['chain_total'] += 1
                if c['status']:
                    entry['chain_active'] += 1
            else:
                entry['rms_total'] += 1
                if c['status']:
                    entry['rms_active'] += 1

        by_department = sorted(
            [v for v in dept_map.values() if v['total'] > 0 or v['name'] != 'Без департамента'],
            key=lambda x: (-x['active'], -x['total'], x['name'])
        )

        # Licence type breakdown (overall + per department for instant dropdown filtering)
        licence_map = {}
        licence_by_dept_raw = defaultdict(dict)
        for c in scoped:
            lt_name = (c.get('licence_type') or '').strip() or 'Не указана'
            d_name = (c['department'] or '').strip() or 'Без департамента'

            if lt_name not in licence_map:
                licence_map[lt_name] = {'name': lt_name, 'total': 0, 'active': 0, 'inactive': 0}
            licence_map[lt_name]['total'] += 1
            if c['status']:
                licence_map[lt_name]['active'] += 1
            else:
                licence_map[lt_name]['inactive'] += 1

            dept_lt_map = licence_by_dept_raw[d_name]
            if lt_name not in dept_lt_map:
                dept_lt_map[lt_name] = {'name': lt_name, 'total': 0, 'active': 0, 'inactive': 0}
            dept_lt_map[lt_name]['total'] += 1
            if c['status']:
                dept_lt_map[lt_name]['active'] += 1
            else:
                dept_lt_map[lt_name]['inactive'] += 1

        def sort_licence_list(items):
            return sorted(
                items,
                key=lambda x: (x['name'] == 'Не указана', -x['active'], -x['total'], x['name'])
            )

        by_licence_type = sort_licence_list(licence_map.values())
        by_licence_type_by_department = {
            d['name']: sort_licence_list(licence_by_dept_raw.get(d['name'], {}).values())
            for d in by_department
        }

        # Block 2: Monthly comparative analysis
        available_years_set = {today.year}
        for c in scoped:
            if c['launch_date']:
                available_years_set.add(c['launch_date'].year)
            if not c['status'] and c['deactivation_date']:
                available_years_set.add(c['deactivation_date'].year)
        available_years = sorted(available_years_set, reverse=True)

        # Build list of (year, month) buckets for the selected period
        month_keys = []
        if period.isdigit() and len(period) == 4:
            yr = int(period)
            for m in range(1, 13):
                month_keys.append((yr, m))
        else:
            count_months = 6 if period == '6m' else 12
            period = '6m' if count_months == 6 else '12m'
            y, m = today.year, today.month
            for _ in range(count_months):
                month_keys.append((y, m))
                m -= 1
                if m == 0:
                    m = 12
                    y -= 1
            month_keys.reverse()

        month_buckets = {}
        ordered_months = []
        for y, m in month_keys:
            key = f"{y:04d}-{m:02d}"
            label = f"{ru_month_short[m]} {str(y)[2:]}"
            bucket = {
                'key': key,
                'label': label,
                'year': y,
                'month': m,
                'connected_total': 0,
                'connected_rms': 0,
                'connected_chain': 0,
                'deactivated_total': 0,
                'deactivated_rms': 0,
                'deactivated_chain': 0,
                'net_change': 0,
                'fronts_count': 0,
            }
            month_buckets[key] = bucket
            ordered_months.append(bucket)

        monthly_scoped = scoped
        if dept_filter:
            monthly_scoped = [
                c for c in monthly_scoped
                if ((c['department'] or '').strip() or 'Без департамента') == dept_filter
            ]
        if node_filter in (Company.NodeType.RMS, Company.NodeType.CHAIN):
            monthly_scoped = [c for c in monthly_scoped if c['node_type'] == node_filter]

        monthly_without_launch = sum(1 for c in monthly_scoped if not c['launch_date'])

        for c in monthly_scoped:
            is_chain_node = c['node_type'] == Company.NodeType.CHAIN
            if c['launch_date']:
                lkey = f"{c['launch_date'].year:04d}-{c['launch_date'].month:02d}"
                if lkey in month_buckets:
                    b = month_buckets[lkey]
                    b['connected_total'] += 1
                    if is_chain_node:
                        b['connected_chain'] += 1
                    else:
                        b['connected_rms'] += 1
                    b['fronts_count'] += fronts_by_id[c['id']]

            if not c['status'] and c['deactivation_date']:
                dkey = f"{c['deactivation_date'].year:04d}-{c['deactivation_date'].month:02d}"
                if dkey in month_buckets:
                    b = month_buckets[dkey]
                    b['deactivated_total'] += 1
                    if is_chain_node:
                        b['deactivated_chain'] += 1
                    else:
                        b['deactivated_rms'] += 1

        totals = {
            'connected_total': 0,
            'connected_rms': 0,
            'connected_chain': 0,
            'deactivated_total': 0,
            'deactivated_rms': 0,
            'deactivated_chain': 0,
            'net_change': 0,
            'fronts_count': 0,
        }
        for b in ordered_months:
            b['net_change'] = b['connected_total'] - b['deactivated_total']
            totals['connected_total'] += b['connected_total']
            totals['connected_rms'] += b['connected_rms']
            totals['connected_chain'] += b['connected_chain']
            totals['deactivated_total'] += b['deactivated_total']
            totals['deactivated_rms'] += b['deactivated_rms']
            totals['deactivated_chain'] += b['deactivated_chain']
            totals['net_change'] += b['net_change']
            totals['fronts_count'] += b['fronts_count']

        # Block 3: ITS & Additional Services
        can_see_money = bool(
            request.user
            and request.user.is_authenticated
            and getattr(request.user, 'role', '') in ('SUPERADMIN', 'MANAGER')
        )

        all_active_subs = CompanyService.objects.filter(status=True, company__status=True).select_related('company', 'service')
        its_subs = all_active_subs.filter(service__is_its=True)
        extra_subs = all_active_subs.filter(service__is_its=False)

        its_over_month = its_subs.filter(expires_at__gt=today + timedelta(days=30)).count()
        its_week_month = its_subs.filter(expires_at__gte=today + timedelta(days=8), expires_at__lte=today + timedelta(days=30)).count()
        its_week = its_subs.filter(expires_at__gte=today + timedelta(days=1), expires_at__lte=today + timedelta(days=7)).count()
        its_day = its_subs.filter(expires_at=today).count()
        its_expired = CompanyService.objects.filter(service__is_its=True, company__status=True, expires_at__lt=today).count()

        its_total_points = 0
        its_companies_count = its_subs.values('company_id').distinct().count()
        for s in its_subs:
            if s.pricing_type in (CompanyService.PricingType.PER_RMS, CompanyService.PricingType.PER_FRONT):
                its_total_points += s.quantity if (s.quantity and s.quantity > 0) else 1
            elif s.company.node_type == Company.NodeType.CHAIN:
                its_total_points += max(s.company.branches.filter(status=True).count(), 1)
            else:
                its_total_points += 1

        extra_by_service_map = defaultdict(lambda: {'count': 0, 'total_cost': 0.0})
        extra_company_ids = set()
        for s in extra_subs:
            s_name = (s.service_name or (s.service.name if s.service else '') or 'Услуга').strip()
            extra_by_service_map[s_name]['count'] += 1
            extra_by_service_map[s_name]['total_cost'] += float(s.total_cost or 0)
            extra_company_ids.add(s.company_id)

        extra_by_service = sorted(
            [
                {
                    'name': name,
                    'count': info['count'],
                    'total_cost': round(info['total_cost'], 2) if can_see_money else None,
                }
                for name, info in extra_by_service_map.items()
            ],
            key=lambda x: (-x['count'], x['name'])
        )

        total_monthly_sum = float(all_active_subs.aggregate(s=Sum('total_cost'))['s'] or 0) if can_see_money else None
        its_monthly_sum = float(its_subs.aggregate(s=Sum('total_cost'))['s'] or 0) if can_see_money else None
        extra_monthly_sum = float(extra_subs.aggregate(s=Sum('total_cost'))['s'] or 0) if can_see_money else None

        # Block 4: WebKassa
        wk_qs = WebkassaCashRegister.objects.all()
        wk_total = wk_qs.count()
        wk_active = wk_qs.filter(is_active=True).count()
        wk_inactive = wk_total - wk_active
        wk_unmatched = wk_qs.filter(company__isnull=True).count()
        wk_matched = wk_total - wk_unmatched

        def wk_bucket(q_filter):
            sub = wk_qs.filter(q_filter)
            return {
                'count': sub.count(),
                'companies_count': sub.exclude(company__isnull=True).values('company_id').distinct().count(),
            }

        wk_expired = wk_bucket(Q(expires_at__lt=today))
        wk_days_1_7 = wk_bucket(Q(expires_at__gte=today, expires_at__lte=today + timedelta(days=7)))
        wk_days_8_30 = wk_bucket(Q(expires_at__gte=today + timedelta(days=8), expires_at__lte=today + timedelta(days=30)))
        wk_over_30 = wk_bucket(Q(expires_at__gt=today + timedelta(days=30)))
        wk_no_date = wk_qs.filter(expires_at__isnull=True).count()

        cto_map = defaultdict(lambda: {'total': 0, 'active': 0, 'expired': 0})
        for cto_name, is_act, exp in wk_qs.values_list('cto', 'is_active', 'expires_at'):
            label = (cto_name or '').strip() or 'Без ЦТО'
            cto_map[label]['total'] += 1
            if is_act:
                cto_map[label]['active'] += 1
            if exp and exp < today:
                cto_map[label]['expired'] += 1

        wk_by_cto = sorted(
            [{'name': k, **v} for k, v in cto_map.items()],
            key=lambda x: (-x['total'], x['name'])
        )

        return Response({
            'systems_summary': sys_summary,
            'overview': {
                'software_type': software_type,
                'total': total_cnt,
                'active': active_cnt,
                'inactive': inactive_cnt,
                'active_percent': active_pct,
                'rms': {
                    'total': rms_total,
                    'active': rms_active,
                    'inactive': rms_total - rms_active,
                },
                'chain': {
                    'total': chain_total,
                    'active': chain_active,
                    'inactive': chain_total - chain_active,
                },
                'fronts': {
                    'total_active': fronts_active,
                    'total_all': fronts_all,
                    'companies_with_fronts': companies_with_fronts,
                },
                'servers': {
                    'online': servers_online,
                    'offline': servers_offline,
                    'unchecked': servers_unchecked,
                },
                'without_launch_date': overview_without_launch,
                'by_department': by_department,
                'by_licence_type': by_licence_type,
                'by_licence_type_by_department': by_licence_type_by_department,
            },
            'monthly_analysis': {
                'period': period,
                'department': dept_filter or 'all',
                'node_type': node_filter,
                'available_years': available_years,
                'departments_list': [d['name'] for d in by_department],
                'without_launch_date': monthly_without_launch,
                'months': ordered_months,
                'totals': totals,
            },
            'its_services': {
                'total_its_companies': its_companies_count,
                'total_its_points': its_total_points,
                'over_month': its_over_month,
                'week_month': its_week_month,
                'week': its_week,
                'day': its_day,
                'expired': its_expired,
                'total_monthly_sum': total_monthly_sum,
                'its_monthly_sum': its_monthly_sum,
                'extra_subscriptions_count': extra_subs.count(),
                'extra_companies_count': len(extra_company_ids),
                'extra_monthly_sum': extra_monthly_sum,
                'extra_by_service': extra_by_service,
            },
            'webkassa': {
                'total': wk_total,
                'active': wk_active,
                'inactive': wk_inactive,
                'matched': wk_matched,
                'unmatched': wk_unmatched,
                'expired': wk_expired,
                'days_1_7': wk_days_1_7,
                'days_8_30': wk_days_8_30,
                'over_30': wk_over_30,
                'no_date': wk_no_date,
                'by_cto': wk_by_cto,
            },
        })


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

    @action(detail=False, methods=['get'], url_path='duplicates', permission_classes=[permissions.IsAuthenticated])
    def duplicates(self, request):
        """
        Returns groups of AnydeskStation records that share the same normalized AnyDesk ID
        (ignoring spaces) so admins/managers can review and remove duplicates.
        """
        import re
        from collections import defaultdict

        groups_map = defaultdict(list)
        stations = AnydeskStation.objects.select_related('company').order_by('id')

        for st in stations:
            raw_id = (st.anydesk_id or '').strip()
            norm_id = re.sub(r'\s+', '', raw_id).lower()
            if not norm_id:
                continue
            groups_map[norm_id].append(st)

        duplicate_groups = []
        total_records = 0
        for norm_id, items in groups_map.items():
            if len(items) < 2:
                continue
            total_records += len(items)
            # Order stations inside group: active companies first, then newest updated_at
            items_sorted = sorted(
                items,
                key=lambda s: (
                    not (s.company.status if s.company else False),
                    -(s.updated_at.timestamp() if s.updated_at else 0),
                    s.id,
                )
            )
            duplicate_groups.append({
                'normalized_id': norm_id,
                'display_id': items_sorted[0].anydesk_id or norm_id,
                'count': len(items_sorted),
                'stations': [
                    {
                        'id': s.id,
                        'anydesk_id': s.anydesk_id,
                        'description': s.description,
                        'any_pass': s.any_pass,
                        'has_password': bool((s.any_pass or '').strip()),
                        'company': s.company_id,
                        'company_place_name': s.company.place_name if s.company else '',
                        'company_city': s.company.city if s.company else '',
                        'company_department': s.company.department if s.company else '',
                        'company_software_type': s.company.software_type if s.company else 'IIKO',
                        'company_status': s.company.status if s.company else False,
                        'created_at': s.created_at,
                        'updated_at': s.updated_at,
                    }
                    for s in items_sorted
                ],
            })

        duplicate_groups.sort(key=lambda g: (-g['count'], g['display_id']))

        return Response({
            'total_groups': len(duplicate_groups),
            'total_records': total_records,
            'groups': duplicate_groups,
        })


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

