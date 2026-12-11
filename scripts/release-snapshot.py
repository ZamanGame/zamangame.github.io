"""Build a platform-only snapshot and matching static HTML in one deployment.

The version deployed is never guessed from "the latest release" at run time when a
release triggered the run: it is the tag that triggered it (dispatch payload, or the
newest published release event of the releases repo), waited for until GitHub shows
it as published, and pinned for its platform. Anything else fails loudly.
"""
import argparse,datetime,json,os,re,sys,time,urllib.request
from pathlib import Path
REPO='ZamanGame/zamangames-releases'
RULES={
 'windows':(r'^v\d+\.\d+\.\d+$',r'^ZamanGames-Windows-v[\d.]+\.zip$'),
 'android':(r'^android-\d+\.\d+\.\d+(?:-alpha|-beta)?$',r'^zamangames-[\d.]+(?:-alpha|-beta)?\.apk$'),
 # 2026-12-08: the Linux line was retagged from linux-<ver>-linux.<n> to v<ver>-linux.<n>;
 # both spellings stay accepted so a retag can never leave a platform unmatched again.
 'linux':(r'^(?:v\d+\.\d+\.\d+-linux\.\d+|linux-\d)',r'\.AppImage$'),
 'converter':(r'^converter-\d',r'^ZamanGamesConverter-portable-[\d.]+\.zip$')}
STRIP=re.compile(r'^(?:v|android-|linux-|converter-)')
BLOCK=re.compile(r'test|nightly|debug|rc',re.I)
# The Windows card's "new in" paragraph is never hand-maintained: it is rebuilt from the
# release notes published with the release, so a new release updates it by itself.
NOTES=Path('assets/win-notes.json')
SKIP_NOTE=re.compile(r'متعملش|مش متجرب|not tested|محتاج تجربتك',re.I)
LATIN=re.compile(r'[A-Za-z][A-Za-z0-9.+#_-]*')
WIN_NOTES=re.compile(r'<p class="js-win-new".*?</p>',re.S)

def version_of(tag):
 return STRIP.sub('',tag)

def platform_for_tag(tag):
 for kind,(tag_re,asset) in RULES.items():
  if re.search(tag_re,tag):return kind
 raise ValueError('Tag does not match any platform: '+tag)

def publishable(r):
 return not r.get('draft') and not BLOCK.search(r['tag_name'])

def valid(kind,releases):
 tag_re,asset=RULES[kind]
 return [r for r in releases if publishable(r) and re.search(tag_re,r['tag_name']) and any(re.search(asset,a['name']) for a in r.get('assets',[]))]

def select(releases,pinned_tag=None):
 """Pick one release per platform. pinned_tag forces that exact release for its platform."""
 pinned_platform=platform_for_tag(pinned_tag) if pinned_tag else None
 result=[]
 for kind in RULES:
  if kind==pinned_platform:
   candidates=[r for r in valid(kind,releases) if r['tag_name']==pinned_tag]
   if not candidates:raise ValueError('Triggering release is not published yet or has no asset for '+kind+': '+pinned_tag)
  else:
   candidates=valid(kind,releases)
   if not candidates:raise ValueError('Missing platform: '+kind)
  r=max(candidates,key=lambda r:tuple(map(int,re.findall(r'\d+',r['tag_name']))))
  result.append({k:r[k] for k in ['tag_name','draft','prerelease','html_url','assets','body']})
 for r in result:r['assets']=[{k:a.get(k) for k in ['name','size','browser_download_url','digest']} for a in r['assets']]
 return result

def assert_pinned(selected,pinned_tag):
 """Fail loudly when the build is not the release that triggered the run."""
 if not pinned_tag:return
 kind=platform_for_tag(pinned_tag)
 got=dict(zip(RULES,(r['tag_name'] for r in selected)))[kind]
 if got!=pinned_tag:raise ValueError('Refusing to deploy '+got+' while '+pinned_tag+' triggered this run')

def versions_by_platform(selected):
 return dict(zip(RULES,(version_of(r['tag_name']) for r in selected)))

def touch_sitemap(pages=('/','/downloads.html'),day=None):
 """Keep the sitemap honest: the pages this run rewrote get today's date in Cairo."""
 if not day:
  try:
   from zoneinfo import ZoneInfo
   day=datetime.datetime.now(ZoneInfo('Africa/Cairo')).date().isoformat()
  except Exception:day=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
 p=Path('sitemap.xml')
 if not p.exists():return
 s=p.read_text(encoding='utf-8')
 for path in pages:
  loc='https://zamangame.github.io'+path
  s=re.sub(r'(<loc>'+re.escape(loc)+r'</loc>\s*<lastmod>)[^<]*(</lastmod>)',lambda m:m[1]+day+m[2],s)
 p.write_text(s,encoding='utf-8')

