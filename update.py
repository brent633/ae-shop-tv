"""Shop TV update. Holds no numbers and no key.
update.py --key K --month 2027-01 --data months.json [--goals goals.json] [--line "December 30, 2026, 3 AM"] [--out folder]
months.json: {"2026-12": {...}, "2027-01": {...}}. Writes boards-*.bin and version.txt here. Commit and push after.
Numbers are also kept, scrambled, in data.bin. --data is optional and adds to or replaces what is there.
--report file.xlsx   ServiceTitan "Business Unit Dashboard - Revenue", Month To Date. Goes in the month the report covers.
--values '{"Residential HVAC - AOR": 1.0, ...}' --range "12/01/26 - 12/29/26"   same thing when only the numbers are at hand
--reviews 93 --members 119 --stamp-month 2026-12   totals counted for that month
--members-report file.xlsx   ServiceTitan "Membership Summary Report". Adds up Active At End. Goes in the month the report ends in.
--at "4 AM"   time shown with the date
update.py --key K --pack-app index.html --fonts folder   (after the KPI boards page changes)
"""
import argparse,base64,glob,hashlib,json,os,subprocess,sys
def need(m,p=None):
    try:return __import__(m)
    except ImportError:subprocess.check_call([sys.executable,'-m','pip','install','-q','--break-system-packages',p or m]);return __import__(m)
need('cryptography');need('playwright')
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms
H=os.path.dirname(os.path.abspath(__file__))
def x(k,n,b):return Cipher(algorithms.ChaCha20(k,b'\0\0\0\0'+n),None).encryptor().update(b)
def seal(k,b):n=os.urandom(12);return n+x(k,n,b)
a=argparse.ArgumentParser()
for f in('key','month','data','goals','line','out','pack-app','fonts','report','values','range','reviews','members','stamp-month','at','members-report','pack-schedule'):a.add_argument('--'+f)
a=a.parse_args();k=base64.urlsafe_b64decode(a.key.strip()+'=')
if a.pack_app:
    fonts={w:base64.b64encode(open(f'{a.fonts}/jost-latin-{w}-normal.woff2','rb').read()).decode() for w in('400','500','700','800')}
    open(H+'/app.bin','wb').write(seal(k,json.dumps({'html':open(a.pack_app).read(),'fonts':fonts}).encode()));print('app packed');sys.exit()
def unseal(b):return x(k,b[:12],b[12:])
if a.pack_schedule:open(H+'/tvsched.bin','wb').write(seal(k,open(a.pack_schedule).read().encode()));print('schedule script packed');sys.exit()
def add_schedule(h):
    """Puts a schedule slide after every two boards. schedule.py fills it. It is skipped until today's schedule is there."""
    p=h.split('<div class="s');S='<div class="s" title="Schedule" data-off="1"><img width="1920" height="1080"></div>'
    if len(p)!=10 or h.count('i=(i+1)%a.length;')!=1:sys.exit('The TV file has changed, so the schedule could not be added')
    out=p[0]
    for i,q in enumerate(p[1:],1):out+=('' if i<3 or i%2==0 else S)+'<div class="s'+q
    out=out.replace('i=(i+1)%a.length;','do{i=(i+1)%a.length}while(a[i].getAttribute("data-off"));')
    e=out.rindex('</body>');return out[:e]+'<script>'+unseal(open(H+'/tvsched.bin','rb').read()).decode()+'</script>'+out[e:]
BU={'aRev':['Residential HVAC - AOR','Commercial HVAC - Install'],'nRev':['Residential HVAC - RNC'],
 'sRev':['Residential HVAC - Service','Residential HVAC - Maintenance','Commercial HVAC - Service','Commercial HVAC - Maintenance']}
def read_report(f):
    need('openpyxl');import openpyxl,warnings;warnings.simplefilter('ignore')
    wb=openpyxl.load_workbook(f,data_only=True);rows=[r for r in wb.worksheets[0].iter_rows(values_only=True) if r[0] is not None]
    h=[str(c).strip() for c in rows[0]];c=h.index('Total Revenue');v={str(r[0]).strip():float(r[c] or 0) for r in rows[1:] if isinstance(r[0],str)}
    tot=[float(r[c] or 0) for r in rows[1:] if not isinstance(r[0],str)];rng=next(r[1] for w in wb.worksheets[1:] for r in w.iter_rows(values_only=True) if r[0]=='Date Range')
    if tot and abs(sum(v.values())-tot[-1])>.05:sys.exit('Report rows do not add up to its total: %.2f and %.2f'%(sum(v.values()),tot[-1]))
    return v,rng
def add_revenue(data,v,rng):
    import datetime as D
    a0,b0=[D.datetime.strptime(t.strip(),'%m/%d/%y') for t in rng.split(' - ')]
    if a0.day!=1 or (a0.year,a0.month)!=(b0.year,b0.month):sys.exit('Report is not one month to date: '+rng)
    known=sum(BU.values(),[]);odd=[n for n in v if n not in known];gone=[n for n in known if n not in v]
    if odd:sys.exit('Unknown business unit, ask Brent where it goes: '+', '.join(odd))
    if gone:sys.exit('Business unit missing from the report, so revenue would be too low. Tell Brent to add it to the report filter: '+', '.join(gone))
    m=b0.strftime('%Y-%m');d=data.setdefault(m,{});old={q:d.get(q) for q in BU}
    for q,ns in BU.items():d[q]=round(sum(v.get(n,0) for n in ns))
    d['upd']=b0.strftime('%Y-%m-%d')
    print('REVENUE',m,rng);[print(' ',q,old[q],'->',d[q]) for q in BU];print('  total %.2f'%sum(v.values()))
