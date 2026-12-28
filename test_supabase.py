import unittest
from supabase_adapter import Supabase
class Fake(Supabase):
 def __init__(self):self.calls=[]
 def request(self,table,query=None,rows=None):
  self.calls.append((table,query,rows))
  if rows is not None:return None
  data={'nodes':[{'id':'a','type':'trait','label':'A','properties':{},'status':'hypothesis'}],'edges':[{'id':'e','source_id':'a','target_id':'a','relation':'test','properties':{},'status':'hypothesis'}]}
  return data[table][query['offset']:query['offset']+1]
class AdapterTest(unittest.TestCase):
 def test_graph(self):
  g=Fake().graph();self.assertEqual(g['nodes'][0]['kind'],'trait');self.assertEqual(g['edges'][0]['source'],'a')
 def test_insert(self):
  f=Fake();f.add_graph([{'id':'a','kind':'trait','label':'A'}],[]);self.assertEqual(f.calls[0][2][0]['status'],'hypothesis')
if __name__=='__main__':unittest.main()
