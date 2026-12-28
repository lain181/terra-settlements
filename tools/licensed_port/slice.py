"""Read the verified release's one required region, without unpacking the world or player files."""
from functools import lru_cache
from pathlib import Path
import hashlib, shutil, sys, tempfile, zipfile
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from mca_reader import block
SHA256='fa7127b8c1a92ef5d1adbca1f3d166a1674e429696e8f5ab2f96059e967824eb'
def open_source(zip_path):
 source=Path(zip_path)
 with source.open('rb') as f:
  if hashlib.file_digest(f,'sha256').hexdigest()!=SHA256:raise ValueError('Not the documented Medieval Port City 3.0.21 archive')
 temp=tempfile.TemporaryDirectory(prefix='terra-port-source-'); dst=Path(temp.name)/'r.-1.-1.mca'
 with zipfile.ZipFile(source) as archive,archive.open('Port Medieval City/region/r.-1.-1.mca') as src,dst.open('wb') as dest:shutil.copyfileobj(src,dest)
 @lru_cache(maxsize=8192)
 def read(x,y,z):
  if x//512!=-1 or z//512!=-1:raise ValueError('Bounds outside the licensed source cut')
  name,props=block(temp.name,x,y,z);return {'Name':name,**({'Properties':props} if props else {})}
 return read,temp
