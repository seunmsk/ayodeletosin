#!/usr/bin/env python3
"""Builds index.html and ideas/*.html from content/*.json and templates/.
Run: python3 build.py   (Cloudflare Pages runs this on every deploy)."""
import json, re, html, hashlib, os, glob

ROOT = os.path.dirname(os.path.abspath(__file__))
def p(*a): return os.path.join(ROOT, *a)
def e(x): return html.escape(str(x or ''), quote=True)

site = json.load(open(p('content/site.json'), encoding='utf-8'))
arts = json.load(open(p('content/articles.json'), encoding='utf-8'))['articles']
V = hashlib.md5(open(p('styles.css'), 'rb').read() + open(p('script.js'), 'rb').read()).hexdigest()[:8]

TAGS = {'measured': 'tag-measured', 'realised': 'tag-realised', 'realized': 'tag-realised', 'calculated': 'tag-calculated',
        'projected': 'tag-projected', 'observed': 'tag-observed', 'proposed': 'tag-proposed'}
def tagclass(t):
    k = (t or '').strip().lower()
    return TAGS.get(k, 'tag-verified' if 'academic' in k or 'record' in k or 'verified' in k else 'tag-observed')

ICONS = [
 '<svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21h18"/><path d="M5 21V7l7-4 7 4v14"/><path d="M9 21v-6h6v6"/><path d="M9 10h.01M15 10h.01"/></svg>',
 '<svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 4 13c0-5 4-9 16-9 0 12-4 16-9 16z"/><path d="M4 20l8-8"/></svg>',
 '<svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3"/><circle cx="17" cy="10" r="2.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M15 15.5c2.8-.6 6 1 6 4.5"/></svg>']

def number_html(n):
    n = str(n or '').strip()
    m = re.match(r'^(\d+)(%|\s*(?:months?|yrs?|years?|x))?$', n)
    if m:
        return f'<span class="ev-num" data-count="{m.group(1)}" data-suffix="{e(m.group(2) or "")}">{e(n)}</span>'
    m = re.match(r'^([\d.,$€£₦]+)\s*(/.*|of .*)$', n)
    if m:
        rest = m.group(2); rest = rest if rest.startswith('/') else ' ' + rest
        return f'<span class="ev-num">{e(m.group(1))}<small>{e(rest)}</small></span>'
    return f'<span class="ev-num">{e(n)}</span>'

def big_html(b):
    m = re.match(r'^([\d.]+)(/.*)$', str(b or ''))
    return f'{e(m.group(1))}<small>{e(m.group(2))}</small>' if m else e(b)

def inline(t):
    t = e(t)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', lambda m: (
        f'<a class="src" href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>' if (' ' not in m.group(1) and '.' in m.group(1))
        else f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>'), t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t)
    return t

def md(body):
    out = []
    for block in re.split(r'\n\s*\n', (body or '').strip()):
        b = block.strip()
        if not b: continue
        if b.startswith('## '): out.append(f'<h2>{inline(b[3:].strip())}</h2>')
        elif b.startswith('> '): out.append(f'<p class="pull">{inline(b[2:].strip())}</p>')
        else: out.append(f'<p>{inline(" ".join(l.strip() for l in b.splitlines()))}</p>')
    return '\n'.join(out)

def words(body): return len(re.sub(r'[#>*\[\]()]', ' ', body or '').split())

# ---------- HOME ----------
def tag_list(t):
    if isinstance(t, list): return [x.strip() for x in t if str(x).strip()]
    return [x.strip() for x in re.split(r'[•·,;\n]', t or '') if x.strip()]
def tags_html(t, cls='chips'):
    items = tag_list(t)
    return f'<div class="{cls}">' + ''.join(f'<span class="chip">{e(x)}</span>' for x in items) + '</div>' if items else ''
def items_html(items, cls, tag='article'):
    return ''.join(f'\n      <{tag} class="{cls} reveal"><span class="card-n">{i + 1:02d}</span><h3>{e(x.get("title"))}</h3><p>{e(x.get("text"))}</p></{tag}>' for i, x in enumerate(items or []))

h = site['hero']
HERO_TOP = (f'<p class="kicker">{e(h["kicker"])}</p>\n      <h1>'
            + (f'<span class="hello">{e(h["greeting"])}</span>' if h.get('greeting') else '')
            + f'<span class="nm">{e(h["name"])}</span>'
            + (f'<span class="postnom">{e(h["credentials"])}</span>' if h.get('credentials') else '') + '</h1>\n'
            + ''.join(f'      <p class="lead">{e(x.strip())}</p>\n' for x in (h.get('lead') or '').split('\n') if x.strip()))
