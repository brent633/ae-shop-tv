"""Reads one day's schedule from ServiceTitan (read only). The log of this project is public: print counts and field names only, never names, cities or keys."""
import os,sys,re,json,time,base64,hashlib,subprocess,datetime as D,urllib.request as U,urllib.parse as P,urllib.error,collections
from zoneinfo import ZoneInfo
TZ=ZoneInfo('America/New_York');T=os.environ['ST_TENANT_ID'].strip()
def call(req,what):
    req.add_header('User-Agent','AE-Shop-TV/1.0');req.add_header('Accept','application/json')
    try:return json.load(U.urlopen(req,timeout=40))
    except urllib.error.HTTPError as e:
        try:b=json.load(e);m=str(b.get('error') or b.get('title') or '')[:120]
        except Exception:m='(not a ServiceTitan message, '+str(e.headers.get('Server'))+')'
        raise SystemExit(f'{what}: ServiceTitan said {e.code} {m}')
def token():
    b=P.urlencode(dict(grant_type='client_credentials',client_id=os.environ['ST_CLIENT_ID'].strip(),client_secret=os.environ['ST_CLIENT_SECRET'].strip())).encode()
    return call(U.Request('https://auth.servicetitan.io/connect/token',b,{'Content-Type':'application/x-www-form-urlencoded'}),'Sign-in')['access_token']
def get(tok,path,**q):
    out=[];page=1;area,name=path.split('/')
    while True:
        r=call(U.Request(f'https://api.servicetitan.io/{area}/v2/tenant/{T}/{name}?'+P.urlencode(dict(q,page=page,pageSize=200)),headers={'Authorization':tok,'ST-App-Key':os.environ['ST_APP_KEY'].strip()}),name)
        out+=r['data']
        if not r.get('hasMore'):return out
        page+=1
def byid(tok,path,ids):
    ids=sorted({i for i in ids if i});o={}
    for k in range(0,len(ids),50):o.update({x['id']:x for x in get(tok,path,ids=','.join(map(str,ids[k:k+50])))})
    return o
