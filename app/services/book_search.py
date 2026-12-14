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


def wikidata(q):
    if q.startswith('isbn:'):
        return
    search = get_json('https://www.wikidata.org/w/api.php', action='wbsearchentities',
                      search=q, language='pt', uselang='pt', type='item', limit=6, format='json')
    entities = search.get('search') or []
    if not entities:
        return
    data = get_json('https://www.wikidata.org/w/api.php', action='wbgetentities',
                    ids='|'.join(item['id'] for item in entities),
                    props='claims|labels', languages='pt|en', languagefallback=1, format='json')
    all_entities = data.get('entities') or {}
    def label(value):
        if not isinstance(value, dict) or not value.get('id'):
            return ''
        item = all_entities.get(value['id'], {}).get('labels') or {}
        return (item.get('pt') or item.get('en') or {}).get('value', '')
    def claim_values(claims, prop):
        output = []
        for claim in claims.get(prop, []):
            try:
                output.append(claim['mainsnak']['datavalue']['value'])
            except (KeyError, TypeError):
                continue
        return output
    for entity in all_entities.values():
        claims = entity.get('claims', {})
        title = ((entity.get('labels') or {}).get('pt') or
                 (entity.get('labels') or {}).get('en') or {}).get('value', '')
        aliases = ' '.join(a.get('value', '') for lang in ('pt', 'en')
                           for a in (entity.get('aliases') or {}).get(lang, []))
        if not title or not relevant(q, {'titulo': title + ' ' + aliases, 'autor': '', 'subtitulo': ''}):
            continue
        authors = [label(v) for v in claim_values(claims, 'P50')]
        original_title = next((v.get('text', '') for v in claim_values(claims, 'P1476')
                               if isinstance(v, dict)), '')
        dates = claim_values(claims, 'P577') or claim_values(claims, 'P571')
        date = str(dates[0].get('time', '')) if dates and isinstance(dates[0], dict) else ''
        genres = [label(v) for v in claim_values(claims, 'P136')]
        subjects = [label(v) for v in claim_values(claims, 'P921')]
        yield record(title, ', '.join(filter(None, authors)), '', date, '',
                     genre=first(genres), original=year(date),
                     original_title=original_title,
                     subgenre=' / '.join(g for g in genres[1:] if g),
                     audience=audience_from(subjects))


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
    url = 'https://www.martinsfontespaulista.com.br/sistema'
    params = {'ft': q.split(':', 1)[1] if q.startswith('isbn:') else q}
    req = Request(url + '?' + urlencode(params), headers={
        'User-Agent': 'Mozilla/5.0 (compatible; EditorialProjeto/1.0)',
        'Accept': 'text/html'})
    with urlopen(req, timeout=7) as response:
        html = response.read(2000000).decode('utf-8', 'replace')
    # The storefront renders catalog cards server-side. Parse only product JSON-LD
    # and visible product links to avoid depending on its private VTEX endpoint.
    found = set()
    for match in re.finditer(r'<script[^>]+type=["\\']application/ld\\+json["\\'][^>]*>(.*?)</script>', html, re.I|re.S):
        try:
            data = json.loads(match.group(1))
        except (ValueError, TypeError):
            continue
        entries = data if isinstance(data,list) else data.get('@graph',[data]) if isinstance(data,dict) else []
        for product in entries:
            if not isinstance(product,dict) or product.get('@type') not in ('Product',['Product']):
                continue
            name = product.get('name','')
            if not name or (not q.startswith('isbn:') and not relevant(q,{'titulo':name,'autor':'','subtitulo':''})):
                continue
            isbn = str(product.get('gtin13') or product.get('gtin') or '')
            if isbn and not re.fullmatch(r'97[89]\\d{10}',isbn): isbn=''
            key=(name,isbn)
            if key in found: continue
            found.add(key)
            yield record(name,'',product.get('brand',''),'','',isbn)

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


def _search_query(q):
    q = ' '.join(q.split()).strip('"“” ').strip()
    code = re.sub(r'[\\s-]', '', re.sub(r'^isbn(?:-1[03])?\\s*:?\\s*', '', q, flags=re.I)).upper()
    return 'isbn:' + code if re.fullmatch(r'(?:\\d{9}[\\dX]|\\d{13})', code) else q


def _fetch_sources(q):
    rows, failed = [], []
    providers = [('Google Books', google), ('Open Library', library), ('Wikidata', wikidata)]
    if q.startswith('isbn:'):
        providers.append(('BrasilAPI', brasil))
    else:
        providers.extend([('Apple Books Brasil', apple_books), ('Martins Fontes Paulista', martins_fontes)])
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
    return rows, failed, len(providers)


def _field_sources(rows):
    fields = ('titulo','autor','editora','ano','titulo_original','traducao','capa',
              'esta_edicao','publico','revisao','subtitulo','registro','edicao')
    merged = {key: [] for key in fields}
    for row in rows:
        for key in fields:
            value = str(row.get(key) or '').strip()
            if value and not any(item['value'].casefold() == value.casefold() for item in merged[key]):
                merged[key].append({'value':value, 'source':row.get('source','Fonte externa')})
    return merged


@router.get('/api/technical-sheet/search')
def search_books(q: str = Query(min_length=2, max_length=150)):
    q = _search_query(q)
    if len(q) < 2:
        return dict(results=[], failed=[], sources=0)
    rows, failed, source_count = _fetch_sources(q)
    groups = {}
    for row in rows:
        identity = (re.sub(r'[^a-z0-9]', '', ''.join(words(row['titulo']))),
                    re.sub(r'[^a-z0-9]', '', ''.join(words(row['autor']))))
        groups.setdefault(identity, []).append(row)
    results = []
    for alternatives in groups.values():
        preferred = max(alternatives, key=lambda row: sum(bool(row.get(k)) for k in
                         ('titulo','autor','editora','ano','registro')))
        results.append({**preferred, 'alternatives':alternatives})
    results.sort(key=lambda row: words(row['titulo']) != words(q.removeprefix('isbn:')))
    return dict(results=results, failed=failed, sources=source_count)


@router.get('/api/technical-sheet/enrich')
def enrich_book(title: str = Query(min_length=2, max_length=200),
                author: str = Query(default='', max_length=150),
                isbn: str = Query(default='', max_length=20)):
    query = ('isbn:' + isbn.strip()) if re.fullmatch(r'(?:\\d{9}[\\dX]|97[89]\\d{10})', re.sub(r'[\\s-]', '', isbn), re.I) else (title + (' ' + author if author else ''))
    q = _search_query(query)
    rows, failed, count = _fetch_sources(q)
    rows = [row for row in rows if not author or not row.get('autor') or
            words(author)[0] in words(row.get('autor'))]
    return dict(sources=_field_sources(rows), failed=failed, source_count=count)


