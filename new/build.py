#!/usr/bin/env python3
"""Builds the /new/ layout preview (index.html, previous.html) from ../previous_events.yml.
Run: python3 new/build.py. The home page's next-event cards and notices are written out below: edit them by hand."""
import glob, html, os, re, yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
e = lambda s: html.escape(s, quote=True)

NAV = [("Home", "/new/"), ("About", "/new/about.html"), ("Previous events", "/new/previous.html"),
       ("Blog", "https://medium.com/@transformgovtalks"), ("Videos", "https://www.youtube.com/@TransformGovTalks"),
       ("Audio", "https://sites.libsyn.com/534749"), ("Dashboard", "/new/dashboard.html")]
SOC = [("Email", "mailto:transformgovtalks@gmail.com", "email"), ("Bluesky", "https://bsky.app/profile/transformgovtalks.bsky.social", "bluesky"),
       ("Facebook", "https://www.facebook.com/profile.php?id=61557565844725", "facebook"), ("LinkedIn", "https://www.linkedin.com/company/transformgov-talks/about/", "linkedin"),
       ("Mastodon", "https://mastodon.social/@transformgovtalks", "mastodon")]
SPONS = [("dxw", "https://www.dxw.com/", "DXW.png"), ("GovCamp", "https://ukgovcamp.com", "GovCamp.png"), ("Public Digital", "https://public.digital/", "PD.png"),
         ("TPXimpact", "https://tpximpact.com/", "TPX.png"), ("Holistic Agility", "https://holisticagility.com/", "HA.png"), ("Ceva Global", "http://www.cevaglobal.co/", "Ceva.png"),
         ("State of the Future", "https://sotf.org.uk/", "SotF.png"), ("Agile", "https://agile.co.uk/", "Agile.png")]
LABEL = {"blog": "Blog", "youtube": "Video", "spotify": "Spotify", "apple podcasts": "Apple Podcasts"}
ext = lambda u: "" if u.startswith(("/", "mailto")) else " target=_blank rel=noopener"

SHELL = '''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>@@TITLE@@ (layout preview)</title>
<link rel="stylesheet" href="/new/new.css?v=@@V@@"><link rel="icon" type="image/png" href="/images/logo.png"></head>
<body><div class="wrap">
<aside class="side">
 <div class="bar"><a class="brand" href="/new/"><img src="/images/logo.png" alt="">TransformGov Talks</a>
  <button class="burger" id="burger" aria-label="Menu" aria-controls="panel" aria-expanded="false"><b></b><b></b><b></b></button></div>
 <a class="brand" href="/new/"><img src="/images/logo.png" alt="">TransformGov Talks</a>
 <div class="panel" id="panel" style="display:contents">
  <nav class="menu" aria-label="Main">@@MENU@@</nav>
  <a class="btn" href="https://transformgov-talks.ck.page/b6dac7cdd5" target="_blank" rel="noopener">Newsletter</a>
  <a class="advert" href="https://www.ukgovcamp.com/" target="_blank" rel="noopener">
   <img src="/new/ukgc27-logo.png" alt="The UKGovCamp 2027 logo: a blue and red fireball with a Manchester worker bee in the middle.">
   <span><b>UKGovCamp 2027</b><small>Saturday 16 January, Manchester Central</small><u>Find out more</u></span></a>
  <div class="grow"></div>
  <ul class="soc">@@SOC@@</ul>
 </div>
</aside>
<main>
 <div class="preview">Layout preview. This isn't the live site: <a href="/">go to the current page</a>.</div>
@@BODY@@
 <footer><ul><li><a href="https://transforgov-talks.myspreadshop.co.uk/all" target="_blank" rel="noopener">Merch</a></li><li><a href="mailto:transformgovtalks@gmail.com">Volunteer</a></li><li><a href="https://www.transformgov.org.uk/resources/poster.pdf" target="_blank" rel="noopener">Download a poster</a></li><li><a href="/coc.shtml">Code of Conduct</a></li><li><a href="/privacy.shtml">Privacy Policy</a></li><li><a href="/inclusion.shtml">Inclusion Statement</a></li></ul>
 <p>© <span id="year"></span> TransformGov Talks · Made with 🍕 &amp; good people!</p></footer>
</main></div>
<script>
document.getElementById('year').textContent=new Date().getFullYear();
(()=>{const b=document.getElementById('burger'),p=document.getElementById('panel'),m=matchMedia('(max-width:960px)');
function sync(){if(m.matches){p.style.display='';p.classList.remove('open');b.setAttribute('aria-expanded','false')}else{p.style.display='contents'}}
b.addEventListener('click',()=>{const o=p.classList.toggle('open');b.setAttribute('aria-expanded',String(o))});
m.addEventListener('change',sync);sync()})();
</script></body></html>
'''

