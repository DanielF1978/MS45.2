"""Generate bilingual MS45.2 wiki; Python 3 + Pandoc. Run from repository root."""
import pathlib,re,html,subprocess,posixpath
R=pathlib.Path(__file__).resolve().parents[1]
W=R/'website'
REPO='https://github.com/DanielF1978/MS45.2'
pages=['home','tuner','funktionen','stand','ausprobieren','wege','aufbau','fahrplan','mitarbeiten','support','lizenz']
labels={'de':['Übersicht','Tuner','Funktionen','Entwicklungsstand','Demo & Werkbank','Zwei Wege','Architektur','Fahrplan','Mitarbeiten','Kaffeekasse','Lizenz'],'en':['Overview','Tuner','Features','Development status','Demo & bench','Two paths','Architecture','Roadmap','Contributing','Coffee fund','License']}
docs={'BMW.md':('bmw','BMW & M54','BMW & M54'),'Frei.md':('frei','Andere Motoren','Other engines'),'Hardware.md':('hardware','Hardware & Pinbelegung','Hardware & pinout'),'Vergleich.md':('vergleich','ECU-Vergleich','ECU comparison')}
def convert(s,folder,lang):
    s=re.sub(r'^\[← Startseite\].*\n','',s,flags=re.M)
    s=s.replace('> [!WARNING]\n','> **'+('Hinweis' if lang=='de' else 'Warning')+'**\n>\n').replace('> [!CAUTION]\n','> **'+('Achtung' if lang=='de' else 'Caution')+'**\n>\n')
    t=subprocess.run(['pandoc','-f','gfm','-t','html5','--wrap=none','--no-highlight'],input=s,text=True,capture_output=True,check=True).stdout
    def href(m):
        v=html.unescape(m[1])
        if v.startswith(('https://','http://','mailto:','#')):return m[0]
        path,_,frag=v.partition('#')
        p=posixpath.normpath(posixpath.join(folder,path))
        name=path.rsplit('/',1)[-1]
        if name in docs:return 'href="#'+docs[name][0]+'"'
        if name=='Funktionen.md':return 'href="#funktionen"'
        if name in ('README.md','README.en.md'):return 'href="#home"'
        if name in ('MS45.2_Abbild_bauen.html','Anleitung.html'):return 'href="'+p+('#'+frag if frag else '')+'"'
        if name=='MS45.2_Tuner_Windows.zip':return 'href="'+p+'" download'
        mode='blob' if pathlib.PurePosixPath(p).suffix else 'tree'
        return 'href="'+REPO+'/'+mode+'/main/'+p+('#'+frag if frag else '')+'"'
    t=re.sub(r'href="([^"]+)"',href,t)
    t=re.sub(r'<table[\s\S]*?</table>',lambda m:'<div class="table-wrap">'+m[0]+'</div>',t)
    return t
def article(key,label,lang,body):
    i=iter(range(1000))
    def heading(m):
        return m[1]+f'{lang}-{key}-{next(i)}" data-anchor="s'+str(int(m.group(2).split('-')[-1]) if m.group(2).split('-')[-1].isdigit() else 0)+'"'
    # Stable positional anchors across paired translations, unique IDs per language.
    j=iter(range(1,1000))
    def h(m):
        n=next(j);return m[1]+f'id="{lang}-{key}-s{n}" data-anchor="s{n}"'
    body=re.sub(r'(<h[23]\s+)id="[^"]+"',h,body)
    return f'<article class="article" data-page="{key}" data-title="{html.escape(label)}"'+('' if key=='home' else ' hidden')+'><div class="breadcrumb"><a href="#home">Wiki</a> / '+html.escape(label)+'</div>'+body+'</article>'
