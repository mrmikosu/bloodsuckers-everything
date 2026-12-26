from pathlib import Path
import hashlib,subprocess
root=Path(__file__).resolve().parents[1]
names=subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().split('\0')
out=[]
for name in sorted(names):
 if not name or name=='SHA256SUMS':continue
 path=root/name
 if path.is_symlink() or not path.is_file():raise ValueError(name)
 out.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+name+'\n')
(root/'SHA256SUMS').write_text(''.join(out))