HERO_BOTTOM = ((f'      <p class="now">{e(h["currentRole"])}</p>\n' if h.get('currentRole') else ''))
HERO_PHOTO = f'<img src="{e(h["photo"])}" alt="Portrait of {e(h["name"])}" width="1000" height="1250">'

EVIDENCE = ''.join(f'\n      <div class="ev">\n        {number_html(x["number"])}\n        <span class="ev-label">{e(x["label"])}</span>\n'
                   + (f'        <span class="tag {tagclass(x.get("tag"))}">{e(x["tag"])}</span>\n' if x.get('tag') else '') + '      </div>'
                   for x in site['evidence']) + '\n    '

PILLARS = ''.join(f'\n    <article class="pillar reveal">\n      {ICONS[i % 3]}\n      <h2>{e(x["title"])}</h2>\n      <p>{e(x["text"])}</p>\n      {tags_html(x.get("tags"))}\n    </article>'
                  for i, x in enumerate(site['pillars'])) + '\n  '

def media_html(m):
    cap = f'<figcaption>{e(m.get("caption"))}</figcaption>' if m.get('caption') else ''
    if m.get('type') == 'video':
        return (f'<figure class="vid{" vid-wide" if m.get("wide") else ""}"><video src="{e(m["src"])}" poster="{e(m.get("poster"))}" muted loop playsinline preload="metadata" aria-label="{e(m.get("alt"))}"></video>'
                f'<button type="button" class="vid-btn" aria-label="Pause video"><span aria-hidden="true">❚❚</span></button>{cap}</figure>')
    return f'<figure><img src="{e(m["src"])}" alt="{e(m.get("alt"))}" width="1050" height="1400" loading="lazy">{cap}</figure>'

st = site['story']
parts = []
media_done = False
for para in st['paragraphs']:
    style = para.get('style', 'normal')
    if style == 'media':
        if st.get('media'):
            parts.append('      <div class="story-photos hs" data-hs-label="Story photos and videos">\n        ' + '\n        '.join(media_html(m) for m in st['media']) + '\n      </div>')
        media_done = True; continue
    cls = {'intro': ' class="story-lead"', 'turn': ' class="story-break"'}.get(style, '')
    parts.append(f'      <p{cls}>{e(para["text"])}</p>')
if not media_done and st.get('media'):
    parts.append('      <div class="story-photos hs" data-hs-label="Story photos and videos">\n        ' + '\n        '.join(media_html(m) for m in st['media']) + '\n      </div>')
STORY = (f'    <div class="sec-head">\n      <p class="eyebrow">{e(st.get("eyebrow") or "My Story")}</p>\n      <h2>{e(st["title"])}</h2>\n    </div>\n'
         f'    <div class="story-body">\n' + '\n'.join(parts) + '\n    </div>')

EXPERIENCE = ''.join(f'<li class="tl reveal{" current" if r.get("current") else ""}"><span class="tl-date">{e(r["dates"])}</span><h4>{e(r["title"])}</h4>'
                     f'<span class="tl-org">{e(r["organisation"])}</span><p>{e(r["text"])}</p></li>' for r in site['experience'])

ed = site['education']
EDUCATION = (f'<article class="edu-card reveal">\n        <p class="edu-school">{e(ed["school"])}</p>\n        <h3>{e(ed["degree"])}</h3>\n        <div class="edu-facts">\n'
             + ''.join(f'          <div><span class="big">{big_html(f["big"])}</span><span>{e(f["small"])}</span></div>\n' for f in ed['facts'])
             + f'        </div>\n        <p>{e(ed["text"])}</p>\n      </article>')

CERTS = ''.join(f'\n      <div class="cert reveal"><span class="cert-code">{e(c["code"])}</span><div><strong>{e(c["name"])}</strong><span>{e(c["detail"])}</span></div></div>'
                for c in site['certifications']) + '\n    '

g = site['gallery']
GALLERY = (f'<div class="community">\n      <div class="community-head">\n        <h3 class="sub-h">{e(g["title"])}</h3>\n        <p>{e(g["intro"])}</p>\n      </div>\n'
           '      <div class="gallery hs" data-hs-label="Gallery photos">\n'
           + ''.join(f'        <figure class="{"g-wide " if x.get("wide") else ""}reveal"><img src="{e(x["src"])}" alt="{e(x.get("alt"))}" width="1400" height="1050" loading="lazy"><figcaption>{e(x.get("caption"))}</figcaption></figure>\n' for x in g['photos'])
           + '      </div>\n    </div>')

