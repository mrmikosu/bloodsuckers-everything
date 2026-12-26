"""Non-destructive smoke tests for the active development profile."""
import subprocess as sp,sqlite3,secrets,time,selectors
from prepare import *
def rpc_probe(cmd,name):
 p=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,bufsize=0)
 sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ)
 def call(i,m,params):
  req=dict(jsonrpc='2.0',method=m,params=params)
  if i:req['id']=i
  p.stdin.write((json.dumps(req)+'\n').encode())
  if not i:return
  end=time.monotonic()+25;buf=b''
  while time.monotonic()<end:
   if not sel.select(max(0,end-time.monotonic())):break
   chunk=os.read(p.stdout.fileno(),65536)
   if not chunk:break
   buf+=chunk
   while b'\n' in buf:
    line,buf=buf.split(b'\n',1);v=json.loads(line)
    if v.get('id')==i:
     if 'error' in v:raise ValueError(str(v['error'])[:200])
     return v['result']
  raise TimeoutError(m)
 try:
  call(1,'initialize',dict(protocolVersion='2025-06-18',capabilities={},clientInfo=dict(name='bse-preflight',version='1.3')))
  call(None,'notifications/initialized',{})
  tools=call(2,'tools/list',{})
  if 'find_function' not in [t['name'] for t in tools['tools']]:raise ValueError('find_function fehlt')
  result=call(3,'tools/call',dict(name='find_function',arguments=dict(path='probe',name=name)))
  if result.get('isError') or name not in json.dumps(result):raise ValueError(str(result)[:300])
  return 'initialize + tools/list + find_function: '+name
 finally:
  sel.close();p.terminate()
  try:p.wait(3)
  except sp.TimeoutExpired:p.kill();p.wait()
  p.stdin.close();p.stdout.close()
def main():
 a=argparse.ArgumentParser();a.add_argument('--client',required=True,choices=CLIENTS);a.add_argument('--phase',default='W00',choices=['W00']);a.add_argument('--json',action='store_true');a.add_argument('--confirm',help='Kennung aus dem aktiven Client')
 c=a.parse_args();os.umask(0o077)
 if not host():print('macOS 15+ ARM64 oder Linux glibc 2.34+ erforderlich');return 3
 if not (D/'challenge.json').exists():print('Zuerst prepare.py --apply');return 3
 checks={}
 def check(k,fn):
  try:checks[k]=dict(status='pass',detail=str(fn())[:350])
  except Exception as e:checks[k]=dict(status='fail',detail=str(e)[:500])
 def run(*cmd,cwd=ROOT,env=None):
  x=sp.run(cmd,cwd=cwd,env=env,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=180)
  if x.returncode:raise ValueError(str(cmd[0])+': '+x.stdout[-400:])
  return x.stdout.strip()
 def sql():
  db=sqlite3.connect(':memory:');db.execute('create virtual table t using fts5(s)');db.execute("insert into t values ('probe')")
  if not db.execute("select 1 from t where t match 'probe'").fetchone():raise ValueError('FTS5')
  db.rollback()
  if db.execute('select * from t').fetchall():raise ValueError('rollback')
  db.close();return sqlite3.sqlite_version
 def git():
  with tempfile.TemporaryDirectory() as d:
   run('git','init','-q',d);run('git','-C',d,'status','--porcelain');return run('git','--version')
 def blood():
  with tempfile.TemporaryDirectory() as temp:
   env=dict(os.environ,BLOOD_DB=temp+'/db');b=D/'blood/blood'
   run(b,'new','smoke',cwd=temp,env=env)
   for op in ('test','check','lint','build','run'):run(b,op,cwd=temp+'/smoke',env=env)
   return 'smoke: test check lint build run'
 def cfg():
  path=ROOT/CLIENTS[c.client];old=path.read_text()
  if render(c.client,old)!=old:raise ValueError('Server fehlt')
  return str(path)
 compiler=['xcrun','clang'] if sys.platform=='darwin' else [os.getenv('BLOOD_CC') or shutil.which('clang') or next((v for i in range(25,15,-1) if (v:=shutil.which('clang-'+str(i)))),'clang')]
 if sys.platform=='linux':os.environ['BLOOD_CC']=compiler[0]
 def native():
  p=D/'fixtures/probe'
  run(*compiler,'-O0','-g',ROOT/'tools/bootstrap/fixtures/probe.c','-o',p);run(p)
  for n in ('bse_probe','_bse_probe'):
   try:
    if 'bse_probe' in run(D/'zword/zword','find-function',p,n):return n
   except ValueError:pass
  raise ValueError('Symbol nicht gefunden')
 def skills():
  entries=json.loads((ROOT/'docs/development/skills.lock.json').read_text())
  for k,v in entries.items():
   if sha(ROOT/k)!=v:raise ValueError('Skill geändert: '+k)
  return len(entries)
 check('git',git);check('sqlite',sql);check('skills',skills);check('config',cfg)
 check('clang',lambda:run(*compiler,'--version'));check('blood',blood);check('native',native)
 check('mcp',lambda:rpc_probe([D/'zword/zword-mcp','--store',D/'zstore','--import-root',D/'fixtures'],checks['native']['detail'] if checks['native']['status']=='pass' else 'bse_probe'))
 complete=all(x['status']=='pass' for x in checks.values())
 nonce=json.loads((D/'challenge.json').read_text())['nonce']
 if c.confirm and c.confirm!=nonce:raise ValueError('Falsche Kennung')
 status='blocked' if not complete else ('pass' if c.confirm else 'pending')
 report=dict(phase='W00',client=c.client,host=platform.platform(),status=status,checks=checks,client_attestation='manual' if c.confirm else 'pending',time=time.time())
 save(D/'evidence'/(c.client+'.json'),report);print(json.dumps(report,indent=2))
 if status=='pending':print('Host bereit. Clientprobe gemäß README durchführen und mit --confirm bestätigen.',file=sys.stderr)
 return {'pass':0,'pending':7,'blocked':6}[status]
if __name__=='__main__':sys.exit(main())
