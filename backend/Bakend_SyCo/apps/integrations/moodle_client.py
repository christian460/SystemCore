import json
import urllib.error
import urllib.parse
import urllib.request
from decouple import config


def obtener_config_moodle() -> dict:
    """Lee la configuración de Moodle desde entorno sin exponer secretos."""
    base_url = config('MOODLE_BASE_URL', default='').strip().rstrip('/')
    ws_token = config('MOODLE_WS_TOKEN', default='').strip()
    sso_strategy = config('MOODLE_SSO_STRATEGY', default='none').strip()
    return {
        'base_url': base_url,
        'token_configurado': bool(ws_token),
        'configurado': bool(base_url and ws_token),
        'sso_strategy': sso_strategy,
    }


def _llamar_moodle_ws(wsfunction: str, extra_params: dict | None = None) -> tuple[bool, object, str]:
    """Ejecuta una consulta de solo lectura al Web Service REST de Moodle."""
    base_url = config('MOODLE_BASE_URL', default='').strip().rstrip('/')
    ws_token = config('MOODLE_WS_TOKEN', default='').strip()

    if not base_url or not ws_token:
        return False, None, 'Moodle Web Services no está configurado en el servidor.'

    params = {
        'wstoken': ws_token,
        'wsfunction': wsfunction,
        'moodlewsrestformat': 'json',
    }
    if extra_params:
        params.update(extra_params)

    url = f'{base_url}/webservice/rest/server.php?{urllib.parse.urlencode(params)}'
    req = urllib.request.Request(url, method='GET', headers={'Accept': 'application/json'})

    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            payload = json.loads(resp.read().decode('utf-8'))
            if isinstance(payload, dict) and payload.get('exception'):
                return False, None, str(payload.get('message', 'Error en Moodle Web Services.'))
            return True, payload, ''
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return False, None, 'No fue posible conectar con la plataforma Moodle en este momento.'


def consultar_estado_y_cursos_moodle() -> dict:
    """Retorna el estado de la integración y la lista de cursos si Moodle responde."""
    cfg = obtener_config_moodle()
    if not cfg['configurado']:
        return {
            'configurado': False,
            'conectado': False,
            'base_url': cfg['base_url'],
            'sso_strategy': cfg['sso_strategy'],
            'sitio': None,
            'cursos': [],
            'mensaje': 'Integración con Moodle pendiente de configuración (MOODLE_BASE_URL / MOODLE_WS_TOKEN).',
        }

    ok_info, info_data, err_info = _llamar_moodle_ws('core_webservice_get_site_info')
    if not ok_info:
        return {
            'configurado': True,
            'conectado': False,
            'base_url': cfg['base_url'],
            'sso_strategy': cfg['sso_strategy'],
            'sitio': None,
            'cursos': [],
            'mensaje': err_info,
        }

    ok_cursos, cursos_data, _ = _llamar_moodle_ws('core_course_get_courses')
    cursos = []
    if ok_cursos and isinstance(cursos_data, list):
        for c in cursos_data:
            if isinstance(c, dict) and c.get('id', 0) != 1:
                cursos.append({
                    'id': c.get('id'),
                    'shortname': c.get('shortname', ''),
                    'fullname': c.get('fullname', ''),
                    'visible': bool(c.get('visible', 1)),
                    'summary': str(c.get('summary', ''))[:240],
                })

    sitio = None
    if isinstance(info_data, dict):
        sitio = {
            'sitename': info_data.get('sitename', 'Moodle'),
            'release': info_data.get('release', ''),
            'username': info_data.get('username', ''),
        }

    return {
        'configurado': True,
        'conectado': True,
        'base_url': cfg['base_url'],
        'sso_strategy': cfg['sso_strategy'],
        'sitio': sitio,
        'cursos': cursos,
        'mensaje': 'Conexión verificada con Moodle Web Services.',
    }
