import base64, json, http.client, os, threading, unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from server import Handler

class EndpointTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
  cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
  cls.port=cls.server.server_address[1]
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.thread.join()
 def send(self,credentials=False):
  con=http.client.HTTPConnection('127.0.0.1',self.port,timeout=10)
  headers={'Content-Type':'application/json'}
  if credentials:headers['Authorization']='Basic '+base64.b64encode(b'owner:aaaaaaaaaaaaaaaaaaaaaaaa').decode()
  con.request('POST','/quick-recommend',body=json.dumps({'task':'Огород','goal':'Сократить расходы','work':'Неважно'}),headers=headers)
  res=con.getresponse();code=res.status;data=res.read();con.close();return code,data
 @patch.dict(os.environ, {'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'a'*24})
 def test_no_access_without_login(self):
  self.assertEqual(self.send()[0],401)
 @patch.dict(os.environ, {'DASHBOARD_USER':'owner','DASHBOARD_PASSWORD':'a'*24})
 def test_result_from_current_graph(self):
  from pathlib import Path
  g={'nodes': [], 'edges': []}
  with patch('server.Supabase') as db:
   db.return_value.graph.return_value=g
   code,data=self.send(True)
  self.assertEqual(code,200)
  result=json.loads(data)
  self.assertEqual(result['task'],'Огород')
  self.assertIn('pain',result['chain'])
  self.assertIn('product',result['chain'])