def page(title, active, body):
    menu = "".join(f'<a class="nav{" on" if u == active else ""}" href="{u}"{ext(u)}>{n}</a>' for n, u in NAV)
    soc = "".join(f'<li><a href="{u}" aria-label="{n}"{ext(u)}><img src="/images/icons/{i}.svg" alt=""></a></li>' for n, u, i in SOC)
    return SHELL.replace("@@TITLE@@", e(title)).replace("@@MENU@@", menu).replace("@@SOC@@", soc).replace("@@BODY@@", body).replace("@@V@@", str(int(os.path.getmtime(os.path.join(HERE, "new.css")))))

events = yaml.safe_load(open(os.path.join(ROOT, "previous_events.yml")))["events"]
photos = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "images", "20??-??-*.jpg")))

def event_photos(ev):
    """Speaker photos named YYYY-MM-first-last.jpg whose name words all appear in one of the event's items."""
    mon = {m: f"{i+1:02d}" for i, m in enumerate("January February March April May June July August September October November December".split())}
    m = re.match(r"(\w+) (\d{4})", ev["month"]); pre = f"{m.group(2)}-{mon.get(m.group(1), '00')}-" if m else "@"
    text = " ".join(ev["items"]).lower().replace("-", " ")
    out = []
    for f in photos:
        if f.startswith(pre) and all(w in text for w in f[len(pre):-4].split("-")):
            out.append(f)
    return out

def event_row(ev, thumbs=True):
    items = "".join(f"<li>{e(i)}</li>" for i in ev["items"])
    links = "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{LABEL.get(k, k)}</a>' for k, u in ev.get("links", {}).items())
    pics = "".join(f'<img src="/images/{p}" alt="" loading="lazy">' for p in event_photos(ev)[:4]) if thumbs else ""
    return f'<div class="ev"><div class="when"><b>{e(re.sub(r"\s*\([^)]*\)\s*$", "", ev["month"]))}</b><div class="pics">{pics}</div></div><div><ul>{items}</ul><div class="links">{links}</div></div></div>\n'

# ---------------------------------------------------------------- home
LONDON = '''<section class="up" aria-label="Next event"><div class="cal"><small>JAN</small><b>27</b><small>6pm</small></div>
  <div><h2>Our January London event</h2><p>Presentations hosted by <b>State of the Future</b>. Two exciting speakers to be announced soon!</p><p>Streamed <a href="https://meet.google.com/uxj-ckeb-vpr" target="_blank" rel="noopener">here</a>, followed by pizza, drinks and an opportunity to meet fellow government transformers.</p></div>
  <a class="btn" href="https://luma.com/nskawzs5" target="_blank" rel="noopener">Register now!</a></section>'''
CYMRU = '''<section class="up" aria-label="Next event, Cardiff"><div class="cal"><small>JAN</small><b>28</b><small>5:30pm</small></div>
  <div><h2>TransformGov Talks Cymru, Cardiff</h2><p>Hosted by <a href="https://www.transform.wales/" target="_blank" rel="noopener">Transform Wales</a> at Digital Health and Care Wales, 21 Cowbridge Rd E. Three professionals working in or with government in Wales, then Q&amp;A, networking and pizza.</p>
  <ul class="spk"><li><b>Monika Swiatek</b>, Principal Service Designer at Public Health Wales</li><li><b>Joshua Hunt</b>, Head of Agile Delivery (Community and Mental Health) at Digital Health and Care Wales</li><li><b>Tim Smith</b>, Business manager for Powys Living Well Service at Powys Teaching Health Board</li></ul>
  <p>In-person start is 5:30pm with free pizza. The <a href="https://meet.google.com/cyd-yeru-bzs" target="_blank" rel="noopener">livestream</a> begins at 6pm.</p></div>
  <a class="btn" href="https://luma.com/37mhg0zv" target="_blank" rel="noopener">Register now!</a></section>'''
HOME = f'''
 <h1>TransformGov Talks: Innovating <span>Together</span></h1>
 <p class="lead">We provide a space to meet for people who care about making government work better, whether they're inside or outside the public sector.</p>
 <p class="lead">Each monthly meet-up features presentations and discussions about innovation in the public sector or great examples of impactful delivery of policy or services. This is followed by plenty of time to chat after, with free pizza! 🍕🍕🍕</p>
 {LONDON}
 {CYMRU}
 <section class="notice"><p><b>We'd love your feedback!</b> Please <a href="https://forms.gle/EV13pWuAjrZJKRWd6" target="_blank" rel="noopener">fill in our short survey</a> to tell us what's working, what isn't and what you'd like next. It takes about five minutes and every question is optional.</p>
  <p><b>Can you help?</b> We'd like to speak to anyone in the Cabinet Office Constitution Group. If you can put us in touch with someone there, please <a href="mailto:transformgovtalks@gmail.com">email us</a>.</p></section>
 <h2 class="sec">Previous events</h2>
{"".join(event_row(x) for x in events[:3])} <a class="more" href="/new/previous.html">All previous events →</a>
 <div class="two"><div><h2 class="sec" style="margin-top:0">Watch our latest video</h2><iframe class="video" src="https://www.youtube.com/embed/j66DuVim06Q" title="TransformGov Talks, December 2026" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>
  <div class="card" style="align-self:end"><h2>Sign up to our newsletter</h2><p>Monthly, short, and the first to know about each event.</p><a class="btn" href="https://transformgov-talks.kit.com/b6dac7cdd5" target="_blank" rel="noopener">Newsletter</a></div></div>
 <h2 class="sec">Kindly sponsored by</h2><div class="spons">{"".join(f'<a href="{u}" target="_blank" rel="noopener"><img src="/images/sponsors/{f}" alt="{n}"></a>' for n, u, f in SPONS)}</div>'''
