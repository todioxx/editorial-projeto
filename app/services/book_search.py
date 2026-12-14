"""Busca bibliográfica por edição. Sem acesso aos arquivos do usuário."""
import json
import unicodedata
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


def record(title, author, publisher, date, isbn, genre='', original='', subtitle='', edition='', audience='', subgenre='', original_title=''):
    return dict(titulo=title, autor=author, editora=publisher, ano=year(date),
                registro=isbn, capa=genre, traducao=str(original or ''),
                subtitulo=subtitle, edicao=edition, publico=audience,
                esta_edicao=subgenre, titulo_original=original_title)


def audience_from(subjects):
    text = ' '.join(words(' '.join(subjects or [])))
    if any(term in text for term in ('young adult', 'juvenil', 'teen')):
        return 'Jovens e adolescentes'
    if any(term in text for term in ('juvenile', 'children', 'infantil')):
        return 'Infantil'
    if 'adult' in text.split():
        return 'Adultos'
    return ''


def google(q):
    params = dict(q=q, maxResults=10, printType='books', langRestrict='pt')
    if os.getenv('GOOGLE_BOOKS_API_KEY'):
        params['key'] = os.environ['GOOGLE_BOOKS_API_KEY']
    if q.startswith('isbn:'):
        params.pop('langRestrict')
    data = get_json('https://www.googleapis.com/books/v1/volumes', **params)
    if 'langRestrict' in params and not any(
            relevant(q, record(v.get('title'), ', '.join(v.get('authors') or []),
                               '', '', '', subtitle=v.get('subtitle')))
            for v in (item.get('volumeInfo', {}) for item in data.get('items') or [])):
        params.pop('langRestrict')
        data = get_json('https://www.googleapis.com/books/v1/volumes', **params)
    for item in data.get('items', []):
        v = item['volumeInfo']
        ids = {i['type']: i['identifier'] for i in v.get('industryIdentifiers', [])}
        yield record(v.get('title'), ', '.join(v.get('authors', [])), v.get('publisher'),
                     v.get('publishedDate'), ids.get('ISBN_13') or ids.get('ISBN_10'),
                     first(v.get('categories')), subtitle=v.get('subtitle'),
                     audience=audience_from(v.get('categories')),
                     subgenre=' / '.join((v.get('categories') or [])[1:]))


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


def words(value):
    plain = unicodedata.normalize('NFKD', str(value or '').casefold())
    return re.findall(r'[a-z0-9]+', ''.join(c for c in plain if not unicodedata.combining(c)))


def relevant(q, row):
    if q.startswith('isbn:'):
        return True
    query = words(q)
    terms = [w for w in query if w not in {'a','o','as','os','e','de','da','do','das','dos','em'}] or query
    tokens = set(words(row['titulo']) + words(row['autor']) + words(row['subtitulo']))
    return bool(terms) and all(w in tokens or (
        len(w) >= 4 and any(t in {w + 's', w.rstrip('s')} for t in tokens)
    ) for w in terms)


def apple_books(q):
    data = get_json('https://itunes.apple.com/search', term=q, country='br',
                    media='ebook', entity='ebook', limit=15)
    for item in data.get('results', []):
        # A data da edição digital não identifica a edição impressa.
        yield record(item.get('trackName'), item.get('artistName'), '', '', '',
                     genre=first(item.get('genres')), audience=audience_from(item.get('genres')),
                     subgenre=' / '.join((item.get('genres') or [])[1:]))


def martins_fontes(q):
    products = get_json(
        'https://www.martinsfontespaulista.com.br/api/catalog_system/pub/products/search',
        ft=q, _from=0, _to=9)
    if not isinstance(products, list):
        raise ValueError('Catálogo inválido')
    for product in products:
        specs = {' '.join(words(k)): first(v) for k, v in product.items()
                 if isinstance(v, (list, str))}
        isbn = next((item['ean'] for item in product.get('items') or []
                     if re.fullmatch(r'97[89][0-9]{10}', str(item.get('ean')))), '')
        author = specs.get('autor') or specs.get('autores') or specs.get('autor es')
        if not (isbn or author):
            continue
        yield record(product.get('productName'), author or '',
                     specs.get('editora') or product.get('brand'),
                     specs.get('ano de publicacao') or specs.get('ano de edicao')
                     or specs.get('data de lancamento'), isbn,
                     subtitle=specs.get('subtitulo'),
                     genre=specs.get('genero literario') or '',
                     audience=specs.get('publico alvo') or specs.get('publico') or '',
                     subgenre=specs.get('subgenero literario') or specs.get('subgenero') or '',
                     original_title=specs.get('titulo original') or '',
                     original=specs.get('ano de publicacao original') or '')


def library(q):
    fields = 'key,title,author_name,first_publish_year,subject,editions,editions.title,editions.publisher,editions.publish_date,editions.isbn,editions.edition_name,editions.subtitle'
    url = 'https://openlibrary.org/search.json'
    if q.startswith('isbn:'):
        yield from library_rows(get_json(url, q=q, limit=10, fields=fields))
        return
    title = ' '.join(words(q))
    if not title:
        return
    data = get_json(url, title=title, lang='pt', limit=15, fields=fields)
    hits = [row for row in library_rows(data) if relevant(q, row)]
    if hits:
        yield from hits
        return
    time.sleep(1)
    yield from library_rows(get_json(url, q=q, lang='pt', limit=15, fields=fields))


def library_rows(data):
    for work in data.get('docs') or []:
        editions = (work.get('editions') or {}).get('docs') or []
        # A obra pode existir sem dados de uma edição específica.
        for ed in editions[:3] or [{}]:
            yield record(ed.get('title') or work.get('title'), ', '.join(work.get('author_name', [])),
                         first(ed.get('publisher')), ed.get('publish_date'), first(ed.get('isbn')),
                         original=work.get('first_publish_year'), subtitle=ed.get('subtitle'),
                         edition=ed.get('edition_name'), audience=audience_from(work.get('subject')))


@lru_cache(maxsize=128)
def lookup(provider, query, interval):
    return [row for row in provider(query) if row['titulo'] and relevant(query, row)]


@router.get('/api/technical-sheet/search')
def search_books(q: str = Query(min_length=2, max_length=150)):
    q = ' '.join(q.split()).strip('"“” ').strip()
    if len(q) < 2:
        return dict(results=[], failed=[], sources=0)
    code = re.sub(r'[\s-]', '', re.sub(r'^isbn(?:-1[03])?\s*:?\s*', '', q, flags=re.I)).upper()
    if re.fullmatch(r'(?:\d{9}[\dX]|\d{13})', code):
        q = 'isbn:' + code
    rows, failed = [], []
    providers = [('Google Books', google), ('Open Library', library)]
    if q.startswith('isbn:'):
        providers.append(('BrasilAPI', brasil))
    else:
        providers.append(('Apple Books Brasil', apple_books))
        providers.append(('Martins Fontes Paulista', martins_fontes))
    with ThreadPoolExecutor(max_workers=len(providers)) as pool:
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
    rows.sort(key=lambda row: words(row['titulo']) != words(q))
    return dict(results=rows, failed=failed, sources=len(providers))
