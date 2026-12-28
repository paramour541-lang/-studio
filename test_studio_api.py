import base64,http.client,json,os,threading,unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from server import Handler
from profile_strategy import PAIN_CATEGORIES

class FakeSupabase:
 rows=[];events=[]
 def all(self,table,limit=1000):
  if table=='studio_projects':return list(reversed(self.rows))
  if table=='video_metrics':return []
  raise AssertionError(table)
 def request(self,table,query=None,rows=None,method=None,prefer=None):
  src={'studio_projects':self.rows,'studio_events':self.events}[table]
  if method=='PATCH':
   for r in src:
    if r['id']==query['id'][3:]:r.update(rows)
   return []
  out=src[:]
  if query.get('id'):out=[r for r in out if r['id']==query['id'][3:]]
  if query.get('project_id'):out=[r for r in out if r['project_id']==query['project_id'][3:]]
  return out
 def add(self,table,rows):
  dst={'studio_projects':self.rows,'studio_events':self.events}[table];dst.extend(rows)
 def update(self,table,values,filters):self.request(table,query=filters,rows=values,method='PATCH')

class StudioApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
  cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.port=cls.server.server_address[1]
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3)
 def setUp(self):FakeSupabase.rows=[];FakeSupabase.events=[]
 def req(self,method,path,obj=None,authorized=True):
  headers={'Content-Type':'application/json'}
  if authorized:headers['Authorization']='Basic '+base64.b64encode(b'owner:abcdefghijklmnopqrstuvwx').decode()
  con=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5)
  con.request(method,path,body=json.dumps(obj) if obj is not None else None,headers=headers)
  res=con.getresponse();data=res.read();con.close()
  try:value=json.loads(data)
  except (ValueError,TypeError):value=data
  return res.status,value
 @patch.dict(os.environ,{'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'abcdefghijklmnopqrstuvwx'})
 def test_security_and_studio_html(self):
  self.assertEqual(self.req('GET','/studio',authorized=False)[0],401)
  status,html=self.req('GET','/studio')
  self.assertEqual(status,200);self.assertIn(b'STROYKIT Content Studio',html)
  self.assertEqual(self.req('GET','/studio/api/catalog')[1]['pains'].__len__(),14)
 @patch.dict(os.environ,{'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'abcdefghijklmnopqrstuvwx'})
 @patch('server.Supabase',FakeSupabase)
 def test_create_save_advance_metrics_and_next_cycle(self):
  idea={'title':'Снег над машиной','problem':'Сходит снег с крыши','product_id':'snow','pain_code':PAIN_CATEGORIES[5]}
  status,data=self.req('POST','/studio/api/projects',{'idea':idea})
  self.assertEqual(status,201,data);uid=data['project']['id']
  self.assertEqual(data['project']['stage'],'preproduction')
  status,drafts=self.req('POST','/studio/api/drafts',{'idea':idea})
  self.assertEqual(status,200);self.assertEqual(len(drafts['drafts']),3)
  status,_=self.req('PATCH','/studio/api/projects/'+uid,{'stage':'publication','data':{}})
  self.assertEqual(status,409)
  for stage,payload,next_ in [('preproduction',{'direction':'bridge','hook':'Снег движется','approved':True},'production'),('production',{'visual_qa':True,'technical_qa':True,'brand_qa':True,'audio_qa':True,'approved':True},'publication'),('publication',{'platform':'VK','approved':True},'analysis')]:
   status,response=self.req('PATCH','/studio/api/projects/'+uid,{'stage':stage,'data':payload})
   self.assertEqual(status,200,response)
   self.assertEqual(response['stage'],next_)
  status,response=self.req('GET','/studio/api/projects/'+uid+'/metrics')
  self.assertEqual(status,200);self.assertEqual(response['records'],0)
  status,response=self.req('POST','/studio/api/projects/'+uid+'/new-cycle',{})
  self.assertEqual(status,201,response);self.assertEqual(response['project']['cycle'],2)
  self.assertEqual(response['project']['parent_project_id'],uid)
  self.assertEqual(len(FakeSupabase.rows),2)

if __name__=='__main__':unittest.main()
