"""Busca bibliográfica por edição. Sem acesso aos arquivos do usuário."""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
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
    for item in data.get('items', []):
        v = item['volumeInfo']
        ids = {i['type']: i['identifier'] for i in v.get('industryIdentifiers', [])}
        yield record(v.get('title'), ', '.join(v.get('authors', [])), v.get('publisher'),
                     v.get('publishedDate'), ids.get('ISBN_13') or ids.get('ISBN_10'),
                     first(v.get('categories')), subtitle=v.get('subtitle'))


def library(q):
    fields = 'title,author_name,first_publish_year,editions,editions.title,editions.publisher,editions.publish_date,editions.isbn,editions.edition_name,editions.subtitle'
    data = get_json('https://openlibrary.org/search.json', q=q, lang='pt', limit=10, fields=fields)
    for work in data.get('docs', []):
        for ed in work.get('editions', {}).get('docs', [])[:3]:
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
    code = re.sub(r'[\s-]', '', q).upper()
    if re.fullmatch(r'(?:\d{9}[\dX]|\d{13})', code):
        q = 'isbn:' + code
    rows, failed = [], []
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {name: pool.submit(lookup, provider, q, int(time.monotonic() // 900))
                for name, provider in [('Google Books', google), ('Open Library', library)]}
        for name, job in jobs.items():
            try:
                rows.extend(dict(source=name, **row) for row in job.result())
            except Exception:
                failed.append(name)
    return dict(results=rows, failed=failed)