CARDS = []
for i, a in enumerate(arts):
    mins = max(1, round(words(a['body']) / 220))
    cls = 'idea reveal' + (' idea-feature' if i == 0 else '')
    CARDS.append(f'\n      <a class="{cls}" href="ideas/{e(a["slug"])}.html">\n        <span class="idea-status">Article {i+1} · {mins} min read</span>\n'
                 f'        <h3>{e(a["title"])}</h3>\n        <p>{e(a["standfirst"])}</p>\n        <span class="idea-read">Read article <span aria-hidden="true">→</span></span>\n      </a>')
ARTICLE_CARDS = ''.join(CARDS) + '\n    '

c = site['contact']
wa_digits = re.sub(r'\D', '', c.get('whatsapp', ''))
CONTACT = (f'      <p>{e(c["intro"])}</p>\n      <ul class="contact-list">\n'
           + (f'        <li><a href="https://wa.me/{wa_digits}" target="_blank" rel="noopener">WhatsApp: {e(c["whatsapp"])}</a></li>\n' if wa_digits else '')
           + (f'        <li><a href="mailto:{e(c["email"])}">Email: {e(c["email"])}</a></li>\n' if c.get('email') else '')
           + (f'        <li><a href="{e(c["linkedin"])}" target="_blank" rel="noopener">LinkedIn: {e(h["name"])}</a></li>\n' if c.get('linkedin') else '')
           + (f'        <li>{e(c["location"])}</li>\n' if c.get('location') else '') + '      </ul>')

T = json.dumps([{k: t.get(k, '') for k in ('id', 'quote', 'name', 'role')} for t in site.get('testimonials', [])], ensure_ascii=False).replace('</', '<\\/')

brand = site.get('brand') or {}
def brand_mark(prefix):
    if brand.get('logo'):
        return f'<img class="brand-logo" src="{prefix}{e(brand["logo"])}" alt="" width="40" height="40">'
    return f'<span class="mono">{e(brand.get("initials") or "TA")}</span>'
def tab_icon(prefix): return prefix + e(brand.get('tabIcon') or 'assets/favicon.svg')

