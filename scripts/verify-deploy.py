"""Re-read the live pages after a deploy and report the version actually served.

Fails loudly when the site does not serve the version this run deployed, so a stale
or superseded deployment is caught by the workflow instead of by a person reloading.

It checks the version text AND the Windows button's own href: the button links straight
at the versioned asset, so a page can show the right number and still hand out the old
build. Both pages must point at the exact release asset this run deployed.
"""
import argparse,json,re,sys,time,urllib.request
PAGES=('downloads.html','index.html')
def fetch(url,timeout=30):
 req=urllib.request.Request(url,headers={'Cache-Control':'no-cache','Pragma':'no-cache','User-Agent':'zaman-deploy-verify'})
 return urllib.request.urlopen(req,timeout=timeout).read().decode('utf-8','replace')
def class_texts(html,cls):
 pattern=r'<[^>]*class="[^"<>]*\b'+re.escape(cls)+r'\b[^"<>]*"[^>]*>([^<>]*)<'
 return [t.strip() for t in re.findall(pattern,html)]
def download_links(html):
 pattern=r'href="(https://github\.com/[^"]*?/releases/download/[^"]*ZamanGames-Windows[^"]*\.zip)"'
 return sorted(set(re.findall(pattern,html)))
def expected_windows_url(version):
 return ('https://github.com/ZamanGame/zamangames-releases/releases/download/v'+version
         +'/ZamanGames-Windows-v'+version+'.zip')
def served(base,stamp):
 out={}
 for page in PAGES:
  path='/'+page if page!='index.html' else '/'
  html=fetch(base+path+('?verify='+stamp if '?' not in path else '&verify='+stamp))
  out[page]={'windows':class_texts(html,'js-win-ver'),'android':class_texts(html,'js-android-ver'),
              'win_link':download_links(html)}
 return out
def mismatches(found,versions):
 bad=[]
 for page,marks in found.items():
  for platform in ('windows','android'):
   if platform not in versions:continue
   seen=marks.get(platform) or []
   if not seen:bad.append(page+' has no '+platform+' version marker')
   elif any(v!=versions[platform] for v in seen):bad.append(page+' '+platform+' shows '+', '.join(seen)+', deployed '+versions[platform])
  if 'windows' in versions:
   want=expected_windows_url(versions['windows']);links=marks.get('win_link') or []
   if not links:bad.append(page+' has no Windows download link')
   elif any(l!=want for l in links):bad.append(page+' Windows button downloads '+', '.join(links)+', expected '+want)
 return bad
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--expected-file',required=True)
 ap.add_argument('--base-url',default='https://zamangame.github.io')
 ap.add_argument('--attempts',type=int,default=40)
 ap.add_argument('--delay',type=int,default=15)
 a=ap.parse_args()
 expected=json.loads(open(a.expected_file,encoding='utf-8').read())
 versions=expected['versions'];pinned=expected.get('pinned_tag')
 last={}
 for i in range(max(1,a.attempts)):
  try:found=served(a.base_url.rstrip('/'),str(int(time.time())))
  except Exception as e:found={'error':str(e)}
  last=found
  print('attempt '+str(i+1)+': '+json.dumps(found,ensure_ascii=False))
  if 'error' not in found:
   bad=mismatches(found,versions)
   if not bad:
    print('OK: live pages serve '+', '.join(k+' '+v for k,v in versions.items())+(' | triggered by '+pinned if pinned else ''))
    return 0
   print('not yet: '+'; '.join(bad)+' (Pages can take a few minutes to publish; still waiting)')
  if i<a.attempts-1:time.sleep(a.delay)
 print('FAILED: live pages do not serve the deployed version. Deployed '+json.dumps(versions,ensure_ascii=False)+(' | triggered by '+pinned if pinned else '')+'. Last seen: '+json.dumps(last,ensure_ascii=False))
 return 1
if __name__=='__main__':sys.exit(main())
