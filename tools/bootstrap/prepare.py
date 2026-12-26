"""Workspace-local tool installation and reversible MCP registration."""
import argparse, hashlib, json, os, platform, shutil, sys, tarfile, tempfile, tomllib, uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'.bse-dev'
LOCK=json.loads((ROOT/'docs/development/toolchain.lock.json').read_text())
CLIENTS={'cursor':'.cursor/mcp.json','codex':'.codex/config.toml','antigravity-cli':'.agents/mcp_config.json','antigravity-app':'.bse-dev/local/antigravity-import.json'}
KEY='bse-zword-dev'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:t.write(data.encode())
 os.replace(t.name,p)
def save(p,obj):write(p,json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def target(system=None,arch=None):
 system=system or sys.platform
 arch=(arch or platform.machine()).lower()
 arch={'aarch64':'arm64','amd64':'x86_64'}.get(arch,arch)
 key=system+'-'+arch
 if key not in LOCK['blood']:raise ValueError('Nicht unterstützte Plattform: '+key)
 return key
def host():
 if target()=='darwin-arm64':return int(platform.mac_ver()[0].split('.')[0])>=15
 libc,version=platform.libc_ver()
 return libc=='glibc' and tuple(map(int,version.split('.')[:2]))>=(2,34)
def archive_for(n):
 meta=LOCK[n][target()]
 name=meta['url'].rsplit('/',1)[1]
 local=ROOT/'vendor'/name
 cache=D/'downloads'/name
 path=local if local.exists() else cache
 if not path.exists():
  if os.getenv('BSE_OFFLINE')=='1':raise ValueError('Offline-Archiv fehlt: '+str(local))
  import subprocess
  cache.parent.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
   part=Path(tmp)/'download'
   subprocess.run(['curl','-q','-fLsS','--proto','=https','--proto-redir','=https','--retry','2','--max-time','600','-o',part,meta['url']],check=True)
   if sha(part)!=meta['sha256']:raise ValueError(n+' Prüfsumme falsch')
   part.replace(cache)
 if sha(path)!=meta['sha256']:raise ValueError(n+' Prüfsumme falsch')
 return path
def install(n):
 dst=D/n
 if dst.exists():
  if dst.is_symlink() or not (dst/'.verified.json').is_file():raise ValueError('Unbekannter Zielordner '+str(dst))
  if (dst/'.platform').read_text()!=target()+LOCK[n][target()]['sha256']:raise ValueError('Andere Plattform oder Version')
  files=json.loads((dst/'.verified.json').read_text())
  if not files or any(sha(dst/k)!=v for k,v in files.items()):raise ValueError('Installation verändert: '+n)
  return
 archive=archive_for(n)
 with tempfile.TemporaryDirectory(dir=D) as tmp:
  base=Path(tmp)
  with tarfile.open(archive) as tf:
   for m in tf:
    if not (m.isfile() or m.isdir()) or Path(m.name).is_absolute() or '..' in Path(m.name).parts:raise ValueError('Archivpfad')
    if m.isdir():continue
    dest=base/m.name;dest.parent.mkdir(exist_ok=True,parents=True)
    with dest.open('xb') as f:shutil.copyfileobj(tf.extractfile(m),f)
    dest.chmod(0o755 if m.mode&0o111 else 0o644)
  top=base if n=='blood' else next(base.glob('zword-*'))
  if not (top/n).is_file():raise ValueError('Paketstruktur')
  write(top/'.platform',target()+LOCK[n][target()]['sha256'])
  save(top/'.verified.json',{str(p.relative_to(top)):sha(p) for p in top.rglob('*') if p.is_file()})
  top.rename(dst)
def render(client,old):
 cfg={'command':str(D/'zword/zword-mcp'),'args':['--store',str(D/'zstore'),'--import-root',str(D/'fixtures')]}
 if client=='codex':
  existing=tomllib.loads(old).get('mcp_servers',{})
  new=old.rstrip()+'\n\n[mcp_servers.'+KEY+']\ncommand = '+json.dumps(cfg['command'],ensure_ascii=False)+'\nargs = '+json.dumps(cfg['args'],ensure_ascii=False)+'\n'
 else:
  doc=json.loads(old or '{}');existing=doc.setdefault('mcpServers',{})
 if KEY in existing:
  if existing[KEY]!=cfg:raise ValueError('Server-ID belegt. Alte Konfiguration sichern und prüfen.')
  return old
 if client=='codex':tomllib.loads(new);return new
 existing[KEY]=cfg
 return json.dumps(doc,indent=2,ensure_ascii=False)+'\n'
def configure(c,apply,restore=None):
 p=ROOT/CLIENTS[c]
 if p.is_symlink() or not p.resolve().is_relative_to(ROOT.resolve()):raise ValueError('Unsicherer Zielpfad')
 old=p.read_text() if p.exists() else ''
 if restore:
  if not restore.isalnum():raise ValueError('Backup-ID')
  b=json.loads((D/'backups'/(restore+'.json')).read_text())
  if b['client']!=c or not p.exists() or sha(p)!=b['after']:raise ValueError('Konflikt beim Restore')
  if b['existed']:write(p,b['old'])
  else:p.unlink()
  return
 new=render(c,old)
 if new==old:print('MCP unverändert:',p);return
 print('MCP ergänzen:',p)
 if apply:
  key=uuid.uuid4().hex;save(D/'backups'/(key+'.json'),dict(client=c,existed=p.exists(),old=old,after=hashlib.sha256(new.encode()).hexdigest()))
  write(p,new);print('Backup-ID:',key)
def main():
 a=argparse.ArgumentParser();a.add_argument('--client',required=True,choices=CLIENTS)
 g=a.add_mutually_exclusive_group(required=True);g.add_argument('--apply',action='store_true');g.add_argument('--plan',action='store_true');g.add_argument('--restore')
 args=a.parse_args();os.umask(0o077)
 if D.is_symlink():raise ValueError('Workspace-Symlink')
 if args.restore:return configure(args.client,False,args.restore)
 configure(args.client,False)
 for n in ('blood','zword'):
  print(n,target(),LOCK[n][target()]['version'],'vorhanden' if (D/n/n).exists() else LOCK[n][target()]['url'])
 if args.plan:return
 if not host():sys.exit('Erforderlich: macOS 15+ ARM64 oder Linux mit glibc ab 2.34.')
 D.mkdir(exist_ok=True)
 for n in ('blood','zword'):install(n)
 for n in ('fixtures','zstore','local','evidence'): (D/n).mkdir(exist_ok=True)
 configure(args.client,True)
 if not (D/'challenge.json').exists():save(D/'challenge.json',{'nonce':uuid.uuid4().hex})
 if not (D/'state.json').exists():save(D/'state.json',{'phase':'W00','state':'pending','next':'probe.py'})
 print('Bei Antigravity App nur den erzeugten Servereintrag im MCP-Manager übernehmen.' if args.client=='antigravity-app' else 'Client neu laden und MCP prüfen.')
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,tarfile.TarError) as e:print(e,file=sys.stderr);sys.exit(2)
