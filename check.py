import unittest,sys,pathlib,os,json,threading,requests,yaml,base64,tempfile,subprocess,hashlib,shutil
from unittest.mock import patch,Mock
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'applications'))
import server as s
os.environ.update(ENGINE='fake-engine',PHONE='fake-phone')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.http=s.ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
    threading.Thread(target=cls.http.serve_forever,daemon=True).start()
    cls.url='http://127.0.0.1:'+str(cls.http.server_port)
 @classmethod
 def tearDownClass(cls):
    cls.http.shutdown();cls.http.server_close()
 def send(self,path,p={},token='fake-engine'):
    return requests.post(self.url+path,json=p,headers={'Authorization':'Bearer '+token},timeout=4)
 def test_auth(self):
    for lane,key in [('v1','fake-engine'),('engine','fake-phone')]:
        for val in ['',key,'bad']:self.assertEqual(self.send('/'+lane+'/ask',{},val).status_code,401)
 def test_validation(self):
    self.assertEqual(self.send('/engine/delete').status_code,404)
    self.assertEqual(self.send('/engine/image',{'image':'no'}).status_code,400)
    self.assertEqual(self.send('/engine/ask',{'text':'x'*8001}).status_code,400)
 def test_routing(self):
    with patch.object(s,'post',return_value={'response':'ok'}) as m:
        for t,model in [('classify grapes',s.small),('hello',s.big)]:
            self.assertEqual(self.send('/engine/route',{'text':t}).json()['model'],model)
        self.assertEqual(m.call_args.args[0],s.host+'generate')
 def test_failure(self):
    with patch.object(s,'post',side_effect=RuntimeError('secret')),patch.object(s,'alert'):
        r=self.send('/engine/ask',{'text':'hi'})
        self.assertEqual(r.status_code,503);self.assertNotIn('secret',r.text)
 def test_search(self):
    with patch.object(s,'find',return_value=[dict(url='https://example.org')]),patch.object(s,'post',return_value=dict(response='sample [1]')):
        self.assertIn('[1] https://example.org',s.run('search',dict(text='example'))['answer'])
 def test_search_result_limit(self):
    services=yaml.safe_load((root/'compose/compose.yaml').read_text())['services']
    for name in ('web','api'):
        self.assertEqual(services[name]['environment']['WEB_SEARCH_RESULT_COUNT'],'8')
    self.assertEqual(services['web']['environment']['WEB_SEARCH_CONCURRENT_REQUESTS'],'2')
    rows=[{'url':'javascript:invalid'}]+[{'url':f'https://example.org/{i}'} for i in range(12)]
    self.assertEqual([x['url'] for x in s.clean_results(rows)],[x['url'] for x in rows[1:9]])
    self.assertEqual(len(s.clean_results(rows[:4])),3)
 def test_empty_search_retry(self):
    first,second=Mock(),Mock()
    first.json.return_value={'results':[]}
    second.json.return_value={'results':[{'url':'https://example.org/test'}]}
    with patch.object(s.requests,'get',side_effect=[first,second]) as get:
        self.assertEqual(s.find('example')[0]['url'],'https://example.org/test')
        self.assertNotIn('engines',get.call_args_list[0].kwargs['params'])
        self.assertIn('engines',get.call_args.kwargs['params'])
 def test_phone(self):
    with patch.object(s,'post',return_value=dict(answer='ok')) as m:
        self.assertEqual(self.send('/v1/ask',dict(text='hi'),'fake-phone').json()['answer'],'ok')
        self.assertEqual(m.call_args.args[0],'http://flows:5678/webhook/local-ask')
 def test_limit(self):
    s.limit('test',1)
    with self.assertRaises(OverflowError):s.limit('test',1)
 def test_compose(self):
    services=yaml.safe_load((root/'compose/compose.yaml').read_text())['services']
    self.assertEqual(len(services),6)
    for name,c in services.items():
        self.assertTrue(all(p.startswith('127.0.0.1:') for p in c.get('ports',[])))
        self.assertFalse(c.get('privileged'));self.assertNotIn('docker.sock',str(c))
        if name in ['db','search']:self.assertNotIn('ports',c)
 def test_flows(self):
    files=list((root/'workflows').glob('*.json'))
    self.assertEqual({x.stem for x in files},s.allowed)
    for f in files:
        w=json.loads(f.read_text())
        self.assertEqual(w['nodes'][0]['parameters']['authentication'],'headerAuth')
        self.assertEqual(w['nodes'][1]['parameters']['url'],'http://api:8787/engine/'+f.stem)
 def test_recovery(self):
    with tempfile.TemporaryDirectory(dir=root.parent) as d:
        tmp=pathlib.Path(d);stamp='20010101-010101'
        b=tmp/'backups'/stamp;b.mkdir(parents=True);(tmp/'private').mkdir()
        shutil.copytree(root/'scripts',tmp/'scripts')
        (tmp/'fact').write_text('Synthetic: mint')
        for name in ['web','flows','alerts','config']:subprocess.run(['tar.exe','-cf',str(b/(name+'.tar')),'-C',d,'fact'],check=True)
        for name in ['personal','flows']:(b/(name+'.dump')).write_bytes(b'placeholder')
        hashes=[hashlib.sha256(p.read_bytes()).hexdigest().upper()+' '+p.name for p in b.iterdir()]
        (b/'manifest.txt').write_text('\n'.join(hashes))
        cmd=['powershell.exe','-NoProfile','-ExecutionPolicy','RemoteSigned','-File',str(tmp/'scripts/Restore.ps1'),'-Snapshot',stamp,'-Stage']
        subprocess.run(cmd,check=True)
        self.assertEqual((tmp/'private'/('recovery-'+stamp)/'web/fact').read_text(),'Synthetic: mint')
        (b/'personal.dump').write_bytes(b'broken')
        self.assertNotEqual(subprocess.run(cmd[:-1],capture_output=True).returncode,0)
if __name__=='__main__':unittest.main(verbosity=2)
