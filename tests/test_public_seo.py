"""Static discoverability metadata, accessible help page and sitemap are consistent."""
from pathlib import Path
import json,re
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
BASE='https://strelkov23.github.io/presentation-ai/'
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.tags=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
for name,url in [('index.html',BASE),('about.html',BASE+'about.html')]:
    p=Page();p.feed((ROOT/name).read_text(encoding='utf-8'))
    assert any(t=='meta' and a.get('name')=='description' and a.get('content') for t,a in p.tags)
    assert any(t=='link' and a.get('rel')=='canonical' and a.get('href')==url for t,a in p.tags)
    assert any(t=='link' and a.get('rel')=='icon' and a.get('href')=='favicon.svg' for t,a in p.tags)
    assert not any(t=='meta' and a.get('name')=='robots' and 'noindex' in a.get('content','') for t,a in p.tags)
    html=(ROOT/name).read_text(encoding='utf-8')
    data=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',html,re.S).group(1))
    assert data['@context']=='https://schema.org' and data['url']==url
    assert data['inLanguage']=='ru'
    assert data['@type']==('WebApplication' if name=='index.html' else 'WebPage')
    assert any(t=='meta' and a.get('property')=='og:url' and a.get('content')==url for t,a in p.tags)
    if name=='index.html':
        assert data['@id']==BASE+'#application'
        assert 'Экспорт PPTX' in data['featureList']
        assert 'aggregateRating' not in data and 'offers' not in data
        fallback=re.search(r'<noscript>(.*?)</noscript>',html,re.S).group(1)
        assert 'JavaScript' in fallback and 'href="about.html"' in fallback
    else:
        assert data['about']['@id']==BASE+'#application'
        assert 'Как скачать презентацию в PowerPoint' in html
        assert 'Как сделать презентацию из статьи или документа' in html
        sections={a['id'] for t,a in p.tags if t=='h2' and 'id' in a}
        anchors={a['href'][1:] for t,a in p.tags if t=='a' and a.get('href','').startswith('#')}
        assert sections==anchors=={'topic','documents','ai','research','export','privacy'}
        assert '20 000 символов' in html and 'Если на сайте подключён облачный режим' in html
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
assert {x.text for x in ET.parse(ROOT/'sitemap.xml').findall('.//s:loc',ns)}=={BASE,BASE+'about.html'}
assert ET.parse(ROOT/'favicon.svg').getroot().tag=='{http://www.w3.org/2000/svg}svg'
assert 'href="about.html"' in (ROOT/'index.html').read_text(encoding='utf-8')
assert '<h1>' in (ROOT/'about.html').read_text(encoding='utf-8')
print('PASS: favicon, canonical URLs, crawlable information page and sitemap')
