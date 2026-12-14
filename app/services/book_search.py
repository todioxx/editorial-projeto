"""Busca bibliográfica por edição. Sem acesso aos arquivos do usuário."""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, Query

router = APIRouter()


def get_json(url, **params):
    req = Request(url + '?' + urlencode(params), headers={
        'User-Agent': 'EditorialProjeto/1.0 (https://github.com/todioxx/editorial-projeto)'})
    with urlopen(req, timeout=7) as response:
        return json.loads(response.read(3000000))


def first(items):
    return items if isinstance(items, str) else next(iter(items or []), '')


def year(value):
    match = re.search(r'\b\d{4}\b', str(value))
    return match.group() if match else ''


def record(title, author, publisher, date, isbn, genre='', original='', subtitle='', edition=''):
    return dict(titulo=title, autor=author, editora=publisher, ano=year(date),
                registro=isbn, capa=genre, traducao=str(original or ''),
                subtitulo=subtitle, edicao=edition)


def google(q):
    params = dict(q=q, maxResults=10, printType='books', langRestrict='pt')
    if os.getenv('GOOGLE_BOOKS_API_KEY'):
        params['key'] = os.environ['GOOGLE_BOOKS_API_KEY']
    if q.startswith('isbn:'):
        params.pop('langRestrict')
    data = get_json('https://www.googleapis.com/books/v1/volumes', **params)
    if not data.get('items') and 'langRestrict' in params:
        params.pop('langRestrict')
        data = get_json('https://www.googleapis.com/books/v1/volumes', **params)
    for item in data.get('items', []):
        v = item['volumeInfo']
        ids = {i['type']: i['identifier'] for i in v.get('industryIdentifiers', [])}
        yield record(v.get('title'), ', '.join(v.get('authors', [])), v.get('publisher'),
                     v.get('publishedDate'), ids.get('ISBN_13') or ids.get('ISBN_10'),
                     first(v.get('categories')), subtitle=v.get('subtitle'))


def brasil(q):
    code = q.split(':', 1)[1]
    try:
        book = get_json('https://brasilapi.com.br/api/isbn/v1/' + code)
    except HTTPError as exc:
        if exc.code == 404:
            return
        raise
    yield record(book.get('title'), ', '.join(book.get('authors') or []),
                 book.get('publisher'), book.get('year'), book.get('isbn') or code,
                 subtitle=book.get('subtitle'))


def library(q):
    fields = 'key,title,author_name,first_publish_year,editions,editions.title,editions.publisher,editions.publish_date,editions.isbn,editions.edition_name,editions.subtitle'
    data = get_json('https://openlibrary.org/search.json', q=q, lang='pt', limit=10, fields=fields)
    works = data.get('docs') or []
    if not works and not q.startswith('isbn:'):
        title = re.split(r'[:—]| - ', q)[0].strip()
        if title:
            time.sleep(1)
            works = get_json('https://openlibrary.org/search.json', title=title,
                             limit=10, fields='key,title,author_name,first_publish_year').get('docs') or []
    for work in works:
        editions = (work.get('editions') or {}).get('docs') or []
        # A obra pode existir sem dados de uma edição específica.
        for ed in editions[:3] or [{}]:
            yield record(ed.get('title') or work.get('title'), ', '.join(work.get('author_name', [])),
                         first(ed.get('publisher')), ed.get('publish_date'), first(ed.get('isbn')),
                         original=work.get('first_publish_year'), subtitle=ed.get('subtitle'),
                         edition=ed.get('edition_name'))


@lru_cache(maxsize=128)
def lookup(provider, query, interval):
    return [row for row in provider(query) if row['titulo']]


@router.get('/api/technical-sheet/search')
def search_books(q: str = Query(min_length=2, max_length=150)):
    q = ' '.join(q.split())
    code = re.sub(r'[\s-]', '', re.sub(r'^isbn(?:-1[03])?\s*:?\s*', '', q, flags=re.I)).upper()
    if re.fullmatch(r'(?:\d{9}[\dX]|\d{13})', code):
        q = 'isbn:' + code
    rows, failed = [], []
    providers = [('Google Books', google), ('Open Library', library)]
    if q.startswith('isbn:'):
        providers.append(('BrasilAPI', brasil))
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name: pool.submit(lookup, provider, q, int(time.monotonic() // 900))
                for name, provider in providers}
        for name, job in jobs.items():
            try:
                rows.extend(dict(source=name, **row) for row in job.result())
            except HTTPError as exc:
                reason = {429: 'limite de consultas', 403: 'acesso recusado'}.get(exc.code, 'HTTP ' + str(exc.code))
                failed.append(f'{name} ({reason})')
            except TimeoutError:
                failed.append(f'{name} (tempo esgotado)')
            except URLError:
                failed.append(f'{name} (erro de conexão)')
            except Exception:
                failed.append(f'{name} (resposta inválida)')
    return dict(results=rows, failed=failed, sources=len(providers))