cs = site.get('caseStudy') or {}
def txt(x): return x.get('text', '') if isinstance(x, dict) else str(x)
def case_html(c):
    if not c: return ''
    pct = re.sub(r'[^\d.]', '', str(c.get('donutPercent') or '0')) or '0'
    off = round(490 * (1 - min(float(pct), 100) / 100))
    res = ''.join(f'<div class="res"><span class="res-num{"" if re.match(r"^[$€£₦A-Z]{0,4}\s?[\d.,]+", str(r.get("number",""))) else " res-word"}">{e(r.get("number"))}</span><span class="res-label">{e(r.get("label"))}</span>'
                  + (f'<span class="tag {tagclass(r.get("tag"))}">{e(r.get("tag"))}</span>' if r.get('tag') else '') + '</div>' for r in c.get('results') or [])
    return f'''    <div class="case-head" id="benin">
      <p class="eyebrow">{e(c.get("eyebrow"))}</p>
      <h3 class="case-title">{e(c.get("title"))}</h3>
    </div>
    <div class="case">
      {f'<figure class="case-photo reveal"><img src="{e(c["image"])}" alt="{e(c.get("imageAlt"))}" width="646" height="484" loading="lazy"><figcaption>{e(c.get("caption"))}</figcaption></figure>' if c.get("image") else ''}
      <div class="case-grid">
        <div class="case-block reveal"><h3>Context</h3><p>{inline(c.get("context"))}</p></div>
        <div class="case-block reveal"><h3>Challenge</h3><p>{inline(c.get("challenge"))}</p></div>
      </div>
      <div class="found reveal">
        <div class="found-copy"><h3>What I found</h3><p>{inline(c.get("found"))}</p>{f'<span class="tag {tagclass(c.get("foundTag"))}">{e(c.get("foundTag"))}</span>' if c.get("foundTag") else ''}</div>
        <figure class="donut-fig">
          <svg viewBox="0 0 200 200" role="img" aria-label="{e(pct)}% {e(c.get("donutLabel"))}">
            <circle cx="100" cy="100" r="78" fill="none" stroke="#E6E4E5" stroke-width="26"/>
            <circle class="donut-arc" cx="100" cy="100" r="78" fill="none" stroke="#802425" stroke-width="26" stroke-dasharray="490" stroke-dashoffset="490" style="--off:{off}" transform="rotate(-90 100 100)"/>
            <text x="100" y="98" text-anchor="middle" class="donut-num">{e(pct)}%</text>
            <text x="100" y="122" text-anchor="middle" class="donut-cap">{e(c.get("donutLabel"))}</text>
          </svg>
          <figcaption>{e(c.get("donutCaption"))}</figcaption>
        </figure>
      </div>
      <div class="case-grid">
        <div class="case-block reveal"><h3>My role</h3><ol class="steps-list">{''.join(f'<li>{inline(txt(x))}</li>' for x in c.get("role") or [])}</ol></div>
        <div class="case-block reveal">
          <h3>Interventions</h3><ul class="steps-list bullets">{''.join(f'<li>{inline(txt(x))}</li>' for x in c.get("interventions") or [])}</ul>
          <h3 class="mt">Results</h3><div class="results">{res}</div>
          {f'<p class="projection">{inline(c["projection"])} ' + (f'<span class="tag {tagclass(c.get("projectionTag"))}">{e(c.get("projectionTag"))}</span>' if c.get("projectionTag") else '') + '</p>' if c.get("projection") else ''}
        </div>
      </div>
      <div class="case-grid">
        <div class="case-block lesson reveal"><h3>What it taught me</h3><p>{inline(c.get("lesson"))}</p></div>
        <div class="case-block reveal"><h3>What I would explore next</h3>{tags_html(c.get("next"))}</div>
      </div>
    </div>
'''
def knowledge_html(k):
    if not k or not k.get('title'): return ''
    paras = ''.join(f'<p>{e(x.get("text") if isinstance(x, dict) else x)}</p>' for x in k.get('paragraphs') or [])
    return f'''<section id="knowledge" class="sec sec-tint">
  <div class="container knowledge">
    <div class="knowledge-copy reveal">
      <p class="eyebrow">{e(k.get("eyebrow"))}</p>
      <h2>{e(k.get("title"))}</h2>
      <div class="knowledge-text">{paras}</div>
    </div>
    <a class="guide-card reveal" href="{e(k.get("articleLink"))}" target="_blank" rel="noopener">
      <span class="guide-meta">{e(k.get("articleMeta"))}</span>
      <h3>{e(k.get("articleTitle"))}</h3>
      <p>{e(k.get("articleText"))}</p>
      <span class="guide-link">{e(k.get("linkLabel"))} <span aria-hidden="true">→</span></span>
    </a>
  </div>
</section>'''
def engagement_html(g):
    items = [x for x in (g or {}).get('items') or [] if x.get('title')]
    if not items: return ''
    def card(x):
        imgs = [x.get(k) for k in ('image1', 'image2', 'image3') if x.get(k)]
        alt = f'{x.get("title")}: {x.get("organiser")}'
        gal = ('<div class="eng-imgs">' + ''.join(
            f'<button type="button" class="eng-img" data-lightbox="{e(s)}" data-alt="{e(alt)}"><img src="{e(s)}" alt="{e(alt)}" loading="lazy"></button>' for s in imgs) + '</div>') if imgs else ''
        meta = ' · '.join(e(v) for v in (x.get('organiser'), x.get('date'), x.get('format')) if v)
        return (f'<article class="eng-card reveal">{gal}<div class="eng-body">'
                + (f'<span class="eng-role">{e(x["role"])}</span>' if x.get('role') else '')
                + f'<h3>{e(x["title"])}</h3>' + (f'<p class="eng-sub">{e(x["subtitle"])}</p>' if x.get('subtitle') else '')
                + f'<p class="eng-meta">{meta}</p>' + (f'<p class="eng-text">{e(x["text"])}</p>' if x.get('text') else '') + '</div></article>')
    return f'''<section id="engagement" class="sec">
  <div class="container">
    <div class="sec-head">
      <p class="eyebrow">{e(g.get("eyebrow"))}</p>
      <h2>{e(g.get("title"))}</h2>
      <p class="sec-sub">{e(g.get("intro"))}</p>
    </div>
    <div class="eng-list hs" data-hs-label="Industry engagement">{''.join(card(x) for x in items)}</div>
  </div>
</section>'''
intro = site.get('intro') or {}
INTRO = ''
if intro.get('paragraphs'):
    INTRO = (f'<div class="intro-band reveal"><p class="eyebrow">{e(intro.get("eyebrow"))}</p><div class="intro-cols">'
             + ''.join(f'<p>{e(t)}</p>' for t in ((x.get('text') if isinstance(x, dict) else x) for x in intro['paragraphs']) if str(t or '').strip()) + '</div></div>')