def add_members(data,f):
    need('openpyxl');import openpyxl,warnings,datetime as D;warnings.simplefilter('ignore')
    wb=openpyxl.load_workbook(f,data_only=True);rows=[r for r in wb.worksheets[0].iter_rows(values_only=True) if r[0] is not None]
    c=[str(x).strip() for x in rows[0]].index('Active At End');v={r[0]:int(r[c] or 0) for r in rows[1:] if isinstance(r[0],str)}
    tot=[int(r[c] or 0) for r in rows[1:] if not isinstance(r[0],str)];n=sum(v.values())
    if tot and tot[-1]!=n:sys.exit('Membership rows do not add up to the total: %d and %d'%(n,tot[-1]))
    rng=next(r[1] for w in wb.worksheets[1:] for r in w.iter_rows(values_only=True) if r[0]=='Date Range')
    m=D.datetime.strptime(rng.split(' - ')[1].strip(),'%m/%d/%y').strftime('%Y-%m')
    prev=max([q.get('mem') or 0 for q in data.values()]+[0])
    if n<prev*.9:sys.exit('Members fell from %d to %d, that looks wrong'%(prev,n))
    d=data.setdefault(m,{});d['mem']=n
    a0=D.datetime.strptime(rng.split(' - ')[0].strip(),'%m/%d/%y')
    if a0.day==1 and a0.strftime('%Y-%m')==m:
        c2=[str(x).strip() for x in rows[0]].index('New Sales');d['mSold']=sum(int(r[c2] or 0) for r in rows[1:] if isinstance(r[0],str));print('  sold this month',d['mSold'])
    else:print('  Report is not Month To Date, so memberships sold is left as it was. Range:',rng)
    plan={'mCare':'Excellence Care','mTot':'Excellence Total','mElite':'Excellence Elite'}
    for p0,name in plan.items():d[p0]=sum(z for t,z in v.items() if t.strip().startswith(name))
    if sum(d[p0] for p0 in plan)!=n:print('  A plan is not Care, Total or Elite, so the split is left off');[d.pop(p0) for p0 in plan]
    else:print('  Care %d, Total %d, Elite %d'%tuple(d[p0] for p0 in plan))
    print('MEMBERS',m,rng,prev,'->',n);[print('  %d %s'%(q,k0)) for k0,q in v.items() if q]
def num(a):return float(a.replace(',',''))
b=open(H+'/app.bin','rb').read()
try:app=json.loads(x(k,b[:12],b[12:]))
except Exception:sys.exit('Wrong key: could not open app.bin')
css=''.join('@font-face{font-family:Jost;font-weight:%s;src:url(data:font/woff2;base64,%s)}'%i for i in app['fonts'].items())
data={}
if os.path.exists(H+'/data.bin'):data=json.loads(unseal(open(H+'/data.bin','rb').read()))
if a.data:[data.setdefault(m,{}).update(v) for m,v in json.load(open(a.data)).items()]
if a.report:add_revenue(data,*read_report(a.report))
if a.values:add_revenue(data,{n:float(v) for n,v in json.loads(a.values).items()},a.range)
if a.members_report:add_members(data,a.members_report)
for f,q in((a.reviews,'rvw'),(a.members,'mem')):
    if f:
        d=data.setdefault(a.stamp_month or a.month,{});n=int(num(f));prev=max([v.get(q) or 0 for v in data.values()]+[0])
        if n<prev*.9:sys.exit('%s fell from %d to %d, that looks wrong'%(q,prev,n))
        d[q]=n;print(q,n)
if a.at and a.month in data:data[a.month]['at']=a.at
out=a.out or H;page='/tmp/ae-app.html';open(page,'w').write(app['html'])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    exe=next((e for e in('/usr/bin/google-chrome','/usr/bin/chromium','/usr/bin/chromium-browser') if os.path.exists(e)),None)
    try:br=p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
    except Exception:subprocess.check_call([sys.executable,'-m','playwright','install','--with-deps','chromium']);br=p.chromium.launch()
    pg=br.new_page();err=[];pg.on('pageerror',lambda e:err.append(str(e)))
    pg.route('**/fonts.googleapis.com/**',lambda r:r.fulfill(content_type='text/css',body=css))
    pg.goto('file://'+page);pg.wait_for_function('AE.ok',timeout=60000)
    pg.evaluate('([m,d,l])=>AE.set(m,d,l)',[a.month,data,a.line or ''])
    if a.goals and json.load(open(a.goals)):sys.exit('Goal changes are not supported here yet. Tell Brent.')
    tv=pg.evaluate('AE.tvFile()');u=pg.evaluate("()=>{const c=document.createElement('canvas');c.width=1920;c.height=1080;AE.draw(c,AE.BOARDS[0]);return c.toDataURL('image/png')}")
    open('/tmp/ae-revenue-board.png','wb').write(base64.b64decode(u.split(',')[1]))
    u=pg.evaluate("()=>{const c=document.createElement('canvas');c.width=1920;c.height=1080;AE.draw(c,AE.BOARDS[1]);return c.toDataURL('image/png')}");open('/tmp/ae-club-board.png','wb').write(base64.b64decode(u.split(',')[1]));br.close()
os.remove(page)
if err or len(tv)<1000000:sys.exit('The boards did not draw right: %s, size %d'%(err,len(tv)))
s=seal(k,add_schedule(tv).encode());v=hashlib.sha256(s).hexdigest()[:16]
for f in glob.glob(out+'/boards*.bin'):os.remove(f)
open(f'{out}/boards-{v}.bin','wb').write(s);open(out+'/version.txt','w').write(v);open(out+'/data.bin','wb').write(seal(k,json.dumps(data).encode()));print('ready',v,'- check /tmp/ae-revenue-board.png')
