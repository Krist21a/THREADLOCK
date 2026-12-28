'use strict';
const $=q=>document.querySelector(q), fmt=(x,n=3)=>Number(x).toFixed(n),scene=$('#scene'),slider=$('#scrub'), names={fixed:'保持 · 定时',late:'先松手',active:'保持 · 触觉'}, colors=['#6844c5','#c06928','#16857c'];
const phases={ready:'准备',position:'无名指接近',engage:'钩住前缘',open:'无名指开盖',back:'退出前缘',lift_hook:'钩尖离开',retract:'抬手',to_pick:'移向供料区',verify:'检查开角',approach:'接近排线',settle:'稳定',pinch:'拇食指夹持',grasp:'夹持确认',lift:'抬带',stabilize:'稳定',transport:'双臂运输',lower:'靠近插口',align:'斜视校准',insert:'平行插入',advance:'微进给',seat:'接触背挡',hold:'保持插深',release_tail:'后爪释放',land:'前端降高',preload:'保持支撑',address:'中指接近',sweep:'中指推盖',press:'压盖',dwell:'载荷转移',unload:'逐级卸力',spread:'拇食指分离',clear:'中指退出',withdraw:'双臂撤离',free:'静置',proof_open:'开盖扰动',rest:'恢复',proof_pull:'尾部回拉',recover:'机械保持复核'};
const M=new Float32Array(lab.matrices), gl=scene.getContext('webgl2',{antialias:true,preserveDrawingBuffer:true});
let yaw=-1.12, tilt=.37, span=232, detail=false, hide=false, play=false;
const index=(n,b)=>16*(n*lab.names.length+b);
function dim(el){let f=Math.min(2,devicePixelRatio||1),w=Math.round(el.clientWidth*f),h=Math.round(el.clientHeight*f);if(el.width!==w||el.height!==h){el.width=w;el.height=h}return [w,h]}
let draw;
if(gl){
const p=gl.createProgram();function sh(t,src){const s=gl.createShader(t);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));gl.attachShader(p,s)}
sh(gl.VERTEX_SHADER,`#version 300 es
layout(location=0) in vec3 pos;
uniform mat4 body;
uniform vec3 center,up,eye,right;
uniform vec2 scale;
out vec3 v;
void main(){vec3 w=(body*vec4(pos,1.)).xyz-center;v=vec3(dot(right,w),dot(up,w),dot(eye,w));gl_Position=vec4(v.xy*scale,-v.z/650.,1.);}`);
sh(gl.FRAGMENT_SHADER,`#version 300 es
precision highp float;
uniform vec3 color;
in vec3 v;
out vec4 frag;
void main(){vec3 n=normalize(cross(dFdx(v),dFdy(v)));vec3 l=normalize(vec3(-.45,.65,.75));
float k=.52+.49*max(0.,dot(n,l))+.12*max(0.,dot(n,normalize(vec3(.5,-.5,.5))));
vec3 spec=vec3(.19)*pow(max(0.,dot(n,normalize(l+vec3(0.,0.,1.)))),27.);frag=vec4(k*color+spec+.024,1.);}`);
gl.linkProgram(p);gl.useProgram(p);gl.enable(gl.DEPTH_TEST);gl.enableVertexAttribArray(0);
const u=Object.fromEntries(['eye','right','up','center','scale','body','color'].map(k=>[k,gl.getUniformLocation(p,k)]));
const parts=lab.shapes.map(([i,c,data])=>{const a=new Float32Array(data),buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,a,gl.STATIC_DRAW);return {i,c,buffer,n:a.length/3}});
draw=n=>{
let [w,h]=dim(scene),a=Math.cos(yaw),b=Math.sin(yaw),s=Math.sin(tilt),c=Math.cos(tilt);
gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
gl.uniform3f(u.eye,c*a,c*b,s);gl.uniform3f(u.right,-b,a,0);gl.uniform3f(u.up,-s*a,-s*b,c);
let l=index(n,1);gl.uniform3fv(u.center,detail?[1.6,0,1.2]:[M[l+12]-4,M[l+13]-2,M[l+14]-53]);
gl.uniform2f(u.scale,2*Math.min(w,h)/w/span,2*Math.min(w,h)/h/span);
for(const t of parts){if(hide&&lab.names[t.i]==='socket')continue;let base=index(n,t.i);gl.uniformMatrix4fv(u.body,false,M.subarray(base,base+16));gl.uniform3fv(u.color,t.c);gl.bindBuffer(gl.ARRAY_BUFFER,t.buffer);gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);gl.drawArrays(gl.TRIANGLES,0,t.n)}
};
}else{
 const ctx=scene.getContext('2d');draw=n=>{const [w,h]=dim(scene);ctx.clearRect(0,0,w,h);ctx.fillStyle='#6946b8';ctx.font='18px sans-serif';ctx.fillText('WebGL 2 不可用 · 关节投影',15,h-60);
 const xy=i=>{const j=index(n,i),l=index(n,1);const x=M[j+12]-M[l+12],y=M[j+13]-M[l+13],z=M[j+14]-M[l+14]+50,r=Math.min(w,h)/span;return [w/2+r*(y*Math.cos(yaw)-x*Math.sin(yaw)),h/2-r*(z*Math.cos(tilt)-Math.sin(tilt)*(x*Math.cos(yaw)+y*Math.sin(yaw)))]};
 ctx.lineWidth=6;ctx.strokeStyle='#534572';for(let i of [2,7,12,17]){ctx.beginPath();ctx.moveTo(...xy(1));for(let k=i;k<i+5;k++)ctx.lineTo(...xy(k));ctx.stroke()}};
}
let drag=null;scene.onpointerdown=e=>{scene.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]};scene.onpointermove=e=>{if(!drag)return;yaw-=(e.clientX-drag[0])*.008;tilt=Math.max(-1.45,Math.min(1.45,tilt+(e.clientY-drag[1])*.007));drag=[e.clientX,e.clientY];draw(+slider.value)};scene.onpointerup=scene.onpointercancel=()=>drag=null;
scene.onwheel=e=>{e.preventDefault();span=Math.max(6,Math.min(550,span*Math.exp(e.deltaY*.001)));draw(+slider.value)};
function view(micro){detail=micro;span=detail?30:232;yaw=detail?-1.95:-1.12;tilt=detail?.28:.37;$('#wide').classList.toggle('on',!detail);$('#closeup').classList.toggle('on',detail);draw(+slider.value)}
$('#wide').onclick=()=>view(false);$('#closeup').onclick=()=>view(true);$('#cut').onclick=()=>{$('#cut').classList.toggle('on',hide=!hide);draw(+slider.value)};
function show(){const n=+slider.value,r=lab.read[n];draw(n);$('#phase').textContent=phases[lab.labels[n]]||lab.labels[n];$('#stamp').textContent='SAMPLE　'+String(n).padStart(4,'0')+'　/　H02';$('#clock').textContent=fmt(n/100,2)+' s';$('#values').innerHTML=['最浅角','最深角','开角','两指夹持','工具法向力','压条力','回拉'].map((label,i)=>'<div>'+label+'<b>'+fmt(r[i],i===2?2:3)+[' mm',' mm','°',' N',' N',' N',' N'][i]+'</b></div>').join('')}
let time0=0;function pause(){play=false;$('#go').textContent='播放'}function tick(t){if(!play)return;slider.value=Math.min(1247,Math.max(0,Math.round((t-time0)/10)));show();if(+slider.value>=1247)pause();else requestAnimationFrame(tick)}
$('#go').onclick=()=>{if(play){pause();return}if(+slider.value>=1247)slider.value=0;time0=performance.now()-10*slider.value;play=true;$('#go').textContent='暂停';requestAnimationFrame(tick)};
slider.oninput=()=>{pause();show()};$('#stages').onclick=e=>{if(!e.target.dataset.i)return;pause();slider.value=e.target.dataset.i;show()};
const keys=Object.keys(names), plot=$('#plot'),cmp=$('#compare');
$('#legend').innerHTML=keys.map((k,i)=>'<b style="color:'+colors[i]+'">━ '+names[k]+'</b>').join('');
function chart(){
 const [w,h]=dim(plot),ctx=plot.getContext('2d'),f=w/plot.clientWidth,W=w/f,H=h/f,ix=+cmp.value,X=i=>40+(W-55)*i/333;
 ctx.setTransform(f,0,0,f,0,0);ctx.clearRect(0,0,W,H);ctx.font='12px Segoe UI, sans-serif';
 for(let j=0;j<2;j++){
 const y=25+j*134,Y=v=>y+96-v*96/(j?.28:4);ctx.fillStyle='#625978';ctx.fillText(j?'压条载荷  /  N':'最浅角深度  /  mm',5,y-6);
 for(let v of j?[0,.12,.24]:[0,2,4]){ctx.fillText(v,3,Y(v)+4);ctx.fillStyle='#ebe6f4';ctx.fillRect(38,Y(v),W-54,1);ctx.fillStyle='#625978'}
 keys.forEach((k,r)=>{ctx.strokeStyle=colors[r];ctx.lineWidth=2;ctx.setLineDash(r===2?[3,4]:[]);ctx.beginPath();lab.cases[k].forEach((p,i)=>ctx.lineTo(X(i),Y(p[j])));ctx.stroke()});ctx.setLineDash([])}
 ctx.fillStyle='#2b2539';ctx.fillRect(X(ix),24,1,232);for(let i of [0,100,200,300])ctx.fillText(i/100+' s',X(i)-6,274);
 $('#readout').innerHTML='<h3>+'+fmt(ix/100,2)+' s</h3>'+keys.map((k,i)=>'<div style="color:'+colors[i]+'">'+names[k]+'<b>'+fmt(lab.cases[k][ix][0])+' mm</b></div>').join('')+'<small>三组压条力接近时，仍可能压住浅插的排线。两侧深度要另行检查。</small>';
}
cmp.oninput=chart;plot.onclick=e=>{cmp.value=333*(e.offsetX-40)/(plot.clientWidth-55);chart()};
$('#scores').innerHTML=keys.map(k=>{const t=lab.stats[k];return '<tr><td>'+names[k]+'</td><td>'+t.pass_n+' / 20</td><td>'+t.wilson.map(v=>fmt(v*100,1)+'%').join(' – ')+'</td><td>'+fmt(t.medians.backslide_mm)+' mm</td><td>'+t.medians.shoe_jaw_ms+' ms</td></tr>'}).join('');
$('#neg').innerHTML=lab.controls.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('');
$('#films').onclick=e=>{let f=e.target.dataset.f;if(!f)return;$('#films .on').classList.remove('on');e.target.classList.add('on');const v=$('video');v.src='media/'+f+'.mp4';$('#frames').href='media/'+f+'.csv';v.play().catch(()=>{})};
addEventListener('resize',()=>{show();chart()});show();chart();
