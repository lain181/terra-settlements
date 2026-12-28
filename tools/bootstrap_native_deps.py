#!/usr/bin/env python3
"""Download exact official open-source JDK/Fabric and Mojang-server inputs locally.
Do not redistribute the Mojang server or proprietary dependencies."""
import concurrent.futures, hashlib, json, os, pathlib, subprocess, zipfile, tarfile
import argparse
cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("directory",type=pathlib.Path,help="A private dependency directory OUTSIDE your source checkout");cli.add_argument("--client-textures",action="store_true",help="Fetch the official 26.3 client to reconstruct local saved-world views; never redistribute the client.")
cfg=cli.parse_args();p=cfg.directory.resolve()
if p==pathlib.Path(__file__).resolve().parents[1] or pathlib.Path(__file__).resolve().parents[1] in p.parents:raise SystemExit("Use a separate dependency directory outside this checkout.")
p.mkdir(parents=True,exist_ok=True)
def get(url,name,hashes=(),timeout=240):
  f=p/name
  def valid(f):
    return f.exists() and all(hashlib.file_digest(open(f,'rb'),alg).hexdigest()==v for alg,v in hashes)
  if not valid(f):
    f.parent.mkdir(parents=True,exist_ok=True)
    t=f.with_suffix(f.suffix+'.part')
    subprocess.run(['curl','-LfS','--retry','2','--max-time',str(timeout),url,'-o',str(t)],check=True)
    assert valid(t),str(t)
    os.replace(t,f)
  return f
files=[('https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5.1%2B2/OpenJDK25U-jdk_x64_linux_hotspot_25.0.5.1_2.tar.gz','jdk25.tar.gz',[('sha256','760f91b22c3efc9bd1b64ff950598231be82928cc807e30691a0e7a2995a62c0')]),('https://piston-data.mojang.com/v1/objects/33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c/server.jar','server-26.3.jar',[('sha1','33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c')]),('https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/0.166.2+26.3/fabric-api-0.166.2+26.3.jar','fabric-api-0.166.2+26.3.jar',[])]
if cfg.client_textures:
  files.append(('https://piston-data.mojang.com/v1/objects/e877b6a07acd633fb3bb475002175cec036e7b87/client.jar','client.jar',[('sha1','e877b6a07acd633fb3bb475002175cec036e7b87')]))
profile=json.load(open(get('https://meta.fabricmc.net/v2/versions/loader/26.3/0.20.1/server/json','fabric-profile.json')))
for x in profile['libraries']:
  g,a,v=x['name'].split(':'); name=f'{a}-{v}.jar'; dest=name if a=='fabric-loader' else 'fabric-libs/'+name
  files.append((x['url']+g.replace('.','/')+'/'+a+'/'+v+'/'+name,dest,[('sha256',x['sha256'])] if x.get('sha256') else []))
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex: list(ex.map(lambda x:get(*x),files))
if not (p/'jdk25/bin/javac').exists():
  (p/'jdk25').mkdir(exist_ok=True)
  subprocess.run(['tar','xf',str(p/'jdk25.tar.gz'),'--strip-components=1','-C',str(p/'jdk25')],check=True)
for parent,filename,prefixes in [('mc-unpacked','server-26.3.jar',('META-INF/versions/','META-INF/libraries/')),('fabric-api-unpacked','fabric-api-0.166.2+26.3.jar',('META-INF/jars/',))]:
  with zipfile.ZipFile(p/filename) as z:
    for s in z.namelist():
      if s.startswith(prefixes):z.extract(s,p/parent)
for target,name in [('server-26.3.jar','server.jar'),('fabric-loader-0.20.1.jar','fabric-loader.jar'),('fabric-api-0.166.2+26.3.jar','fabric-api.jar')]:
  if not (p/name).exists():(p/name).symlink_to(target)
deps=sorted((p/'mc-unpacked').rglob('*.jar'))+sorted((p/'fabric-api-unpacked').rglob('*.jar'))+sorted((p/'fabric-libs').rglob('*.jar'))+[p/'fabric-loader.jar']
(p/'alpha8-classpath.txt').write_text(':'.join(map(str,deps)))
subprocess.run([str(p/'jdk25/bin/java'),'-version'],check=True)
print('Verified dependency paths:',len(deps))
