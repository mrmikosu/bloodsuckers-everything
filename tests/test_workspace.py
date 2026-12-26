import unittest,sys,tempfile,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools/bootstrap'))
import prepare as p
from probe import rpc_probe
class Workspace(unittest.TestCase):
 def test_targets(self):
  for osname,arch,key in [('darwin','arm64','darwin-arm64'),('linux','aarch64','linux-arm64'),('linux','x86_64','linux-x86_64')]:
   self.assertEqual(p.target(osname,arch),key)
   for n in ('blood','zword'):
    self.assertEqual(len(p.LOCK[n][key]['sha256']),64)
  with self.assertRaises(ValueError):p.target('linux','riscv64')
 def test_corrupt_archive(self):
  prev=p.ROOT,p.D
  try:
   with tempfile.TemporaryDirectory() as d:
    p.ROOT=Path(d);p.D=p.ROOT/'.bse-dev'
    f=p.ROOT/'vendor'/p.LOCK['blood'][p.target()]['url'].split('/')[-1]
    f.parent.mkdir();f.write_bytes(b'bad')
    with self.assertRaises(ValueError):p.install('blood')
  finally:p.ROOT,p.D=prev
 def test_archives(self):
  with tempfile.TemporaryDirectory() as d:
   before=p.D
   try:
    p.D=Path(d)/'Workspace mit Leerzeichen';p.D.mkdir()
    if (before/'downloads').is_dir():p.shutil.copytree(before/'downloads',p.D/'downloads')
    for n in ('blood','zword'):
     p.install(n);p.install(n);self.assertTrue(os.access(p.D/n/n,os.X_OK))
    self.assertTrue((p.D/'zword/zword-mcp').is_file())
   finally:p.D=before
 def test_config(self):
  for c in p.CLIENTS:
   old='[mcp_servers.other]\ncommand="test"\n' if c=='codex' else '{"mcpServers":{"other":{"command":"test"}}}'
   new=p.render(c,old)
   self.assertIn('other',new);self.assertEqual(new,p.render(c,new))
   with self.assertRaises(ValueError):p.render(c,new.replace('zword-mcp','obsolete'))
 def test_mcp(self):
  program="""import sys,json
for line in sys.stdin:
 v=json.loads(line)
 if 'id' in v: print(json.dumps({'id':v['id'],'result':{'tools':[{'name':'find_function'}],'content':'bse_probe'}}),flush=True)
"""
  self.assertIn('bse_probe',rpc_probe([sys.executable,'-c',program],'bse_probe'))
 def test_docs(self):
  skip={'.bse-dev','.git','.zword'}
  for f in p.ROOT.rglob('*.json'):
   if skip.intersection(f.relative_to(p.ROOT).parts):continue
   p.json.loads(f.read_text())
  for k,v in p.json.loads((p.ROOT/'docs/development/skills.lock.json').read_text()).items():self.assertEqual(p.sha(p.ROOT/k),v)
  self.assertEqual(len(p.json.loads((p.ROOT/'docs/development/rea-plan.json').read_text())),21)
 def test_restore(self):
  prev=p.ROOT,p.D
  try:
   with tempfile.TemporaryDirectory() as d:
    p.ROOT=Path(d);p.D=p.ROOT/'.bse-dev'
    for c,path in p.CLIENTS.items():
     p.configure(c,True);backup=next((p.D/'backups').glob('*.json'))
     p.configure(c,False,backup.stem);backup.unlink();self.assertFalse((p.ROOT/path).exists())
  finally:p.ROOT,p.D=prev