PROJECTS = ''.join(f'\n      <a class="proj reveal" href="{e(x.get("link") or "#work")}"><span class="card-n">{i + 1:02d}</span><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p><span class="proj-link">{e(x.get("linkLabel") or "Read more")} <span aria-hidden="true">→</span></span></a>'
                   for i, x in enumerate(site.get('projects') or []))
rs = site.get('research') or {}; cj = site.get('climate') or {}; ap = site.get('approach') or {}; vi = site.get('vision') or {}
SECT = {
  'RESEARCH_EYEBROW': e(rs.get('eyebrow')), 'RESEARCH_TITLE': e(rs.get('title')), 'RESEARCH_INTRO': e(rs.get('intro')),
  'RESEARCH_ITEMS': items_html(rs.get('items'), 'rcard'),
  'CLIMATE_EYEBROW': e(cj.get('eyebrow')), 'CLIMATE_TITLE': e(cj.get('title')), 'CLIMATE_INTRO': e(cj.get('intro')),
  'CLIMATE_PRINCIPLES': items_html(cj.get('principles'), 'principle'),
  'CLIMATE_ISSUES': (f'<p class="issues-label">{e(cj.get("issuesLabel"))}</p>' if cj.get('issuesLabel') else '') + tags_html(cj.get('issues')),
  'APPROACH_EYEBROW': e(ap.get('eyebrow')), 'APPROACH_TITLE': e(ap.get('title')), 'APPROACH_INTRO': e(ap.get('intro')),
  'APPROACH_FOCUS': tags_html(ap.get('focus'), 'chips chips-dark'), 'APPROACH_NOTE': e(ap.get('note')),
  'VISION_EYEBROW': e(vi.get('eyebrow')), 'VISION_TITLE': e(vi.get('title')), 'VISION_INTRO': e(vi.get('intro')), 'VISION_GOAL': e(vi.get('goal')),
  'METHOD_JSON': json.dumps([[x.get('title', ''), x.get('text', '')] for x in ap.get('steps') or []], ensure_ascii=False).replace('</', '<\\/'),
  'VISION_JSON': json.dumps([[x.get('title', ''), x.get('text', '')] for x in vi.get('items') or []], ensure_ascii=False).replace('</', '<\\/'),
  'INTRO': INTRO, 'PROJECTS': PROJECTS, 'CASE': case_html(cs), 'ENGAGEMENT': engagement_html(site.get('engagement')), 'KNOWLEDGE': knowledge_html(site.get('knowledge')),
  'PODCAST': (lambda pc: f'''<section id="podcast" class="podcast-sec" aria-label="Podcast">
  <div class="container"><div class="podcast reveal">
    <div class="pod-wave" aria-hidden="true">{''.join(f'<span style="--i:{i}"></span>' for i in range(14))}</div>
    <div class="pod-copy">
      <p class="pod-label"><span class="pod-dot"></span>{e(pc.get("label") or "Coming soon")}</p>
      <p class="pod-kind">{e(pc.get("kind"))}</p>
      <h2>{e(pc.get("title"))}</h2>
      <p class="pod-text">{e(pc.get("text"))}</p>
      {f'<a href="#contact" class="btn btn-light" data-pod-notify>{e(pc["button"])}</a>' if pc.get("button") else ''}
    </div>
  </div></div>
</section>''' if pc.get('show', True) and pc.get('title') else '')(site.get('podcast') or {}),
  'ACADEMY_PHOTOS': ('<div class="kfa hs" data-hs-label="Knight Frank Academy photos">' + ''.join(
      f'<figure class="kfa-item"><img src="{e(x.get("src"))}" alt="{e(x.get("alt"))}" width="1600" height="1200" loading="lazy">' + (f'<figcaption>{e(x.get("caption"))}</figcaption>' if x.get('caption') else '') + '</figure>'
      for x in site.get('academyPhotos') or [] if x.get('src')) + '</div>') if site.get('academyPhotos') else '',
}
# Licensed Neutraface 2 web fonts: drop neutraface-400.woff2 / -500 / -600 into assets/fonts and they are used automatically.
FONT_FACES = ''.join(f"@font-face{{font-family:'Neutraface 2';src:url('{{P}}assets/fonts/neutraface-{w}.woff2') format('woff2');font-weight:{w};font-display:swap}}"
                     for w in (400, 500, 600) if os.path.exists(p('assets', 'fonts', f'neutraface-{w}.woff2')))