def published(selected):
 """The snapshot that goes into assets/releases.json: release notes stay out of it."""
 return [{k:v for k,v in r.items() if k!='body'} for r in selected]

def bidi(s):
 """Wrap Latin words so an Arabic line keeps its direction."""
 return LATIN.sub(lambda m:'<bdi dir="ltr">'+m.group(0)+'</bdi>',s)

def notes_override(version,path=NOTES):
 """Hand-written card lines for one version, when the release notes need shortening."""
 try:data=json.loads(Path(path).read_text(encoding='utf-8'))
 except (OSError,ValueError):return []
 return [str(l).strip() for l in (data.get(version) or []) if str(l).strip()]

def notes_from_body(body):
 """Card lines taken from the release notes themselves: the section headings, minus anything about what was not tested."""
 out=[]
 for line in (body or '').splitlines():
  m=re.match(r'^#{2,4}\s+(.+?)\s*$',line)
  if not m:continue
  title=m.group(1).strip()
  if re.match(r'^v?\d+\.\d+',title):continue
  if SKIP_NOTE.search(title):continue
  # Only the Arabic half belongs on an Arabic card: the English section repeats the same headings.
  if not re.search(r'[\u0600-\u06FF]',title):continue
  # Section labels are not features ("الفحص", "Checks").
  if re.match(r'^(الفحص|فحص|checks?)$',title,re.I):continue
  out.append(bidi(title))
 return out

def win_notes(version,body):
 """The "new in" lines for the Windows card: the hand-written file first, then the release notes."""
 return notes_override(version) or notes_from_body(body)

def win_notes_html(version,lines):
 """The whole js-win-new paragraph, hidden when a release carries no notes so no older text survives it."""
 if not lines:return '<p class="js-win-new" style="display:none"></p>'
 label='الجديد في <bdi dir="ltr">.'+str(version).split('.')[-1]+'</bdi>:'
 return '<p class="js-win-new" style="font-size:13.5px">'+label+''.join('<br>'+l for l in lines)+'</p>'

def assert_built(versions,pages=('index.html','downloads.html')):
 """Fail before the deploy step when the generated pages do not carry the version we mean to publish."""
 missing=[]
 for page in pages:
  text=Path(page).read_text()
  for kind,marker in (('windows','js-win-ver'),('android','js-android-ver')):
   if kind not in versions:continue
   found=[t.strip() for t in re.findall(r'<[^>]*class="[^"<>]*\b'+marker+r'\b[^"<>]*"[^>]*>([^<>]*)<',text)]
   if not found or any(t!=versions[kind] for t in found):missing.append(page+' '+kind)
 if missing:raise SystemExit('Refusing to deploy: the generated pages do not carry the version being published ('+', '.join(missing)+').')

def stale_platforms(built,current):
 """Platforms where a newer release than the built one already exists."""
 out=[]
 for kind in RULES:
  if kind in built and kind in current:
   if tuple(map(int,re.findall(r'\d+',current[kind])))>tuple(map(int,re.findall(r'\d+',built[kind]))):out.append(kind)
 return out

def _get(url,token):
 req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'})
 return json.load(urllib.request.urlopen(req,timeout=30))

def fetch_releases(token,repo=REPO):
 releases=[]
 for page in range(1,51):
  batch=_get(f'https://api.github.com/repos/{repo}/releases?per_page=100&page={page}',token)
  assert isinstance(batch,list)
  releases.extend(batch)
  if len(batch)<100:break
 else:raise ValueError('Pagination limit reached')
 return releases

def recent_release_event_tag(token,window_minutes=30,repo=REPO):
 """Newest published release event of the releases repo, the release that triggered a dispatch."""
 cutoff=datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(minutes=window_minutes)
 for e in _get(f'https://api.github.com/repos/{repo}/events?per_page=50',token):
  if e.get('type')!='ReleaseEvent':continue
  payload=e.get('payload') or {}
  if payload.get('action')!='published':continue
  tag=(payload.get('release') or {}).get('tag_name')
  created=e.get('created_at')
  if not tag or not created:continue
  try:ts=datetime.datetime.fromisoformat(created.replace('Z','+00:00'))
  except ValueError:continue
  if ts>=cutoff:return tag
 return None