def fetch(day):
    tok=token();a=D.datetime.combine(day,D.time(),TZ);b=a+D.timedelta(days=1);z=lambda t:t.astimezone(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    ap=get(tok,'jpm/appointments',startsOnOrAfter=z(a),startsBefore=z(b));asg=[]
    for k in range(0,len(ap),50):asg+=get(tok,'dispatch/appointment-assignments',appointmentIds=','.join(str(x['id']) for x in ap[k:k+50]))
    ev=get(tok,'dispatch/non-job-appointments',startsOnOrAfter=z(a),startsBefore=z(b));jobs=byid(tok,'jpm/jobs',[x['jobId'] for x in ap])
    return dict(ap=ap,asg=asg,ev=ev,jobs=jobs,tech={x['id']:x for x in get(tok,'settings/technicians')},types={x['id']:x for x in get(tok,'jpm/job-types')},cust=byid(tok,'crm/customers',[x['customerId'] for x in jobs.values()]),loc=byid(tok,'crm/locations',[x['locationId'] for x in jobs.values()]))
OFF=re.compile(r'\b(off|pto|sick|vacation|leave|holiday|personal|doctor|dr|appt|appointment)\b',re.I)
when=lambda s:D.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(TZ)
def tidy(s):
    s=' '.join(str(s or '').split());return s.title() if s and (s.islower() or s.isupper()) else s
def lines(f,day,cfg):
    """cfg: [[group,[first names]],...]. Returns jobs per line, a note per line (who is off), and people who are booked but have no line."""
    G=lambda d,i:d.get(i) or d.get(str(i)) or {}
    h=lambda t:(t-D.datetime.combine(day,D.time(),TZ)).total_seconds()/3600
    J=[[] for _ in cfg];note=['' for _ in cfg];extra={}
    first={i:str(t.get('name','')).split()[0] for i,t in((int(k),v) for k,v in f['tech'].items()) if t.get('name')}
    line=lambda n:next((i for i,(g,m) in enumerate(cfg) if n in m),None)
    def put(who,job):
        for i in sorted({line(n) for n in who if line(n) is not None}):J[i].append(dict(job))
        for n in {n for n in who if line(n) is None}:extra.setdefault(n,[]).append(dict(job))
    for a in f['ap']:
        if a['status'] in('Canceled','Cancelled') or a.get('active') is False:continue
        j=G(f['jobs'],a['jobId']);s,e=when(a['start']),when(a['end'])
        st={'Working':'now','Done':'done'}.get(a['status'],'')
        who=[first.get(x['technicianId']) or x['technicianName'].split()[0] for x in f['asg'] if x['appointmentId']==a['id'] and x.get('active',True)]
        put(who or ['Not assigned'],dict(a=h(s),b=max(h(e),h(s)+.75),c=tidy(G(f['cust'],j.get('customerId')).get('name')),j=G(f['types'],j.get('jobTypeId')).get('name',''),city=tidy((G(f['loc'],j.get('locationId')).get('address') or {}).get('city')),st=st))
    ev={}
    for v in f['ev']:
        s=when(v['start']);p=[int(q) for q in re.split(r'[.:]',str(v['duration']))[-3:]];e=s+D.timedelta(hours=p[0],minutes=p[1],seconds=p[2])
        if v.get('active') is False or s.date()!=day:continue
        n=first.get(v['technicianId']);nm=tidy(v['name']);nm='Off' if OFF.search(v['name'] or '') else nm[:1].upper()+nm[1:]
        if n:ev.setdefault((h(s),h(e),nm),set()).add(n)
    for (s,e,nm),who in sorted(ev.items(),key=lambda q:q[0][:2]):
        for i in sorted({line(n) for n in who if line(n) is not None}):
            m=[n for n in cfg[i][1] if n in first.values()];here=[n for n in m if n in who]
            if nm=='Off' and len(here)<len(m):note[i]=(note[i]+', ' if note[i] else '')+' and '.join(here)+' off'
            else:J[i].append(dict(a=s,b=e,c=nm if len(here)==len(m) else ' and '.join(here)+': '+nm,j='',city='',st='event',off=nm=='Off'))
        for n in {n for n in who if line(n) is None and nm!='Off'}:extra.setdefault(n,[]).append(dict(a=s,b=e,c=nm,j='',city='',st='event'))
    for l in J+list(extra.values()):
        l.sort(key=lambda q:(q['a'],q['b']))
        for a,b in zip(l,l[1:]):
            if a['a']<b['a']<a['b']:a['b']=max(a['a']+.75,b['a'])
        l[:]=[q for q in l if q['b']>7]
        for q in l:q['a']=min(max(q['a'],7),17.25);q['b']=max(q['b'],q['a']+.75)
    out=[dict(g=g,n=', '.join(m),jobs=J[i],off=note[i]) for i,(g,m) in enumerate(cfg)]
    return out+[dict(g='Other',n=n,jobs=l,off='') for n,l in sorted(extra.items()) if l][:3]

H=os.path.dirname(os.path.abspath(__file__))
def mykey():
    """This job's own key, made from the ServiceTitan secret. It only opens names.bin (who is on which line)."""
    from nacl import public
    return public.PrivateKey(hashlib.sha256(b'ae-shop-tv names '+os.environ['ST_CLIENT_SECRET'].strip().encode()).digest())
def lock(b):
    """Locks data so that only the TV can open it. schedule.pub can only close the lock."""
    from nacl import public,encoding,utils
    e=public.PrivateKey.generate();n=utils.random(24);p=public.PublicKey(open(H+'/schedule.pub').read().strip().encode(),encoding.Base64Encoder())
    return bytes(e.public_key)+n+public.Box(e,p).encrypt(b,n).ciphertext
def push(b,at):
    o='/tmp/out';subprocess.run(['rm','-rf',o]);os.makedirs(o);open(o+'/schedule.bin','wb').write(b)
    g=lambda *a:subprocess.run(['git','-C',o,'-c','user.name=schedule','-c','user.email=noreply@github.com',*a],check=True,capture_output=True)
    g('init','-q','-b','schedule');g('add','-A');g('commit','-q','-m','Schedule');g('push','-q','-f',f"https://x-access-token:{os.environ['TOKEN']}@github.com/{os.environ['GITHUB_REPOSITORY']}.git",'schedule')
def main():
    from nacl import public,encoding
    from playwright.sync_api import sync_playwright
    cfg=json.loads(public.SealedBox(mykey()).decrypt(open(H+'/names.bin','rb').read()))
    b64=lambda f:base64.b64encode(open(H+'/board/'+f,'rb').read()).decode()
    css=''.join("@font-face{font-family:Jost;font-weight:%d;src:url(data:font/woff2;base64,%s)}"%(w,b64(f'jost-latin-{w}-normal.woff2')) for w in(500,700,800))
    t0=time.time();old=None;bad=0
    with sync_playwright() as p:
        br=p.chromium.launch(channel='chrome');pg=br.new_page();pg.set_content(f'<style>{css}</style><img id=b src="data:image/png;base64,{b64("badge.png")}"><script>{open(H+"/board/board.js").read()}</script>')
        while True:
            now=D.datetime.now(TZ)
            try:
                ln=lines(fetch(now.date()),now.date(),cfg);bad=0
                k=json.dumps(ln,sort_keys=True)
                if k!=old or now.minute%5==0:
                    at=now.strftime('%-I:%M %p');o=dict(day=now.strftime('%A, %B %-d'),upd='Updated '+at,lines=ln)
                    img=pg.evaluate("async o=>{await Promise.all([800,700,500].map(w=>document.fonts.load(w+' 40px Jost')));const i=document.getElementById('b');await i.decode();const c=document.createElement('canvas');c.width=1920;c.height=1080;drawSched(c,o,i);return c.toDataURL('image/jpeg',.88)}",o)
                    push(lock(json.dumps(dict(day=str(now.date()),img=img)).encode()),at);print(now.strftime('%H:%M:%S'),'sent' if k!=old else 'same, new time',len(ln),'lines',sum(len(l['jobs']) for l in ln),'items',flush=True);old=k
            except (SystemExit,Exception) as e:
                bad+=1;print(now.strftime('%H:%M:%S'),'problem:',e if isinstance(e,SystemExit) else type(e).__name__,flush=True)
                if bad>4:br.close();sys.exit(1)
            h=now.hour+now.minute/60
            if '--once' in sys.argv or not 5.6<=h<10 or time.time()-t0>26*60:break
            time.sleep(max(5,60-(D.datetime.now(TZ)-now).total_seconds()))
        br.close()
if __name__=='__main__':
    if '--key' in sys.argv:
        from nacl import encoding
        print('names key',mykey().public_key.encode(encoding.Base64Encoder()).decode())
    else:main()
