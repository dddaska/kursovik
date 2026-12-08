"""Клиент для работы с внешними API и кешированием."""
import gzip
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from datetime import datetime, timedelta

from database import get_connection


DEFAULT_TIMEOUT = 30
DEFAULT_TTL = 3600
DEFAULT_OPENALEX_URL = "https://api.openalex.org"
DEFAULT_CROSSREF_URL = "https://api.crossref.org"
DEFAULT_RSS_URL = "https://www.ugtu.net/rss"


def _get_settings(cursor):
    settings = {
        'openalex_url': DEFAULT_OPENALEX_URL,
        'crossref_url': DEFAULT_CROSSREF_URL,
        'rss_url': DEFAULT_RSS_URL,
        'timeout': DEFAULT_TIMEOUT,
        'ttl': DEFAULT_TTL,
    }
    cursor.execute("SELECT key_name, value FROM setting")
    for key, value in cursor.fetchall():
        if key == 'api_openalex_url' and value:
            settings['openalex_url'] = value
        elif key == 'api_crossref_url' and value:
            settings['crossref_url'] = value
        elif key == 'api_rss_url' and value:
            settings['rss_url'] = value
        elif key == 'api_timeout_sec' and value:
            try:
                settings['timeout'] = int(value)
            except ValueError:
                pass
        elif key == 'cache_ttl_sec' and value:
            try:
                settings['ttl'] = int(value)
            except ValueError:
                pass
    return settings


def _http_get(url, timeout):
    """HTTP GET с распаковкой gzip/deflate."""
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) KonfKomi/1.0',
        'Accept': 'application/json, application/xml, text/xml, */*',
        'Accept-Encoding': 'gzip, deflate',
    })
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read()
        encoding = (response.headers.get('Content-Encoding') or '').lower()
        if 'gzip' in encoding:
            raw = gzip.decompress(raw)
        elif 'deflate' in encoding:
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                raw = zlib.decompress(raw, -zlib.MAX_WBITS)
        return raw.decode('utf-8', errors='replace')


def _parse_openalex(data):
    results = []
    try:
        obj = json.loads(data)
        for work in obj.get('results', [])[:20]:
            title = work.get('title') or work.get('display_name') or '(без названия)'
            year = work.get('publication_year', '')
            doi = work.get('doi', '')
            authors = [a.get('author', {}).get('display_name', '')
                       for a in work.get('authorships', [])[:3]]
            results.append({
                'title': title,
                'year': year,
                'doi': doi,
                'authors': ', '.join(authors),
            })
    except Exception as e:
        print(f"Ошибка разбора OpenAlex: {e}")
    return results


def _parse_crossref(data):
    results = []
    try:
        obj = json.loads(data)
        for item in obj.get('message', {}).get('items', [])[:20]:
            title = item.get('title', ['(без названия)'])[0]
            year = ''
            if 'issued' in item and 'date-parts' in item['issued']:
                parts = item['issued']['date-parts'][0]
                year = parts[0] if parts else ''
            doi = item.get('DOI', '')
            authors = [f"{a.get('family', '')} {a.get('given', '')}".strip()
                       for a in item.get('author', [])[:3]]
            results.append({
                'title': title,
                'year': year,
                'doi': doi,
                'authors': ', '.join(authors),
            })
    except Exception as e:
        print(f"Ошибка разбора Crossref: {e}")
    return results


def _local(tag):
    """Имя тега без пространства имён."""
    return tag.split('}')[-1].lower()


def _child_text(el, name):
    for child in el:
        if _local(child.tag) == name:
            return (child.text or '').strip()
    return ''


def _parse_rss(data):
    """Разбирает RSS 2.0 или Atom, устойчив к BOM, мусору и gzip-остаткам."""
    text = data.lstrip('\ufeff \t\r\n')

    start = text.find('<?xml')
    if start < 0:
        start = text.find('<rss')
    if start < 0:
        start = text.find('<feed')
    if start > 0:
        text = text[start:]

    if not text.startswith('<'):
        raise ValueError(
            f"Сервер вернул не XML. Начало ответа: {text[:120]!r}"
        )

    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise ValueError(
            f"Ошибка XML: {e}. Начало ответа: {text[:120]!r}"
        )

    results = []
    for el in root.iter():
        if _local(el.tag) in ('item', 'entry'):
            title = _child_text(el, 'title') or '(без названия)'
            pub_date = (_child_text(el, 'pubdate')
                        or _child_text(el, 'updated')
                        or _child_text(el, 'published')
                        or _child_text(el, 'date'))
            link = _child_text(el, 'link')
            if not link:
                for child in el:
                    if _local(child.tag) == 'link':
                        link = child.get('href', '') or (child.text or '').strip()
                        break
            results.append({'title': title, 'pub_date': pub_date, 'link': link})
            if len(results) >= 20:
                break
    return results


def fetch_data(source, query=""):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        settings = _get_settings(cursor)

        if source == 'openalex':
            base = settings['openalex_url'].rstrip('/')
            url = f"{base}/works?search={urllib.parse.quote(query or 'conference')}&per-page=20"
        elif source == 'crossref':
            base = settings['crossref_url'].rstrip('/')
            url = f"{base}/works?query={urllib.parse.quote(query or 'Komi')}&rows=20"
        elif source == 'rss':
            url = settings['rss_url']
        else:
            return {'data': [], 'from_cache': False, 'cached_at': None,
                    'error': 'Неизвестный источник'}

        now = datetime.now()
        cursor.execute(
            """
            SELECT response, created_at, expires_at, status
            FROM api_cache
            WHERE source = %s AND url = %s AND status = 'active' AND expires_at > %s
            ORDER BY created_at DESC LIMIT 1
            """,
            (source, url, now)
        )
        cached = cursor.fetchone()

        if cached:
            response_data = cached['response']
            cached_at = cached['created_at']
            from_cache = True
        else:
            try:
                response_data = _http_get(url, settings['timeout'])
                cached_at = now
                from_cache = False
                expires_at = now + timedelta(seconds=settings['ttl'])
                cursor.execute(
                    """
                    INSERT INTO api_cache (source, url, response, created_at, expires_at, status, error_message)
                    VALUES (%s, %s, %s, %s, %s, 'active', NULL)
                    """,
                    (source, url, response_data, now, expires_at)
                )
                conn.commit()
            except Exception as e:
                error_msg = str(e)
                cursor.execute(
                    """
                    SELECT response, created_at
                    FROM api_cache
                    WHERE source = %s AND url = %s
                    ORDER BY created_at DESC LIMIT 1
                    """,
                    (source, url)
                )
                old_cache = cursor.fetchone()
                if old_cache:
                    response_data = old_cache['response']
                    cached_at = old_cache['created_at']
                    from_cache = True
                    error_msg = f"Сетевая ошибка: {error_msg}. Использован старый кеш."
                else:
                    return {'data': [], 'from_cache': False, 'cached_at': None,
                            'error': error_msg}

        if source == 'openalex':
            data = _parse_openalex(response_data)
        elif source == 'crossref':
            data = _parse_crossref(response_data)
        else:
            data = _parse_rss(response_data)

        return {
            'data': data,
            'from_cache': from_cache,
            'cached_at': cached_at,
            'error': None,
        }
    except Exception as e:
        return {'data': [], 'from_cache': False, 'cached_at': None, 'error': str(e)}
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def clear_cache():
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM api_cache")
        conn.commit()
        return cursor.rowcount
    except Exception as e:
        print(f"Ошибка очистки кеша: {e}")
        return 0
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
