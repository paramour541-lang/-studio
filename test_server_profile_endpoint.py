import base64,http.client,json,os,threading,unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from server import Handler

class ProfileEndpointTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.port=cls.server.server_address[1]
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.thread.join(timeout=3)
 def request(self,authorized=True,payload=None):
  headers={'Content-Type':'application/json'}
  if authorized:headers['Authorization']='Basic '+base64.b64encode(b'owner:abcdefghijklmnopqrstuvwx').decode()
  con=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5);con.request('POST','/profile-strategy',body=json.dumps(payload or {'profile':{'P12':'Б03 · Риск ошибки'},'technical_tasks':['Снегозадержание на кровле']}),headers=headers);res=con.getresponse();status=res.status;body=res.read();con.close();return status,body
 @patch.dict(os.environ,{'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'abcdefghijklmnopqrstuvwx'})
 def test_profile_endpoint_returns_all_product_strategies(self):
  status,body=self.request();self.assertEqual(status,200);data=json.loads(body)
  self.assertEqual(data['products'][0]['product'],'Трубчатые снегозадержатели')
  self.assertTrue(data['content_strategies'][0]['storyboard'])
 @patch.dict(os.environ,{'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'abcdefghijklmnopqrstuvwx'})
 def test_endpoint_requires_authentication(self):
  status,_=self.request(False);self.assertEqual(status,401)
 @patch.dict(os.environ,{'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'abcdefghijklmnopqrstuvwx'})
 def test_rejects_non_taxonomy_pain(self):
  status,_=self.request(True,{'profile':{'P12':'Протечки и сырость'}});self.assertEqual(status,400)

if __name__=='__main__':unittest.main()
