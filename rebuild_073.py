"""Rebuild the current local changes against the exact published 0.7.2 package."""
from pathlib import Path
import hashlib,json,zipfile
from napoleon import generate
from reserves import generate_reserves

root=Path(__file__).resolve().parent
archive=root/'build/Napoleon-0.7.2.zip'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='1ffb5b6492e002aadb257509ac3736957a85c7a4461da6eb87e68bd40715d6a8'
out=archive.parent/'Coalition1805'
with zipfile.ZipFile(archive) as z:
    files={n.removeprefix('Coalition1805/'):z.read(n) for n in z.namelist()}
def put(path,text):
    files[path]=text.encode('utf-8-sig' if path.endswith('.yml') or Path(path).stem.startswith('nw') else 'utf8')
labels={'english':{},'russian':{}}
def label(key,ru,en):
    labels['russian'][key]=ru
    labels['english'][key]=en
generate_reserves(put,label)
generate(put,label)
for lang,entries in labels.items():
    path=f'main_menu/localization/{lang}/coalition_l_{lang}.yml'
    lines=files[path].decode('utf-8-sig').splitlines()
    lines=[line for line in lines if line.strip().split(':')[0] not in entries]
    lines.extend(f' {k}: "{v}"' for k,v in entries.items())
    put(path,'\n'.join(lines)+'\n')
path='main_menu/setup/1805/10_countries.txt'
countries=files[path].decode('utf8')
header='\n\t\tFRA = {'
assert countries.count(header)==1
end=countries.index('\n\t\t}',countries.index(header))
put(path,countries[:end]+'\n\t\t\tflag = "tc_french_empire"'+countries[end:])
meta='.metadata/metadata.json'
put(meta,json.dumps(dict(json.loads(files[meta]),version='0.7.5'),indent=2))
for path,data in files.items():
    p=out/path
    assert p.resolve().is_relative_to(out.resolve())
    if not p.exists() or p.read_bytes()!=data:
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
        print(path)
