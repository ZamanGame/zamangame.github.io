import importlib.util,unittest
from pathlib import Path
def load(name):
 spec=importlib.util.spec_from_file_location(name,Path(__file__).parents[1]/'scripts'/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=load('release-snapshot');v=load('verify-deploy');w=load('wait-for-artifact')
def release(tag,name,size=1500000,body=None):return dict(tag_name=tag,draft=False,prerelease=True,body=body,html_url='https://github.com/ZamanGame/zamangames-releases/releases/tag/'+tag,assets=[dict(name=name,size=size,browser_download_url='https://github.com/ZamanGame/zamangames-releases/releases/download/'+tag+'/'+name)])
class Tests(unittest.TestCase):
 def setUp(self):self.rows=[release('v1.0.9','ZamanGames-Windows-v1.0.9.zip'),release('v1.0.34','ZamanGames-Windows-v1.0.34.zip'),release('android-0.47.4-alpha','zamangames-0.47.4-alpha.apk'),release('android-test-9.0.0','zamangames-9.0.0.apk'),release('v1.0.26-linux.1','ZamanGames-Linux-1.0.26-linux.1-x86_64.AppImage'),release('converter-0.1.0','ZamanGamesConverter-portable-0.1.0.zip')]
 def test_latest_numeric_and_no_test(self):
  r=m.select(self.rows);self.assertEqual(r[0]['tag_name'],'v1.0.34');self.assertEqual(r[1]['tag_name'],'android-0.47.4-alpha');self.assertEqual(len(r),4)
 def test_static_version_size_link_together(self):
  s='<a class="js-dl" href="old"><bdi class="js-win-ver">old</bdi><span class="js-size">old</span></a>'
  s=m.update_html(s,m.select(self.rows));self.assertIn('>1.0.34<',s);self.assertIn('>2 ميجا<',s);self.assertNotIn('old',s)
 def test_missing_platform_fails_closed(self):
  with self.assertRaises(ValueError):m.select([])
 def test_pinned_windows_tag_wins_over_newer_release(self):
  rows=self.rows+[release('v1.0.40','ZamanGames-Windows-v1.0.40.zip')]
  r=m.select(rows,pinned_tag='v1.0.34');self.assertEqual(r[0]['tag_name'],'v1.0.34');self.assertEqual(r[1]['tag_name'],'android-0.47.4-alpha')
 def test_pinned_android_tag_wins_over_newer_release(self):
  rows=self.rows+[release('android-0.47.9-alpha','zamangames-0.47.9-alpha.apk')]
  r=m.select(rows,pinned_tag='android-0.47.4-alpha');self.assertEqual(r[1]['tag_name'],'android-0.47.4-alpha');self.assertEqual(r[0]['tag_name'],'v1.0.34')
 def test_pinned_tag_must_be_published(self):
  with self.assertRaises(ValueError):m.select(self.rows,pinned_tag='v1.0.99')
  draft=release('v1.0.41','ZamanGames-Windows-v1.0.41.zip');draft['draft']=True
  with self.assertRaises(ValueError):m.select(self.rows+[draft],pinned_tag='v1.0.41')
 def test_unpinned_selection_is_unaffected(self):
  self.assertEqual(m.select(self.rows,pinned_tag=None)[0]['tag_name'],'v1.0.34')
 def test_assert_pinned_rejects_a_different_version(self):
  with self.assertRaises(ValueError):m.assert_pinned(m.select(self.rows),'v1.0.9')
  m.assert_pinned(m.select(self.rows),'v1.0.34')
  m.assert_pinned(m.select(self.rows),None)
 def test_stale_platforms(self):
  self.assertEqual(m.stale_platforms({'windows':'1.0.34'},{'windows':'1.0.40'}),['windows'])
  self.assertEqual(m.stale_platforms({'windows':'1.0.40'},{'windows':'1.0.40'}),[])
  self.assertEqual(m.stale_platforms({'windows':'1.0.40'},{'windows':'1.0.34'}),[])
 def test_platform_and_version_parsing(self):
  self.assertEqual(m.platform_for_tag('android-0.47.42-alpha'),'android')
  self.assertEqual(m.platform_for_tag('v1.0.65'),'windows')
  self.assertEqual(m.version_of('v1.0.65'),'1.0.65')
  self.assertEqual(m.version_of('android-0.47.42-alpha'),'0.47.42-alpha')
  # 2026-12-08: the Linux release was retagged to v<version>-linux.<n>; the old linux-<...>
  # spelling must keep working too, so neither retag can break the ten-minute refresh.
  self.assertEqual(m.platform_for_tag('v1.0.26-linux.1'),'linux')
  self.assertEqual(m.version_of('v1.0.26-linux.1'),'1.0.26-linux.1')
  self.assertEqual(m.platform_for_tag('linux-1.0.22-linux.1'),'linux')
 def test_android_1_0_0_outranks_the_0_47_line(self):
  # The Android line jumps from 0.47.x to 1.0.0 with versionCode 144: tag android-1.0.0,
  # file zamangames-1.0.0.apk. Both must match the rules and 1.0.0 must win on the page.
  rows=self.rows+[release('android-0.47.60-alpha','zamangames-0.47.60.apk'),release('android-1.0.0','zamangames-1.0.0.apk')]
  r=m.select(rows);self.assertEqual(r[1]['tag_name'],'android-1.0.0');self.assertEqual(m.version_of('android-1.0.0'),'1.0.0')
  self.assertEqual(m.platform_for_tag('android-1.0.0'),'android')
  s=m.update_html('<bdi class="js-android-ver">old</bdi><a class="js-android-dl" href="old">x</a>',r)
  self.assertIn('>1.0.0<',s);self.assertIn('zamangames-1.0.0.apk',s)

 def test_a_pinned_android_1_0_0_is_accepted(self):
  rows=self.rows+[release('android-1.0.0','zamangames-1.0.0.apk')]
  self.assertEqual(m.select(rows,pinned_tag='android-1.0.0')[1]['tag_name'],'android-1.0.0')
 def test_verify_reads_the_served_version(self):
  html='<bdi class="js-win-ver">1.0.65</bdi><bdi class="js-win-ver">1.0.65</bdi><span class="js-android-ver">0.47.42-alpha</span>'
  self.assertEqual(v.class_texts(html,'js-win-ver'),['1.0.65','1.0.65'])
  self.assertEqual(v.class_texts(html,'js-android-ver'),['0.47.42-alpha'])
 def test_verify_flags_stale_or_missing_markers(self):
  def link(ver):return 'https://github.com/ZamanGame/zamangames-releases/releases/download/v'+ver+'/ZamanGames-Windows-v'+ver+'.zip'
  good={'downloads.html':{'windows':['1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]},
        'index.html':{'windows':['1.0.65','1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]}}
  self.assertEqual(v.mismatches(good,{'windows':'1.0.65','android':'0.47.42-alpha'}),[])
  stale={'downloads.html':{'windows':['1.0.64'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]},
         'index.html':{'windows':['1.0.65','1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]}}
  self.assertEqual(v.mismatches(stale,{'windows':'1.0.65','android':'0.47.42-alpha'}),['downloads.html windows shows 1.0.64, deployed 1.0.65'])
  empty={'downloads.html':{'windows':[],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]},
         'index.html':{'windows':['1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]}}
  self.assertEqual(v.mismatches(empty,{'windows':'1.0.65','android':'0.47.42-alpha'}),['downloads.html has no windows version marker'])
  # The page can show the right number and still hand out the old build: the button's own href
  # is the thing the user downloads, so a stale link must fail even when the text is correct.
  staledl={'downloads.html':{'windows':['1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.64')]},
           'index.html':{'windows':['1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]}}
  bad=v.mismatches(staledl,{'windows':'1.0.65','android':'0.47.42-alpha'})
  self.assertEqual(len(bad),1)
  self.assertIn('downloads.html Windows button downloads',bad[0])
  self.assertIn('v1.0.64/ZamanGames-Windows-v1.0.64.zip',bad[0])
  nolink={'downloads.html':{'windows':['1.0.65'],'android':['0.47.42-alpha'],'win_link':[]},
          'index.html':{'windows':['1.0.65'],'android':['0.47.42-alpha'],'win_link':[link('1.0.65')]}}
  self.assertEqual(v.mismatches(nolink,{'windows':'1.0.65','android':'0.47.42-alpha'}),['downloads.html has no Windows download link'])
 def test_artifact_lookup_needs_the_right_name_and_id(self):
  arts=[{'id':11,'name':'other','size_in_bytes':10,'expired':False},{'id':22,'name':'github-pages','size_in_bytes':15273743,'expired':False}]
  self.assertEqual(w.find_artifact(arts,'github-pages')['id'],22)
  self.assertIsNone(w.find_artifact(arts,'github-pages','11'))
  self.assertEqual(w.find_artifact(arts,'github-pages','22')['id'],22)
  self.assertIsNone(w.find_artifact([{'id':22,'name':'github-pages','size_in_bytes':0,'expired':False}],'github-pages'))
  self.assertIsNone(w.find_artifact([{'id':22,'name':'github-pages','size_in_bytes':5,'expired':True}],'github-pages'))
  self.assertIsNone(w.find_artifact([],'github-pages'))
 def test_build_must_carry_the_version_it_publishes(self):
  import tempfile,os
  html='<bdi class="js-win-ver">1.0.72</bdi><span class="js-android-ver">0.47.42-alpha</span>'
  d=tempfile.mkdtemp()
  for name in ('index.html','downloads.html'):open(os.path.join(d,name),'w').write(html)
  cwd=os.getcwd();os.chdir(d)
  try:
   m.assert_built({'windows':'1.0.72','android':'0.47.42-alpha'})
   with self.assertRaises(SystemExit):m.assert_built({'windows':'1.0.71','android':'0.47.42-alpha'})
   open('index.html','w').write('<bdi class="js-win-ver">1.0.71</bdi><span class="js-android-ver">0.47.42-alpha</span>')
   with self.assertRaises(SystemExit):m.assert_built({'windows':'1.0.72','android':'0.47.42-alpha'})
  finally:os.chdir(cwd)
 def test_card_lines_come_from_the_release_notes(self):
  body='## 1.0.192\n\n### الشكل بقى واحد في كل الشاشات\n- تفصيل\n\n### أول تشغيل\n- تفصيل\n\n### متعملش — محتاج تجربتك انت\n- حاجة\n'
  self.assertEqual(m.notes_from_body(body),['الشكل بقى واحد في كل الشاشات','أول تشغيل'])
  self.assertEqual(m.notes_from_body(''),[])
  self.assertEqual(m.notes_from_body(None),[])
 def test_hand_written_card_lines_win_over_the_notes(self):
  import tempfile,json
  d=tempfile.mkdtemp();p=Path(d)/'win-notes.json'
  p.write_text(json.dumps({'1.0.192':['سطر واحد',' ']},ensure_ascii=False),encoding='utf-8')
  self.assertEqual(m.notes_override('1.0.192',p),['سطر واحد'])
  self.assertEqual(m.notes_override('1.0.193',p),[])
  self.assertEqual(m.notes_override('1.0.192',Path(d)/'missing.json'),[])
 def test_the_card_paragraph_is_rebuilt_and_hidden_without_notes(self):
  s='<p class="js-win-new" style="font-size:13.5px">الجديد في <bdi dir="ltr">.181</bdi>: قديم</p>'
  rows=[dict(r) for r in self.rows];rows[1]['body']='### جديد\n- x'
  out=m.update_html(s,m.select(rows))
  self.assertIn('.34</bdi>:<br>جديد</p>',out);self.assertNotIn('قديم',out)
  empty=[dict(r) for r in self.rows];empty[1]['body']=None
  out2=m.update_html(s,m.select(empty))
  self.assertIn('<p class="js-win-new" style="display:none"></p>',out2);self.assertNotIn('قديم',out2)
 def test_published_snapshot_keeps_release_notes_out(self):
  rows=[dict(r) for r in self.rows];rows[1]['body']='### جديد'
  self.assertNotIn('body',m.published(m.select(rows))[0])
 def test_latin_words_keep_their_direction(self):
  self.assertEqual(m.bidi('PS3 و FSR'),'<bdi dir="ltr">PS3</bdi> و <bdi dir="ltr">FSR</bdi>')
 def test_sitemap_lastmod_follows_the_pages(self):
  import tempfile,os
  d=tempfile.mkdtemp();old=os.getcwd();os.chdir(d)
  try:
   Path('sitemap.xml').write_text('<urlset><url><loc>https://zamangame.github.io/</loc><lastmod>2026-11-28</lastmod></url><url><loc>https://zamangame.github.io/downloads.html</loc><lastmod>2026-11-28</lastmod></url><url><loc>https://zamangame.github.io/faq.html</loc><lastmod>2026-11-28</lastmod></url></urlset>',encoding='utf-8')
   m.touch_sitemap(day='2026-12-11')
   s=Path('sitemap.xml').read_text(encoding='utf-8')
   self.assertEqual(s.count('<lastmod>2026-12-11</lastmod>'),2)
   self.assertEqual(s.count('<lastmod>2026-11-28</lastmod>'),1)
   self.assertIn('faq.html</loc><lastmod>2026-11-28',s)
  finally:os.chdir(old)
if __name__=='__main__':unittest.main()
