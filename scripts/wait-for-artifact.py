"""Wait until the Pages artifact this run uploaded is really there, before deploying.

deploy-pages looks the artifact up through the Actions API. When that lookup runs
before the upload is indexed, it fails with "No artifacts named github-pages" even
though the upload succeeded. This step confirms the artifact (same id, same name,
non-zero size) is visible before deploy-pages runs, so a real problem fails here
with the true reason instead of a misleading message from the deploy step.
"""
import argparse,json,os,sys,time,urllib.request
def find_artifact(artifacts,name,artifact_id=None):
 for a in artifacts or []:
  if a.get('name')!=name:continue
  if artifact_id and str(a.get('id'))!=str(artifact_id):continue
  if a.get('expired'):continue
  if (a.get('size_in_bytes') or 0)<=0:continue
  return a
 return None
def list_artifacts(repo,run_id,token):
 req=urllib.request.Request(f'https://api.github.com/repos/{repo}/actions/runs/{run_id}/artifacts?per_page=100',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json'})
 return json.load(urllib.request.urlopen(req,timeout=30)).get('artifacts') or []
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--repo',default=os.environ.get('GITHUB_REPOSITORY',''))
 ap.add_argument('--run-id',default=os.environ.get('GITHUB_RUN_ID',''))
 ap.add_argument('--artifact-id',default=os.environ.get('ARTIFACT_ID',''))
 ap.add_argument('--name',default='github-pages')
 ap.add_argument('--attempts',type=int,default=12)
 ap.add_argument('--delay',type=int,default=10)
 a=ap.parse_args()
 token=os.environ.get('GH_TOKEN') or ''
 if not a.artifact_id.strip():
  print('FAILED: the upload step produced no artifact id, so nothing was built for this deploy.')
  return 1
 for i in range(max(1,a.attempts)):
  try:artifacts=list_artifacts(a.repo,a.run_id,token)
  except Exception as e:
   artifacts=[];print('attempt '+str(i+1)+': artifact list unavailable ('+str(e)+')')
  found=find_artifact(artifacts,a.name,a.artifact_id)
  if found:
   print('artifact '+a.name+' id '+str(found['id'])+' is present, '+str(found['size_in_bytes'])+' bytes')
   return 0
  if artifacts is not None and i+1<a.attempts:print('attempt '+str(i+1)+': '+a.name+' not indexed yet')
  if i<a.attempts-1:time.sleep(a.delay)
 print('FAILED: artifact '+a.name+' (id '+a.artifact_id+') never appeared for run '+a.run_id+' after '+str(a.attempts*a.delay)+' s. Deploy aborted before deploy-pages ran.')
 return 1
if __name__=='__main__':sys.exit(main())
