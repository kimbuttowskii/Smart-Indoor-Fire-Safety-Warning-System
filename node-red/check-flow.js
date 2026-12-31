// Local, offline Node.js checks. No network or writes.
const fs=require("fs"),path=require("path"),assert=require("node:assert/strict");
const nodes=JSON.parse(fs.readFileSync(path.join(__dirname,'Lab7-FireSafety.json'),'utf8'));
const ids=new Map(nodes.map(n=>[n.id,n]));
assert.equal(ids.size,nodes.length);
for(const n of nodes){
 for(const k of ['z','group','ui','page','theme','tls',...(n.type==='mqtt in'?['broker']:[])])if(n[k])assert(ids.has(n[k]),n.id+' missing '+k);
 for(const w of (n.wires||[]).flat().concat(n.links||[]))assert(ids.has(w),w);
 if(n.type==='ui-group')assert(n.page);
 if(n.type==='function')new Function('msg','context','node',n.func);
}
assert.equal(nodes.filter(n=>n.type==='mqtt-broker').length,1);
assert(ids.get('f405e53cb8b6b4af').usetls);
assert.deepEqual(nodes.filter(n=>n.type==='ui-page').map(n=>n.path).sort(),['/page1','/security']);
console.log('PASS - graph, function syntax, pages, TLS broker');
const ctx={},node={status(){},warn(){}};
function run(id,msg){
 let n=ids.get(id),context=ctx[id]??=new Map();
 return new Function('msg','context','node',n.func)(msg,context,node)
}
const topic='campus/fire-safety-esp32/telemetry';
function frame(g=77,f=false){
 const gas=g>=1000;
 return {device:'fire-safety-esp32',mode:'PHYSICAL',test:false,sequence:4,uptimeMs:1871,gasValue:g,threshold:1000,gasDetected:gas,flameDetected:f,ledState:gas||f,buzzerState:gas||f,servoState:f,status:['NORMAL','GAS WARNING','INFRARED WARNING','COMBINED WARNING'][+gas+2*f]};
}
function pipe(payload,source=topic,extra={}){
 let m={topic:source,payload,...extra};
 for(const id of ['6a5245afd8c8a8b7','c73212ccc10230d1','0fde8f6e18552601','d7c0aaa3fccb8701','4c18ea275f153070'])m=run(id,m);
 const [event,alert]=run('9f2d289c22a6178d',m);
 const files=run('667b8796f95ca0e6',event);
 const [summary,physical,health]=run('ac31000000000001',event);
 return {e:event.payload,alert,files,physical,s:summary.payload,health};
}
let n=pipe(frame());assert(n.physical && !n.alert && n.files[0]&&!n.files[2]);
assert.equal(n.s.active,1);
for(const [g,f] of [[1000,false],[80,true],[2500,true]]){
 const u=pipe(frame(g,f));assert(u.e.safety_warning&&u.physical&&!u.alert);
 const m=run('88422d01a592b4e6',u.physical);
 assert(run('bee397bc50df67da',m));assert.equal(run('bee397bc50df67da',m),null);
}
const test=ids.get('ac31000000000005');
let v=pipe(JSON.parse(test.payload),test.topic,{test:true});
assert(v.files[2]&&!v.files[0]&&!v.physical&&v.s.test.events===1&&v.s.live.events===4);
for(const p of [JSON.parse(test.payload),frame(5000),{...frame(),device:'other'},{...frame(),ledState:'false'},null]){
 let t=pipe(p);assert(t.files[1]&&!t.physical&&t.alert&&!t.e.test);
}
assert(!pipe(frame(),topic,{retain:true}).physical);
console.log('PASS - physical, gas, IR, combined, notification suppression, test separation and invalid data');
assert(pipe({temp:26,hum:55},'campus/sensor01/telemetry').e.valid);
assert(pipe({temp:26,hum:55},'campus/sensor02/telemetry').e.known_device);
assert.equal(pipe({temp:26,hum:55},'campus/unknown01/telemetry').e.type,'iot_unknown_device');
assert(pipe({temp:80,hum:55},'campus/sensor01/telemetry').e.sensor_anomaly);
const log=run('608ac60f94bd9b87',{payload:{type:'mqtt_connect',raw:"New client connected as fire-safety-esp32 (p2, c1, k60, u'fire-safety-esp32')."}});
assert.equal(log.payload.device,'fire-safety-esp32');
console.log('PASS - lab sensors, unknown identity, temperature anomaly, MQTT username');
for(const k of Object.keys(ctx))delete ctx[k];
let now=1000000;Date.now=()=>now;
for(let i=0;i<20;i++){n=pipe(frame());now+=10000}
assert(n.e.baseline_ready);let a=pipe(frame(220));assert(a.e.statistical_anomaly&&a.e.baseline_samples===20&&a.physical);
now+=35000;assert(!run('ac31000000000001',{payload:now})[0].payload.fresh);
now+=61000;
for(let i=1;i<=21;i++){n=pipe(frame()); if(i===11)assert.equal(n.e.rate_status,'elevated')}
assert(n.e.rate_alert&&n.alert&&n.files[1]);
console.log('PASS - learning, ADC outlier, stale status, elevated and excessive rate');
for(const [suffix,issue] of [['10','ADC range'],['11','inconsistent flags']]){
 const inject=ids.get('bfc00000000000'+suffix);
 const result=pipe(JSON.parse(inject.payload),inject.topic,{test:true});
 assert.equal(result.e.type,'telemetry_invalid');
 assert.deepEqual(result.e.issues,[issue]);
 assert(!result.physical && result.files[2] && !result.files[0] && !result.files[1]);
}
const reset=ids.get('8bf00f0e04f87f4f');
const target=reset.wires[0][0];
const state=ctx[target];
const live=JSON.stringify(state.get('statisticalBaselines'));
assert(live && live!=='{}');
const resetResult=run(target,{reset_baseline:reset.props.find(p=>p.p==='reset_baseline').v,test:true});
assert(resetResult.payload.test);
assert.deepEqual(state.get('testStatisticalBaselines'),{});
assert.equal(JSON.stringify(state.get('statisticalBaselines')),live);
console.log('PASS - ST10, ST11 and independent test baseline reset');
