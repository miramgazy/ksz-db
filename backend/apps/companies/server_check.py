"""
Threaded iiko Server availability checker and built-in daily scheduler (06:00 / 13:00 Asia/Almaty).
Uses only Python stdlib (urllib, ssl, socket, concurrent.futures, threading) — zero extra dependencies.
"""
import ipaddress
import logging
import os
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
from urllib.parse import urlparse

from django.db import close_old_connections, connection, transaction
from django.db.models import Q
from django.utils import timezone

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 3
MAX_WORKERS = 10
BATCH_COMMIT_SIZE = 20
STALE_RUN_TIMEOUT_MINUTES = 30

_scheduler_started = False
_scheduler_lock = threading.Lock()


def probe_server_url(raw_server: str, raw_port: str = '443', timeout: int = DEFAULT_TIMEOUT_SECONDS) -> dict:
    """
    Pure network probe of an iiko Server endpoint (https://{host}:{port}/resto).
    Does NOT touch Django ORM — safe to run concurrently inside ThreadPoolExecutor workers.
    """
    server_str = (raw_server or '').strip()
    port = (str(raw_port or '443')).strip() or '443'
    timeout_val = max(1, min(int(timeout or DEFAULT_TIMEOUT_SECONDS), 15))

    if not server_str:
        return {
            'status': 'unknown',
            'available': False,
            'reason': 'Адрес сервера не указан',
            'http_status': None,
            'latency_ms': None,
            'checked_url': '',
            'persist': False,
        }

    preferred_scheme = 'https'
    host = server_str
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
        return {
            'status': 'unknown',
            'available': False,
            'reason': 'Некорректный адрес сервера',
            'http_status': None,
            'latency_ms': None,
            'checked_url': '',
            'persist': False,
        }

    # SSRF guard: block loopback and link-local metadata endpoints
    if host.lower() in ('localhost', 'localhost.localdomain'):
        return {
            'status': 'offline',
            'available': False,
            'reason': 'Проверка локального адреса запрещена',
            'http_status': None,
            'latency_ms': None,
            'checked_url': '',
            'persist': False,
        }

    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_loopback or ip_obj.is_link_local:
            return {
                'status': 'offline',
                'available': False,
                'reason': 'Проверка служебного IP запрещена',
                'http_status': None,
                'latency_ms': None,
                'checked_url': '',
                'persist': False,
            }
    except ValueError:
        pass

    def _do_http(target_url):
        t0 = time.monotonic()
        ctx = ssl._create_unverified_context()
        req = urllib.request.Request(
            target_url,
            method='GET',
            headers={'User-Agent': 'KSZ-DB-ServerCheck/2.0'},
        )
        with urllib.request.urlopen(req, timeout=timeout_val, context=ctx) as resp:
            http_code = resp.getcode()
            resp.read(512)
            latency = int(round((time.monotonic() - t0) * 1000))
            return http_code, latency

    url = f'{preferred_scheme}://{host}:{port}/resto'
    t_start = time.monotonic()
    try:
        http_code, latency_ms = _do_http(url)
        available = 200 <= http_code < 400
        return {
            'status': 'online' if available else 'offline',
            'available': available,
            'reason': f'HTTP {http_code}' if available else f'Сервер вернул код HTTP {http_code}',
            'http_status': http_code,
            'latency_ms': latency_ms,
            'checked_url': url,
            'persist': True,
        }
    except urllib.error.HTTPError as e:
        latency_ms = int(round((time.monotonic() - t_start) * 1000))
        code = e.code
        if code == 401:
            return {
                'status': 'online',
                'available': True,
                'reason': 'HTTP 401 (Сервер отвечает)',
                'http_status': code,
                'latency_ms': latency_ms,
                'checked_url': url,
                'persist': True,
            }
        reason_map = {
            404: 'HTTP 404 (Сервер не найден или остановлен)',
            500: 'HTTP 500 (Внутренняя ошибка сервера)',
            502: 'HTTP 502 (Bad Gateway — сервер не запущен)',
            503: 'HTTP 503 (Сервис недоступен)',
            504: 'HTTP 504 (Таймаут шлюза — сервер не отвечает)',
        }
        return {
            'status': 'offline',
            'available': False,
            'reason': reason_map.get(code, f'HTTP {code}'),
            'http_status': code,
            'latency_ms': latency_ms,
            'checked_url': url,
            'persist': True,
        }
    except urllib.error.URLError as e:
        if preferred_scheme == 'https' and port != '443' and isinstance(e.reason, ssl.SSLError):
            http_url = f'http://{host}:{port}/resto'
            try:
                http_code, latency_ms = _do_http(http_url)
                available = 200 <= http_code < 400
                return {
                    'status': 'online' if available else 'offline',
                    'available': available,
                    'reason': f'HTTP {http_code}' if available else f'Сервер вернул код HTTP {http_code}',
                    'http_status': http_code,
                    'latency_ms': latency_ms,
                    'checked_url': http_url,
                    'persist': True,
                }
            except Exception:
                pass

        latency_ms = int(round((time.monotonic() - t_start) * 1000))
        err_reason = e.reason
        if isinstance(err_reason, socket.gaierror):
            msg = 'Домен не найден (сервер не запущен или удалён)'
        elif isinstance(err_reason, (socket.timeout, TimeoutError)):
            msg = f'Превышено время ожидания ответа ({timeout_val} сек)'
        elif isinstance(err_reason, ConnectionRefusedError):
            msg = 'Соединение отклонено сервером'
        else:
            msg = f'Сервер недоступен ({err_reason})'
        return {
            'status': 'offline',
            'available': False,
            'reason': msg,
            'http_status': None,
            'latency_ms': latency_ms,
            'checked_url': url,
            'persist': True,
        }
    except (socket.timeout, TimeoutError):
        latency_ms = int(round((time.monotonic() - t_start) * 1000))
        return {
            'status': 'offline',
            'available': False,
            'reason': f'Превышено время ожидания ответа ({timeout_val} сек)',
            'http_status': None,
            'latency_ms': latency_ms,
            'checked_url': url,
            'persist': True,
        }
    except Exception as e:
        latency_ms = int(round((time.monotonic() - t_start) * 1000))
        return {
            'status': 'offline',
            'available': False,
            'reason': f'Ошибка подключения: {e}',
            'http_status': None,
            'latency_ms': latency_ms,
            'checked_url': url,
            'persist': True,
        }


