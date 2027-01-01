// Draws today's schedule as a 7 AM to 6 PM timeline, in the style of the KPI boards.
const C={cream:'#F0EEE9',cola:'#212322',mag:'#CB2D87',red:'#C75433',sun:'#F8CD46',blu:'#3B83A5'};
const COL={Service:C.blu,Sales:C.mag,Install:C.red};
const H0=7,H1=18;
// o.lines: [{g:group,n:names,jobs,off}]
function drawSched(cv,o,badge){const GROUPS=[];o.jobs=[];o.off=[];for(const l of o.lines){const q=GROUPS[GROUPS.length-1];if(q&&q[0]===l.g)q[2].push(l.n);else GROUPS.push([l.g,COL[l.g]||'#212322',[l.n]]);o.jobs.push(l.jobs);o.off.push(l.off)}const x=cv.getContext('2d'),F=(s,w)=>{x.font=w+' '+s+'px Jost, "Century Gothic", sans-serif'};
 const cut=(s,m)=>{if(x.measureText(s).width<=m)return s;while(s&&x.measureText(s+'…').width>m)s=s.slice(0,-1);return s.trim()+'…'};
 const T=(s,X,Y,{s:z=40,w=700,c=C.cola,a='left',max}={})=>{F(z,w);x.fillStyle=c;x.textAlign=a;x.textBaseline='alphabetic';x.fillText(max?cut(s,max):s,X,Y)};
 const wrap=(s,m,n)=>{const L=[];let l='';for(const w of s.split(/\s+/)){const t=l?l+' '+w:w;if(!l||x.measureText(t).width<=m)l=t;else{L.push(l);l=w}}L.push(l);if(L.length>n)L.splice(n-1,L.length,L.slice(n-1).join(' '));return L.map(q=>cut(q,m))};
 const R=(X,Y,W,H,c,r=0)=>{x.fillStyle=c;x.beginPath();x.roundRect(X,Y,W,H,r);x.fill()};
 R(0,0,1920,1080,C.cream);R(0,0,1920,100,C.cola);
 x.fillStyle=C.cream;x.globalAlpha=.13;for(let i=0;i<46;i++)for(let j=0;j<6;j++){x.beginPath();x.arc(1910-i*20+(j%2)*10,6+j*17.5,8.5*(1-i/46),0,7);x.fill()}x.globalAlpha=1;
 const k=document.createElement('canvas');k.width=badge.naturalWidth;k.height=badge.naturalHeight;const q=k.getContext('2d');q.drawImage(badge,0,0);q.globalCompositeOperation='source-in';q.fillStyle=C.cream;q.fillRect(0,0,k.width,k.height);x.drawImage(k,40,10,80*k.width/k.height,80);
 T("Today's schedule",124,73,{s:64,w:800,c:C.cream});T(o.day,1880,70,{s:48,w:800,a:'right',c:C.sun});
 const X0=372,X1=1872,PX=(X1-X0)/(H1-H0),Y0=152,Y1=1026,rh=(Y1-Y0)/o.lines.length,at=h=>X0+(Math.min(H1,Math.max(H0,h))-H0)*PX;
 for(let h=H0;h<=H1;h++){x.fillStyle=C.cola;x.globalAlpha=.2;x.fillRect(at(h)-1,Y0,2,Y1-Y0);x.globalAlpha=1;T((h%12||12)+(h<12?' AM':' PM'),h===H1?1900:at(h),138,{s:33,w:700,a:h===H1?'right':'center'})}
 let r=0;GROUPS.forEach(([g,c,names],gi)=>{const gy=Y0+r*rh,gh=rh*names.length;
  R(0,gy+(gi?3:0),66,gh-(gi?3:0),c);x.save();x.translate(47,gy+gh/2);x.rotate(-Math.PI/2);T(g,0,0,{s:44,w:800,a:'center',c:C.cream});x.restore();
  names.forEach((nm,ni)=>{const y=gy+ni*rh;if(ni){x.fillStyle=C.cola;x.globalAlpha=.35;x.fillRect(66,y-1,1920-66,2);x.globalAlpha=1}
   F(44,800);let z=44,L=nm.includes(',')?(nm.split(', ').length>2?[nm.split(', ').slice(0,2).join(', ')+',',nm.split(', ')[2]]:[nm.split(', ')[0]+',',nm.split(', ')[1]]):[nm];while(Math.max(...L.map(l=>x.measureText(l).width))>X0-110){z--;F(z,800)}
   L.forEach((l,i)=>T(l,86,y+rh/2+15-(o.off&&o.off[r+ni]?15:0)+(i-(L.length-1)/2)*z*1.04,{s:z,w:800}));
   if(o.off&&o.off[r+ni])T(o.off[r+ni],86,y+rh/2+(L.length>1?58:42),{s:27,w:500,max:X0-100});const J=o.jobs[r+ni]||[];if(!J.length)T('Nothing scheduled',X0+24,y+rh/2+12,{s:34,w:500});
   J.forEach(j=>{const X=at(j.a)+4,W=at(j.b)-at(j.a)-8,Yb=y+9,Hb=rh-18,ev=j.st==='event',now=j.st==='now'||ev&&!j.off,done=j.st==='done',tc=now?C.cream:C.cola,m=W-28;
    R(X,Yb,W,Hb,C.cream,14);if(now)R(X,Yb,W,Hb,ev?C.cola:c,14);else if(j.off){x.globalAlpha=.13;R(X,Yb,W,Hb,C.cola,14);x.globalAlpha=1}else{if(!done){x.globalAlpha=.26;R(X,Yb,W,Hb,c,14);x.globalAlpha=1}x.strokeStyle=c;x.lineWidth=4;x.beginPath();x.roundRect(X+2,Yb+2,W-4,Hb-4,12);x.stroke()}
    let S=36,cl,jl,a1,a2;for(;;S--){a1=S+2;a2=Math.round(S*.85)+1;F(S,700);const w1=j.c.split(/\s+/).every(w=>x.measureText(w).width<=m);cl=wrap(j.c,done?m-30:m,9);F(a2-2,500);const w2=j.j.split(/\s+/).every(w=>x.measureText(w).width<=m);jl=wrap(j.j,m,9);if(S<=25||w1&&w2&&cl.length<3&&jl.length<3&&cl.length*a1+jl.length*a2<=Hb-8-(j.city?a2+2:0))break}
    F(S,700);cl=wrap(j.c,done?m-30:m,2);F(a2-2,500);jl=wrap(j.j,m,2);if(!j.j)jl=[];const cy=j.city?a2+2:0;let ty=Yb+(Hb-cl.length*a1-jl.length*a2-cy)/2;
    cl.forEach(l=>{T(l,X+14,ty+a1*.82,{s:S,w:700,c:tc});ty+=a1});jl.forEach(l=>{T(l,X+14,ty+a2*.8,{s:a2-2,w:500,c:tc});ty+=a2});if(j.city){const z=a2-2,by=ty+a2*.8+2,px=X+14+z*.3;x.fillStyle=tc;x.beginPath();x.arc(px,by-z*.48,z*.29,Math.PI*.85,Math.PI*.15);x.lineTo(px,by+z*.08);x.closePath();x.fill();x.fillStyle=now?c:C.cream;x.beginPath();x.arc(px,by-z*.48,z*.11,0,7);x.fill();F(z,700);T(j.city,X+14+z*.78,by,{s:z,w:700,c:tc,max:m-z*.78})}
    if(done){x.strokeStyle=c;x.lineWidth=7;x.lineCap=x.lineJoin='round';x.beginPath();x.moveTo(X+W-40,Yb+26);x.lineTo(X+W-31,Yb+35);x.lineTo(X+W-16,Yb+15);x.stroke()}})});
  r+=names.length;if(gi<GROUPS.length-1){R(0,Y0+r*rh-4,1920,8,C.cola)}});
 x.fillStyle=C.cola;x.fillRect(0,Y0-3,1920,4);
 R(0,Y1,1920,54,C.cola);T(o.upd,40,1063,{s:28,w:500,c:C.cream});
 let kx=1880;const key=(t,f)=>{F(28,700);const w=x.measureText(t).width;T(t,kx,1063,{s:28,c:C.cream,a:'right'});kx-=w+48;f(kx);kx-=30};
 key('Done',X=>{x.strokeStyle=C.cream;x.lineWidth=6;x.lineCap=x.lineJoin='round';x.beginPath();x.moveTo(X+4,1054);x.lineTo(X+14,1063);x.lineTo(X+32,1042);x.stroke()});
 key('On site',X=>R(X,1040,34,26,C.cream,6));key('Coming up',X=>{x.strokeStyle=C.cream;x.lineWidth=4;x.beginPath();x.roundRect(X+2,1042,30,22,5);x.stroke()});
 if(o.note)T(o.note,960,1063,{s:28,w:700,a:'center',c:C.sun})}