open(os.path.join(HERE, "index.html"), "w").write(page("TransformGov Talks", "/new/", HOME))

# ---------------------------------------------------------------- previous events
years, body = [], ""
for ev in events:
    y = re.search(r"\d{4}", ev["month"]).group(0)
    if y not in years:
        years.append(y); body += f'<h2 class="sec year">{y}</h2>\n'
    body += event_row(ev)
PREV = f'''
 <h1>Previous events</h1>
 <p class="lead">{len(events)} events since October 2024, with the talks, blog posts, videos and podcasts.</p>
{body}'''
open(os.path.join(HERE, "previous.html"), "w").write(page("Previous events · TransformGov Talks", "/new/previous.html", PREV))

# ---------------------------------------------------------------- about (people and text are read from ../about.shtml)
src = open(os.path.join(ROOT, "about.shtml"), encoding="utf-8").read()
strip = lambda t: re.sub(r"\s+", " ", t).strip()
intro = src[src.index("About TransformGov Talks"):src.index("Who we are")]
intro_ps = [strip(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", intro, re.S)]
cardlist = []
for art in re.findall(r"<article.*?</article>", src, re.S):
    img = re.search(r'<img src="([^"]+)" alt="([^"]*)"', art)
    name = strip(re.search(r"<h2[^>]*>(.*?)</h2>", art, re.S).group(1))
    role = strip(re.search(r'<p class="[^"]*opacity-80[^"]*">(.*?)</p>', art, re.S).group(1))
    body = art[art.index("</div>", art.index("opacity-80")) + 6:art.index("<!-- Links")]
    paras = [strip(re.sub(r"<[^>]+>", "", x)) for x in re.findall(r"<p[^>]*>(.*?)(?=</p>|<p|$)", body, re.S | re.I)]
    paras = [x for x in paras if x]
    links = "".join(f'<a href="{e(h.strip())}"{ext(h.strip())}><img src="{ic}" alt="">{lab}</a>'
                    for h, ic, lab in re.findall(r'<a href="([^"]+)"[^>]*>\s*<img src="([^"]+)"[^>]*>\s*([^<]+?)\s*</a>', art))
    cardlist.append((name, f'<article class="person"><div class="who"><img src="{e(img.group(1))}" alt="{e(img.group(2))}"><div><h3>{e(name)}</h3><p>{e(role)}</p></div></div>'
              + "".join(f"<p>{x}</p>" for x in paras) + f'<div class="plinks">{links}</div></article>\n'))
# order on this page: Jeffrey and Linda swapped relative to the live About page
names = [n for n, _ in cardlist]
i, j = (next(k for k, n in enumerate(names) if n.startswith(w)) for w in ("Jeffrey", "Linda"))
cardlist[i], cardlist[j] = cardlist[j], cardlist[i]
cards = "".join(h for _, h in cardlist)
ABOUT = f'''
 <h1>About TransformGov Talks</h1>
 <p class="lead big">{intro_ps[0]}</p>
 {"".join(f'<p class="lead">{x}</p>' for x in intro_ps[1:])}
 <h2 class="sec">Who we are</h2>
 <div class="people">{cards}</div>'''
open(os.path.join(HERE, "about.html"), "w").write(page("About · TransformGov Talks", "/new/about.html", ABOUT))

# ---------------------------------------------------------------- dashboard (sections and scripts are read from ../dashboard.shtml)
dsrc = open(os.path.join(ROOT, "dashboard.shtml"), encoding="utf-8").read()
mains = dsrc[dsrc.index("<main"):dsrc.index("</main>")]
mains = mains[mains.index(">") + 1:]
mains = re.sub(r"<section[^>]*>\s*<h1[^>]*>Dashboard</h1>\s*</section>", "", mains)      # our page has its own heading
tail = dsrc[dsrc.index("</main>"):]
scripts = "\n".join(re.findall(r"<script>.*?</script>", tail, re.S)).replace("34,108,87", "92,126,28")
DASH = f'''
 <h1>Dashboard</h1>
 <p class="lead">Registrations, mailing list, YouTube and podcast numbers. Live data, same as the current dashboard.</p>
 <div class="dash">{mains}</div>
 <script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
 {scripts}'''
open(os.path.join(HERE, "dashboard.html"), "w").write(page("Dashboard · TransformGov Talks", "/new/dashboard.html", DASH))
print("built", len(events), "events,", cards.count("<article"), "people")