def probe_and_save_company(company, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> dict:
    """Probes a single company's server and saves status in DB without modifying updated_at/updated_by."""
    from .models import Company

    result = probe_server_url(company.server_name, company.port_number, timeout=timeout)
    checked_at = timezone.now()
    if result.get('persist') and result['status'] in ('online', 'offline'):
        Company.objects.filter(pk=company.pk).update(
            server_status=result['status'],
            server_status_reason=(result['reason'] or '')[:255],
            server_latency_ms=result['latency_ms'],
            server_checked_at=checked_at,
        )
    return {
        'status': result['status'],
        'available': result['available'],
        'reason': result['reason'],
        'http_status': result['http_status'],
        'latency_ms': result['latency_ms'],
        'checked_at': checked_at.isoformat() if result.get('persist') else None,
        'checked_url': result['checked_url'],
        'cached': False,
    }


def filter_companies_for_server_check(
    departments=None,
    statuses=None,
    license_statuses=None,
    iiko_versions=None,
):
    """
    Returns Company queryset matching ServerCheckConfig filter criteria.
    Only includes iiko companies with a non-empty server_name.
    Empty filter list [] means "All values selected".
    """
    from .models import Company
    from .license_parser import is_license_active

    qs = (
        Company.objects.exclude(software_type=Company.SoftwareType.ROSTA)
        .exclude(server_name__isnull=True)
        .exclude(server_name='')
    )

    dept_list = [str(d).strip() for d in (departments or []) if str(d).strip()]
    if dept_list:
        qs = qs.filter(department__in=dept_list)

    status_set = {str(s).strip().lower() for s in (statuses or []) if str(s).strip()}
    if status_set == {'active'}:
        qs = qs.filter(status=True)
    elif status_set == {'inactive'}:
        qs = qs.filter(status=False)

    ver_list = [str(v).strip() for v in (iiko_versions or []) if str(v).strip()]
    if ver_list:
        ver_q = Q(iiko_version__in=ver_list)
        for v in ver_list:
            parts = v.split('.')
            if len(parts) == 3:
                ver_q |= Q(iiko_version__startswith=f'{v}.')
        qs = qs.filter(ver_q)

    lic_set = {str(s).strip().lower() for s in (license_statuses or []) if str(s).strip()}
    if 'none' in lic_set:
        lic_set.add('not_requested')
    all_lic = {'active', 'error', 'expired', 'not_requested'}
    if lic_set and not all_lic.issubset(lic_set):
        matched_ids = []
        candidates = qs.values_list('id', 'server_name', 'last_license_error', 'license_data', 'license_updated_at')
        for cid, srv, err, lic, updated_at in candidates:
            if not (srv or '').strip():
                continue
            if err:
                c_status = 'error'
            elif not lic or not isinstance(lic, dict) or (
                not lic.get('success') and not lic.get('modules') and not lic.get('expiration') and not updated_at
            ):
                c_status = 'not_requested'
            elif is_license_active(lic):
                c_status = 'active'
            else:
                c_status = 'expired'
            if c_status in lic_set:
                matched_ids.append(cid)
        return Company.objects.filter(id__in=matched_ids)

    # Filter out whitespace-only server_name safely across DB engines
    valid_ids = [cid for cid, srv in qs.values_list('id', 'server_name') if (srv or '').strip()]
    return Company.objects.filter(id__in=valid_ids)


def _execute_batch_worker(targets: list[tuple[int, str, str]], timeout_seconds: int):
    """
    Runs HTTP probes in a ThreadPoolExecutor (no DB connections in worker threads)
    and flushes results in batches of BATCH_COMMIT_SIZE using the coordinator thread.
    """
    from .models import Company, ServerCheckConfig

    close_old_connections()
    checked = 0
    online = 0
    offline = 0
    pending_updates = []

    def _flush_batch():
        nonlocal pending_updates
        if pending_updates:
            Company.objects.bulk_update(
                pending_updates,
                ['server_status', 'server_status_reason', 'server_latency_ms', 'server_checked_at'],
            )
            pending_updates = []
        ServerCheckConfig.objects.filter(pk=1).update(
            checked_count=checked,
            online_count=online,
            offline_count=offline,
        )

    try:
        if targets:
            worker_count = min(MAX_WORKERS, max(1, len(targets)))
            with ThreadPoolExecutor(max_workers=worker_count, thread_name_prefix='srv-check') as pool:
                future_map = {
                    pool.submit(probe_server_url, srv, port, timeout_seconds): cid
                    for cid, srv, port in targets
                }
                for future in as_completed(future_map):
                    cid = future_map[future]
                    try:
                        res = future.result()
                    except Exception as exc:
                        res = {
                            'status': 'offline',
                            'available': False,
                            'reason': f'Ошибка потока проверки: {exc}',
                            'latency_ms': None,
                            'persist': True,
                        }

                    checked += 1
                    if res.get('persist') and res['status'] in ('online', 'offline'):
                        if res['status'] == 'online':
                            online += 1
                        else:
                            offline += 1
                        pending_updates.append(
                            Company(
                                id=cid,
                                server_status=res['status'],
                                server_status_reason=(res.get('reason') or '')[:255],
                                server_latency_ms=res.get('latency_ms'),
                                server_checked_at=timezone.now(),
                            )
                        )

                    if len(pending_updates) >= BATCH_COMMIT_SIZE or checked % BATCH_COMMIT_SIZE == 0:
                        _flush_batch()

        _flush_batch()
    except Exception:
        logger.exception('Unexpected error during batch server check')
    finally:
        try:
            ServerCheckConfig.objects.filter(pk=1).update(
                is_running=False,
                last_run_finished_at=timezone.now(),
                checked_count=checked,
                online_count=online,
                offline_count=offline,
            )
        except Exception:
            logger.exception('Failed to finalize ServerCheckConfig state')
        connection.close()


def start_batch_server_check(trigger: str = 'manual', slot_key: str = '', blocking: bool = False) -> dict:
    """
    Atomically acquires the singleton batch run lock and starts checking matching companies.
    Returns dict with {'started': bool, 'reason': str, 'total_targets': int}.
    """
    from .models import ServerCheckConfig

    # Ensure singleton row exists before select_for_update
    ServerCheckConfig.get_solo()

    with transaction.atomic():
        cfg = ServerCheckConfig.objects.select_for_update().get(pk=1)
        now = timezone.now()

        # Recover from stale lock if container restarted mid-run
        if cfg.is_running and cfg.last_run_started_at:
            if (now - cfg.last_run_started_at) > timedelta(minutes=STALE_RUN_TIMEOUT_MINUTES):
                cfg.is_running = False

        if trigger == 'scheduled':
            if not cfg.schedule_enabled:
                return {'started': False, 'reason': 'schedule_disabled', 'total_targets': 0}
            if slot_key and cfg.last_scheduled_slot == slot_key:
                return {'started': False, 'reason': 'already_executed_for_slot', 'total_targets': 0}

        if cfg.is_running:
            return {'started': False, 'reason': 'already_running', 'total_targets': cfg.total_targets}

        qs = filter_companies_for_server_check(
            departments=cfg.departments,
            statuses=cfg.statuses,
            license_statuses=cfg.license_statuses,
            iiko_versions=cfg.iiko_versions,
        )
        targets = list(qs.values_list('id', 'server_name', 'port_number'))
        timeout_seconds = cfg.timeout_seconds or DEFAULT_TIMEOUT_SECONDS

        cfg.is_running = True
        cfg.last_run_started_at = now
        cfg.last_run_finished_at = None
        cfg.last_run_trigger = trigger
        if slot_key:
            cfg.last_scheduled_slot = slot_key
        cfg.total_targets = len(targets)
        cfg.checked_count = 0
        cfg.online_count = 0
        cfg.offline_count = 0
        cfg.save(update_fields=[
            'is_running', 'last_run_started_at', 'last_run_finished_at',
            'last_run_trigger', 'last_scheduled_slot', 'total_targets',
            'checked_count', 'online_count', 'offline_count',
        ])

    if blocking:
        _execute_batch_worker(targets, timeout_seconds)
    else:
        t = threading.Thread(
            target=_execute_batch_worker,
            args=(targets, timeout_seconds),
            name='ksz-batch-server-check',
            daemon=True,
        )
        t.start()

    return {'started': True, 'reason': 'ok', 'total_targets': len(targets)}


def _scheduler_loop():
    """
    Background daemon loop checking every 30s whether current local time (Asia/Almaty)
    matches one of the configured schedule_times (default: 06:00, 13:00).
    Uses atomic DB slot tracking to prevent duplicate runs across multiple workers.
    """
    from .models import ServerCheckConfig

    # Initial delay to let Django finish startup cleanly
    time.sleep(10)
    logger.info('KSZ-DB server check scheduler thread started (06:00 / 13:00 Asia/Almaty)')

    while True:
        try:
            close_old_connections()
            cfg = ServerCheckConfig.get_solo()
            if cfg.schedule_enabled:
                now_local = timezone.localtime(timezone.now())
                times = cfg.schedule_times or ['06:00', '13:00']
                today_str = now_local.strftime('%Y-%m-%d')
                now_minutes = now_local.hour * 60 + now_local.minute

                for t_str in times:
                    try:
                        hh, mm = map(int, str(t_str).strip().split(':', 1))
                    except Exception:
                        continue
                    slot_minutes = hh * 60 + mm
                    # 2-minute trigger window so a 30s sleep never misses the slot
                    if 0 <= (now_minutes - slot_minutes) <= 1:
                        slot_key = f'{today_str} {hh:02d}:{mm:02d}'
                        if cfg.last_scheduled_slot != slot_key and not cfg.is_running:
                            res = start_batch_server_check(trigger='scheduled', slot_key=slot_key)
                            if res.get('started'):
                                logger.info(
                                    'Scheduled server check triggered for slot %s (%d targets)',
                                    slot_key,
                                    res.get('total_targets', 0),
                                )
        except Exception:
            logger.exception('Error in server check scheduler loop')
        finally:
            connection.close()

        time.sleep(30)


def should_start_scheduler() -> bool:
    """Returns True only in an actual web server process (gunicorn / runserver child), not in management commands."""
    if os.environ.get('DISABLE_SERVER_CHECK_SCHEDULER', '').lower() in ('1', 'true', 'yes'):
        return False

    argv = [a.lower() for a in sys.argv]
    if any(cmd in argv for cmd in (
        'migrate', 'makemigrations', 'collectstatic', 'shell', 'dbshell',
        'test', 'check', 'init_superadmin', 'wait_for_db', 'import_access_data',
        'split_company_bin', 'run_server_checks',
    )):
        return False

    # Under Django runserver autoreloader, only start in the actual child process (RUN_MAIN='true')
    if 'runserver' in argv:
        return os.environ.get('RUN_MAIN') == 'true' or '--noreload' in argv

    # Under gunicorn / uwsgi / ASGI server
    return True


def start_scheduler_if_needed():
    global _scheduler_started
    if not should_start_scheduler():
        return
    with _scheduler_lock:
        if _scheduler_started:
            return
        _scheduler_started = True
        t = threading.Thread(
            target=_scheduler_loop,
            name='ksz-server-check-scheduler',
            daemon=True,
        )
        t.start()
