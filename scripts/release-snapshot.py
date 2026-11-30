"""Build a platform-only snapshot and matching static HTML in one deployment."""
import datetime,json,os,re,urllib.request
from pathlib import Path
REPO='ZamanGame/zamangames-releases'
RULES={
 'windows':(r'^v\d+\.\d+\.\d+$',r'^ZamanGames-Windows-v[\d.]+\.zip$'),
 'android':(r'^android-\d+\.\d+\.\d+(?:-alpha|-beta)?$',r'^zamangames-[\d.]+(?:-alpha|-beta)?\.apk$'),
 'linux':(r'^linux-\d',r'\.AppImage$'),
 'converter':(r'^converter-\d',r'^ZamanGamesConverter-portable-[\d.]+\.zip$')}
def select(releases):
 result=[]
 for kind,(tag,asset) in RULES.items():
  valid=[r for r in releases if not r.get('draft') and not re.search(r'test|nightly|debug|rc',r['tag_name'],re.I) and re.search(tag,r['tag_name']) and any(re.search(asset,a['name']) for a in r.get('assets',[]))]
  if not valid:raise ValueError('Missing platform: '+kind)
  r=max(valid,key=lambda r:tuple(map(int,re.findall(r'\d+',r['tag_name']))))
  result.append({k:r[k] for k in ['tag_name','draft','prerelease','html_url','assets']})
 for r in result:r['assets']=[{k:a[k] for k in ['name','size','browser_download_url']} for a in r['assets']]
 return result

def replace_text(s,cls,value):
 return re.sub(r'(<(?:span|bdi)[^>]*class="[^"<>]*\b'+re.escape(cls)+r'\b[^"<>]*"[^>]*>)[^<>]*(</(?:span|bdi)>)',lambda m:m[1]+value+m[2],s)
def replace_link(s,cls,url):
 def change(m):return re.sub(r'href="[^"]*"','href="'+url+'"',m[0])
 return re.sub(r'<a\b[^>]*class="[^"<>]*\b'+re.escape(cls)+r'\b[^"<>]*"[^>]*>',change,s)
def update_html(s,releases):
 for kind,r in zip(RULES,releases):
  a=next(a for a in r['assets'] if re.search(RULES[kind][1],a['name']));v=re.sub(r'^(?:v|android-|linux-|converter-)','',r['tag_name'])
  ver,size,link={'windows':('js-win-ver','js-size','js-dl'),'android':('js-android-ver','js-android-size','js-android-dl'),'linux':('js-linux-ver','js-linux-size','js-linux-dl'),'converter':('js-conv-ver','js-conv-size','js-conv-dl')}[kind]
  mb=(str(round(a['size']/1000000,1)).rstrip('0').rstrip('.') if kind=='android' else str(int(a['size']/1000000+0.5)))+' ميجا'
  s=replace_text(s,ver,v);s=replace_text(s,size,mb);s=replace_link(s,link,a['browser_download_url'])
  if kind=='windows':s=replace_text(s,'js-ver','الإصدار '+v);s=replace_text(s,'js-ver-hero','آخر إصدار: '+v)
  if kind=='linux':
   tar=next((a for a in r['assets'] if a['name'].endswith('.tar.gz')),None)
   if tar:s=replace_text(s,'js-linux-tar-size',str(int(tar['size']/1000000+0.5))+' ميجا');s=replace_link(s,'js-linux-tar',tar['browser_download_url'])
  s=replace_link(s,{'linux':'js-linux-page','converter':'js-conv-page'}.get(kind,'unused'),r['html_url'])
 return s

def main():
 releases=[]
 for page in range(1,51):
  req=urllib.request.Request(f'https://api.github.com/repos/{REPO}/releases?per_page=100&page={page}',headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
  batch=json.load(urllib.request.urlopen(req,timeout=30));assert isinstance(batch,list)
  releases.extend(batch)
  if len(batch)<100:break
 else:raise ValueError('Pagination limit reached')
 selected=select(releases)
 now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 Path('assets/releases.json').write_text(json.dumps({'generated_at':now,'releases':selected},ensure_ascii=False))
 for filename in ['index.html','downloads.html']:
  p=Path(filename);p.write_text(update_html(p.read_text(),selected))
if __name__=='__main__':main()
