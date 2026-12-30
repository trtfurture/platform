#!/usr/bin/env python3
"""Submit current public KenyaSchools sitemap URLs to IndexNow (Bing et al.).

Run after deployment: python scripts/submit_indexnow.py https://kenyanschools.co.ke
This sends canonical URLs only; it does not edit the site database.
"""
import sys
import json
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

INDEXNOW_KEY = 'ec97830bba3aca68f738fecc1b9e0ffa'
ENDPOINT = 'https://api.indexnow.org/indexnow'

def main():
    site = (sys.argv[1] if len(sys.argv) > 1 else 'https://kenyanschools.co.ke').rstrip('/')
    parsed = urlparse(site)
    if parsed.scheme not in ('https', 'http') or not parsed.netloc:
        raise SystemExit('Pass a valid site URL, e.g. https://kenyanschools.co.ke')
    sitemap_url = site + '/sitemap.xml'
    request = urllib.request.Request(sitemap_url, headers={'User-Agent': 'KenyaSchools-IndexNow/1.0', 'Accept': 'application/xml'})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            root = ET.fromstring(response.read())
    except Exception as exc:
        raise SystemExit('Could not read the live sitemap: ' + str(exc))
    host = parsed.netloc.lower()
    urls = []
    for node in root.findall('.//{*}loc'):
        url = (node.text or '').strip()
        item = urlparse(url)
        if item.scheme in ('https', 'http') and item.netloc.lower() == host and url not in urls:
            urls.append(url)
    if not urls:
        raise SystemExit('The sitemap contained no canonical URLs for ' + host)
    payload = {'host': host, 'key': INDEXNOW_KEY, 'keyLocation': site + '/' + INDEXNOW_KEY + '.txt', 'urlList': urls[:10000]}
    req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json; charset=utf-8', 'User-Agent': 'KenyaSchools-IndexNow/1.0'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            print('IndexNow response:', response.status)
            print('Submitted canonical URLs:', len(payload['urlList']))
            print('Host:', host)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode('utf-8', 'replace')[:500]
        raise SystemExit('IndexNow rejected the submission (' + str(exc.code) + '): ' + detail)
    except Exception as exc:
        raise SystemExit('IndexNow submission failed: ' + str(exc))

if __name__ == '__main__':
    main()