def view(lang):
    en=lang=='en'; names=dict(zip(pages,labels[lang])); names.update({k:v[2 if en else 1] for v in docs.values() for k in [v[0]]})
    f=R/('README.en.md' if en else 'README.md')
    blocks=re.split(r'^## (.+)$',f.read_text(),flags=re.M)
    assert len(blocks[1::2])==len(pages)
    content={k:convert(body,'',lang) for k,body in zip(pages,blocks[2::2])}
    def nav(keys):return ''.join(f'<a href="#{k}" data-page="{k}">{names[k]}</a>' for k in keys)
    header=f'<header class="top"><button class="menu" aria-label="{ "Open navigation" if en else "Navigation öffnen"}" aria-expanded="false">{ "Menu" if en else "Menü"}</button><a class="wordmark" href="#home">MS45.<span>2</span><small>WIKI</small></a><div class="search"><input type="search" placeholder="{ "Search documentation…" if en else "Dokumentation durchsuchen…"}" aria-label="{ "Search documentation" if en else "Dokumentation durchsuchen"}"><span class="key">/</span><div class="search-results" hidden></div></div><div class="languages" role="group" aria-label="{ "Language" if en else "Sprache"}"><button data-set-lang="de" lang="de">DE</button><button data-set-lang="en" lang="en">EN</button></div><a class="git" href="{REPO}">GitHub ↗</a></header>'
    sidebar='<aside class="sidebar"><nav aria-label="Wiki"><h2>'+('Getting started' if en else 'Einstieg')+'</h2>'+nav(['home','tuner','ausprobieren','bmw','frei'])+'<h2>'+('Engineering' if en else 'Technik')+'</h2>'+nav(['funktionen','hardware','aufbau','vergleich'])+'<h2>'+('Development' if en else 'Entwicklung')+'</h2>'+nav(['stand','fahrplan','mitarbeiten','support','lizenz'])+'</nav><p class="sidebar-note">'+('Experimental firmware · hardware tests pending' if en else 'Experimentelle Firmware · Hardwaretests ausstehend')+'</p></aside>'
    suffix='-en' if en else ''
    home='<section class="hero full"><img src="assets/evolution.svg" alt="MS45.1 → MS45.2 · Universal Programmable Engine Management"><div class="hero-copy"><div><h1>OEM hardware. Your engine.</h1><p>'+('Standalone firmware and its own tuner for the Siemens MS45.1.' if en else 'Freiprogrammierbare Motorsteuerung auf Basis der Siemens MS45.1.')+'</p></div><a href="#tuner">'+('Explore the tuner' if en else 'Tuner entdecken')+' →</a></div></section>'
    home+='<div class="warning"><p><strong>'+('Experimental firmware – no hardware validation.' if en else 'Experimentell – keine Hardwarevalidierung.')+'</strong> '+('Model and emulator tests only; no verified engine calibration. Not for road use.' if en else 'Nur Modell und Emulator; keine erprobte Motorabstimmung. Nicht für den Straßenverkehr.')+' <a href="'+REPO+'/blob/main/HAFTUNG.md">'+('Liability & use' if en else 'Haftung & Einsatz')+'</a></p></div>'+content['home']
    home+=f'<h2 id="tuner">{ "Meet the tuner" if en else "Der Tuner"}</h2><a href="#tuner"><img class="tuner-shot" src="assets/tuner-3d{suffix}.png" alt="MS45.2 Tuner – 3D map"></a><p><a class="cta" href="#tuner">{ "Screenshots & workflow" if en else "Screenshots & Bedienung"} →</a><a href="#ausprobieren">{ "Try demo" if en else "Demo ausprobieren"} →</a></p>'
    home+='<h2 id="numbers">'+('Version 32 at a glance' if en else 'Version 32 auf einen Blick')+'</h2><p class="facts"><span>521 '+('settings' if en else 'Einstellungen')+'</span><span>154 '+('live values' if en else 'Messwerte')+'</span><span>27 '+('firing orders' if en else 'Zündfolgen')+'</span><span>49 DTC</span><span>1235 '+('reported checks' if en else 'gemeldete Prüfungen')+'</span></p>'
    home+='<h2 id="projects">'+('Your next project' if en else 'Dein nächstes Projekt')+'</h2><p>'+('Concepts for future experiments, not validated builds.' if en else 'Ideen für künftige Experimente, keine erprobten Umbauten.')+'</p><div class="projects">'
    for name,key,de,eng in [('turbo','bmw','M54-Turbo-Konzept','M54 turbo concept'),('swap','frei','Individuelle Motorumbauten','Custom engine swaps'),('race','funktionen','Motorsport-Konzepte','Motorsport concepts'),('bench','stand','Firmware & Messaufbau','Firmware & bench testing')]:
        home+=f'<a href="#{key}"><img src="assets/presentation/project-{name}.svg" alt="{eng if en else de}"><span>{eng if en else de}</span></a>'
    home+='</div><h2 id="features">'+('Explore the firmware' if en else 'Firmware entdecken')+'</h2><div class="features">'
    for name in ['trigger','boost','launch','flex','can','tuning']:
        home+=f'<a href="#funktionen"><img src="assets/presentation/{"en/" if en else ""}feature-{name}.svg" alt="{name}"></a>'
    home+='</div><p><a href="#funktionen">'+('All features' if en else 'Alle Funktionen')+' →</a></p>'
    articles=[article('home',names['home'],lang,home)]
    for k in pages[1:]:
        articles.append(article(k,names[k],lang,'<h1>'+names[k]+'</h1>'+content[k]))
    for filename,(k,de,eng) in docs.items():
        folder='docs/en' if en else 'docs'
        articles.append(article(k,names[k],lang,convert((R/folder/filename).read_text(),folder,lang)))
    footer=f'<footer class="pagefooter">MS45.2 · {"Independent development project" if en else "Unabhängiges Entwicklungsprojekt"} · <a href="{REPO}">Repository</a></footer>'
    return '<div class="language-view" data-lang="'+lang+'" lang="'+lang+'">'+header+'<div class="layout">'+sidebar+'<main class="workspace">'+''.join(articles)+footer+'</main><aside class="toc" aria-label="Contents"></aside></div></div>'
doc='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="MS45.2 experimental standalone engine management: documentation, tuner, development and hardware."><title>MS45.2 Wiki</title><script>'+ (W/'language.js').read_text()+'</script><style>'+(W/'style.css').read_text()+'</style></head><body>'+view('de')+view('en')+'<script>'+(W/'app.js').read_text()+'</script></body></html>'
(R/'index.html').write_text(doc)
