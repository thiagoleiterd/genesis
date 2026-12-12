#!/usr/bin/env python3
"""Audita as fontes-semente do roadmap (scripts/data/roadmap-seeds.json).

Classifica cada link como: ok, redirect, bloqueada, video, paga_login ou quebrada,
e grava scripts/data/seeds-health.json.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

DATA = Path(__file__).parent / 'data'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
VIDEO_HOSTS = {'www.youtube.com', 'youtube.com', 'youtu.be'}
LOGIN_HOSTS = {'www.oreilly.com', 'oreilly.com'}


def normalize(url: str) -> str:
    return url.rstrip('/')


def check(url: str) -> dict:
    host = urlparse(url).netloc
    request = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,*/*'})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            final = response.geturl()
            status = response.status
    except urllib.error.HTTPError as error:
        status, final = error.code, url
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return {'url': url, 'status': None, 'classe': 'quebrada', 'detalhe': str(error)[:120]}

    if host in VIDEO_HOSTS:
        classe = 'video' if status == 200 else 'quebrada'
    elif host in LOGIN_HOSTS:
        classe = 'paga_login'
    elif status in (401, 403, 429):
        classe = 'bloqueada'
    elif status != 200:
        classe = 'quebrada'
    elif normalize(final) != normalize(url):
        classe = 'redirect'
    else:
        classe = 'ok'
    result = {'url': url, 'status': status, 'classe': classe}
    if final != url:
        result['url_final'] = final
    return result


def main() -> int:
    seeds = json.loads((DATA / 'roadmap-seeds.json').read_text(encoding='utf-8'))
    urls = sorted({ref['url'] for mod in seeds['modulos'] for card in mod['cards'] for ref in card['refs']})
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = {item['url']: item for item in pool.map(check, urls)}

    cards = {}
    for mod in seeds['modulos']:
        for card in mod['cards']:
            refs = [{**ref, **results[ref['url']]} for ref in card['refs']]
            cards[card['slug']] = {
                'modulo': mod['titulo'],
                'refs': [
                    {
                        'titulo': r['titulo'],
                        'url': r['url'],
                        'classe': r['classe'],
                        'status': r['status'],
                        **({'url_final': r['url_final']} if 'url_final' in r else {}),
                    }
                    for r in refs
                ],
            }
    report = {'verificado_em': date.today().isoformat(), 'cards': cards}
    (DATA / 'seeds-health.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    counts: dict[str, int] = {}
    for item in results.values():
        counts[item['classe']] = counts.get(item['classe'], 0) + 1
    print(f'{len(urls)} links únicos:', ', '.join(f'{k}={v}' for k, v in sorted(counts.items())))
    for slug, card in cards.items():
        for ref in card['refs']:
            if ref['classe'] not in ('ok',):
                print(
                    f'  [{ref["classe"]}] {slug}: {ref["titulo"]} ({ref["status"]}) {ref.get("url_final", ref["url"])}'
                )
    return 0


if __name__ == '__main__':
    sys.exit(main())
