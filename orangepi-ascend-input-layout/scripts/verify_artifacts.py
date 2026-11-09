import hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 r=subprocess.run([sys.executable,str(ROOT/'scripts/analyze.py'),'--check'],capture_output=True,text=True)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 meta=json.loads((ROOT/'metadata.json').read_text(encoding='utf-8'))
 assert meta['category'] in ['昇腾','鲲鹏'] and 3<=len(meta['tags'])<=6 and len(set(meta['tags']))==len(meta['tags'])
 assert set(meta)=={'title','category','tags'}
 blog=(ROOT/'blog.md').read_text(encoding='utf-8')
 assert blog.splitlines()[0]=='# '+meta['title']
 assert not re.search(r'20\d{2}[-/年]\d{1,2}[-/月]\d{1,2}|今天|昨天|实验日期|发布日期',blog)
 for url in re.findall(r'https?://[^\s)>\]]+',blog):assert url.startswith('https://github.com/'),url
 for doc in ['blog.md','README.md','sources.md','PUBLICATION.md']:
  text=(ROOT/doc).read_text(encoding='utf-8')
  for target in re.findall(r'\]\(([^)]+)\)',text):
   if re.match(r'^[a-zA-Z]+:|^#',target):continue
   assert (ROOT/target.split('#',1)[0]).exists(),f'Broken link: {doc} -> {target}'
 manifest=ROOT/'manifest-sha256.txt';assert manifest.is_file();count=0
 for line in manifest.read_text(encoding='utf-8').splitlines():
  digest,relative=line.split('  ',1);p=ROOT/relative
  assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==digest,relative
  count+=1
 if (ROOT/'measurements/source-sha256.txt').is_file():
  for line in (ROOT/'measurements/source-sha256.txt').read_text().splitlines():
   digest,relative=line.split('  ',1)
   assert hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()==digest,relative
 if (ROOT/'models/digits_b32.om').is_file():
  run=json.loads((ROOT/'measurements/formal/run.json').read_text())
  for name,key in [('digits_b32.om','model_sha256'),('test_data.npz','data_sha256')]:
   assert hashlib.sha256((ROOT/'models'/name).read_bytes()).hexdigest()==run[key]
 print(f'PASS: statistics, source identity, {count} manifest hashes, links/style and category/tags.')
if __name__=='__main__':main()