def wait_for_release(tag,token,attempts=20,delay=15):
 """Wait for the triggering release to become visible and published in the API."""
 for i in range(max(1,attempts)):
  releases=fetch_releases(token)
  if any(r['tag_name']==tag and publishable(r) for r in releases):return releases
  if i<attempts-1:time.sleep(delay)
 raise ValueError('Triggering release never became visible in the API: '+tag)

def replace_text(s,cls,value):
 return re.sub(r'(<(?:span|bdi)[^>]*class="[^"<>]*\b'+re.escape(cls)+r'\b[^"<>]*"[^>]*>)[^<>]*(</(?:span|bdi)>)',lambda m:m[1]+value+m[2],s)
def replace_link(s,cls,url):
 def change(m):return re.sub(r'href="[^"]*"','href="'+url+'"',m[0])
 return re.sub(r'<a\b[^>]*class="[^"<>]*\b'+re.escape(cls)+r'\b[^"<>]*"[^>]*>',change,s)
def update_html(s,releases):
 for kind,r in zip(RULES,releases):
  a=next(a for a in r['assets'] if re.search(RULES[kind][1],a['name']));v=version_of(r['tag_name'])
  ver,size,link={'windows':('js-win-ver','js-size','js-dl'),'android':('js-android-ver','js-android-size','js-android-dl'),'linux':('js-linux-ver','js-linux-size','js-linux-dl'),'converter':('js-conv-ver','js-conv-size','js-conv-dl')}[kind]
  mb=(str(round(a['size']/1000000,1)).rstrip('0').rstrip('.') if kind=='android' else str(int(a['size']/1000000+0.5)))+' ميجا'
  s=replace_text(s,ver,v);s=replace_text(s,size,mb);s=replace_link(s,link,a['browser_download_url'])
  if kind=='windows':
   s=replace_text(s,'js-ver','الإصدار '+v);s=replace_text(s,'js-ver-hero','آخر إصدار: '+v)
   sha=a.get('digest') or ''
   if sha.startswith('sha256:'):s=replace_text(s,'js-win-sha',sha[7:23]+'…')
   s=WIN_NOTES.sub(lambda m:win_notes_html(v,win_notes(v,r.get('body'))),s,count=1)
  if kind=='linux':
   tar=next((a for a in r['assets'] if a['name'].endswith('.tar.gz')),None)
   if tar:s=replace_text(s,'js-linux-tar-size',str(int(tar['size']/1000000+0.5))+' ميجا');s=replace_link(s,'js-linux-tar',tar['browser_download_url'])
  s=replace_link(s,{'windows':'js-win-page','linux':'js-linux-page','converter':'js-conv-page'}.get(kind,'unused'),r['html_url'])
 return s

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--event',default=os.environ.get('EVENT_NAME',''))
 ap.add_argument('--trigger-tag',default=os.environ.get('TRIGGER_TAG',''))
 ap.add_argument('--expected-file',default=os.environ.get('EXPECTED_FILE',''))
 ap.add_argument('--poll-attempts',type=int,default=20)
 ap.add_argument('--poll-delay',type=int,default=15)
 a=ap.parse_args()
 token=os.environ['GH_TOKEN']
 pinned=None
 if a.event=='repository_dispatch':
  pinned=(a.trigger_tag or '').strip() or None
  if not pinned:
   pinned=recent_release_event_tag(token)
   if not pinned:raise SystemExit('Cannot tell which release triggered this run: no tag in the dispatch payload and no published release event in the last 30 minutes. Refusing to deploy.')
  releases=wait_for_release(pinned,token,a.poll_attempts,a.poll_delay)
 else:
  releases=fetch_releases(token)
 selected=select(releases,pinned_tag=pinned)
 assert_pinned(selected,pinned)
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 Path('assets/releases.json').write_text(json.dumps({'generated_at':now,'releases':published(selected)},ensure_ascii=False))
 for filename in ['index.html','downloads.html']:
  p=Path(filename);p.write_text(update_html(p.read_text(),selected))
 touch_sitemap()
 built=versions_by_platform(selected)
 assert_built(built)
 if not pinned:
  stale=stale_platforms(built,versions_by_platform(select(fetch_releases(token))))
  if stale:raise SystemExit('Refusing to deploy a stale build: a newer release was published while this one was building ('+', '.join(stale)+'). The release-driven run deploys it.')
 expected={'pinned_tag':pinned,'versions':built}
 if a.expected_file:Path(a.expected_file).write_text(json.dumps(expected,ensure_ascii=False))
 print('Deploying '+', '.join(k+' '+v for k,v in built.items())+(' | pinned to '+pinned if pinned else ' | newest release'))
if __name__=='__main__':main()
