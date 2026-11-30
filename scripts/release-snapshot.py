import json,urllib.request,os
req=urllib.request.Request('https://api.github.com/repos/ZamanGame/zamangames-releases/releases?per_page=100',headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
releases=json.load(urllib.request.urlopen(req))
assert isinstance(releases,list) and releases
safe=[{k:r[k] for k in ['tag_name','draft','prerelease','html_url','assets']} for r in releases if not r['draft']]
for r in safe:
 r['assets']=[{k:a[k] for k in ['name','size','browser_download_url']} for a in r['assets']]
with open('assets/releases.json','w') as f:json.dump(safe,f)
