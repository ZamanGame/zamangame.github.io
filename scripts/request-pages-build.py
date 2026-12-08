"""Ask GitHub Pages to rebuild the branch after the workflow committed to it.

A push made with the workflow's GITHUB_TOKEN does not start a Pages build by itself,
so the refresh job commits the new release values and then asks for the build through
the Pages API. Without this the branch would move and the served page would not.
"""
import json,os,sys,time,urllib.error,urllib.request
def request_build(token,repo,attempts=3,delay=10):
 for i in range(max(1,attempts)):
  req=urllib.request.Request('https://api.github.com/repos/'+repo+'/pages/builds',data=b'{}',method='POST',
   headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':'application/json','User-Agent':'zaman-pages-build'})
  try:
   with urllib.request.urlopen(req,timeout=30) as r:
    body=json.load(r);print('Pages build requested: '+str(body.get('status'))+' for '+str((body.get('commit') or '')[:7]));return True
  except urllib.error.HTTPError as e:
   text=e.read().decode('utf-8','replace')
   print('Pages build request failed: '+str(e.code)+' '+text[:200])
   if e.code in (403,404):raise SystemExit('Cannot request a Pages build ('+str(e.code)+'): the workflow token needs pages: write and Pages must serve a branch.')
  except Exception as e:
   print('Pages build request error: '+repr(e))
  if i<attempts-1:time.sleep(delay)
 raise SystemExit('GitHub Pages never accepted a build request')
def main():
 token=os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
 repo=os.environ.get('GITHUB_REPOSITORY','ZamanGame/zamangame.github.io')
 if not token:raise SystemExit('GH_TOKEN is required')
 request_build(token,repo)
if __name__=='__main__':main()