def fonts(prefix): return f'<style>{FONT_FACES.replace("{P}", prefix)}</style>' if FONT_FACES else ''

page = open(p('templates/index.html'), encoding='utf-8').read()
for k, v in SECT.items():
    page = page.replace('{{' + k + '}}', v)
for k, v in {'HERO_TOP': HERO_TOP, 'HERO_BOTTOM': HERO_BOTTOM, 'HERO_PHOTO': HERO_PHOTO, 'EVIDENCE': EVIDENCE, 'EVIDENCE_NOTE': e(site.get('evidenceNote')),
             'PILLARS': PILLARS, 'STORY': STORY, 'EXPERIENCE': EXPERIENCE, 'EDUCATION': EDUCATION, 'CERTS': CERTS, 'GALLERY': GALLERY,
             'ARTICLE_CARDS': ARTICLE_CARDS, 'CONTACT': CONTACT, 'BRAND_MARK': brand_mark(''), 'TAB_ICON': tab_icon(''), 'TESTIMONIALS_JSON': T, 'WA': wa_digits, 'V': V, 'FONTS': fonts('')}.items():
    page = page.replace('{{' + k + '}}', v)
assert '{{' not in page, re.findall(r'\{\{[A-Z_]+\}\}', page)
open(p('index.html'), 'w', encoding='utf-8').write(page)

# ---------- ARTICLES ----------
tpl = open(p('templates/article.html'), encoding='utf-8').read()
os.makedirs(p('ideas'), exist_ok=True)
keep = set()
n = len(arts)
for i, a in enumerate(arts):
    prev = arts[i - 1] if i > 0 else None; nxt = arts[i + 1] if i < n - 1 else None
    nav = (f'<a class="art-nav prev" href="{e(prev["slug"])}.html"><span>Previous</span>{e(prev["title"])}</a>' if prev else '<span></span>')
    if nxt: nav += f'<a class="art-nav next" href="{e(nxt["slug"])}.html"><span>Next</span>{e(nxt["title"])}</a>'
    hero = ''
    if a.get('image'):
        cls = {'wide': 'art-hero art-hero-wide', 'portrait': 'art-hero art-hero-portrait'}.get(a.get('imageStyle'), 'art-hero')
        cap = f'<figcaption>{e(a["imageCaption"])}</figcaption>' if a.get('imageCaption') else ''
        hero = f'<figure class="{cls}"><img src="../{e(a["image"])}" alt="" width="1600" height="686">{cap}</figure>'
    out = tpl
    for k, v in {'TITLE': e(a['title']), 'STAND': e(a['standfirst']), 'MINS': str(max(1, round(words(a['body']) / 220))), 'BODY': md(a['body']),
                 'NAV': nav, 'SLUG': e(a['slug']), 'BRAND_MARK': brand_mark('../'), 'TAB_ICON': tab_icon('../'), 'HERO': hero, 'NUM': str(i + 1), 'TOTAL': str(n), 'V': V, 'FONTS': fonts('../')}.items():
        out = out.replace('{{' + k + '}}', v)
    open(p('ideas', a['slug'] + '.html'), 'w', encoding='utf-8').write(out)
    keep.add(a['slug'] + '.html')
for f in glob.glob(p('ideas', '*.html')):
    if os.path.basename(f) not in keep: os.remove(f)

for f in ['testimonial.html', 'admin.html', '404.html']:
    if os.path.exists(p(f)):
        t = open(p(f), encoding='utf-8').read(); t2 = re.sub(r'styles\.css\?v=[a-z0-9]+', 'styles.css?v=' + V, t)
        t2 = re.sub(r'<link rel="icon" href="[^"]*"( type="[^"]*")?>', '<link rel="icon" href="' + tab_icon('/') + '">', t2)
        t2 = re.sub(r'(class="brand">)(?:<span class="mono">[^<]*</span>|<img class="brand-logo"[^>]*>)', lambda m: m.group(1) + brand_mark('/'), t2)
        if t2 != t: open(p(f), 'w', encoding='utf-8').write(t2)
print(f'Built index.html and {n} articles (v={V})')
