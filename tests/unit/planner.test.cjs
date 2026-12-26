// Test the actual pure planner functions from the shared page, with isolated state.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../../web/index.html'), 'utf8');
function section(start, end) {
  const a = source.indexOf(start);
  const b = source.indexOf(end, a + start.length);
  assert.ok(a >= 0 && b > a, 'Planner function boundaries changed');
  return source.slice(a, b);
}
const activity = {title:'Scrolling', cat:'Leisure', date:'2026-12-26', time:'12:00', min:75, rating:1};
function scoring(overrides = {}) {
  const db = {goals:[], matters:'Study mathematics', logs:[], budget:60, ...overrides};
  const api = new Function('db','goalOf','duration',
    section('function words(', 'function logRow(') + 'return {words, similarity, insight, nearestEntries};')(
    db, x => db.goals.find(g => g.id === x.goal), n => String(n) + 'm');
  return api;
}
test('unrelated low-rated long activity is flagged', () => assert.equal(scoring().insight(activity).low, true));
test('sleep and essential care are protected', () => assert.equal(scoring().insight({...activity, cat:'Sleep'}).low, false));
test('high-rated activity is protected', () => assert.equal(scoring().insight({...activity, rating:5}).low, false));
test('linked goals are protected', () => assert.equal(scoring({goals:[{id:'g',title:'Study'}]}).insight({...activity,goal:'g'}).low,false));
test('duration exactly at threshold is not flagged', () => assert.equal(scoring().insight({...activity,min:60}).low,false));
test('repeated low ratings can flag a short session', () => assert.equal(scoring({logs:[{...activity,date:'2026-12-24'},{...activity,date:'2026-12-25'}]}).insight({...activity,min:30}).low,true));
test('Unicode words match', () => {const a=scoring();assert.equal(a.similarity(a.words('کتاب پڑھنا'),a.words('کتاب')),0.5);});
const assign = new Function('ordered','minutes',
  section('function assignEntries(', '// Use original times') + 'return assignEntries;')(
  ls=>ls.sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time)),
  t=>Number(t.slice(0,2))*60+Number(t.slice(-2)));
const plan=[{id:'am',title:'Walk',cat:'Exercise',time:'08:00'},{id:'pm',title:'Walk',cat:'Exercise',time:'16:00'}];
const log={id:'log',title:'walk',cat:'Exercise',date:'2026-12-26',time:'15:45'};
test('nearest routine occurrence',()=>assert.ok(assign(plan,[log]).has('pm')));
test('explicit routine link wins',()=>assert.ok(assign(plan,[{...log,routine:'am'}]).has('am')));
test('wrong category is rejected',()=>assert.equal(assign(plan,[{...log,cat:'Other'}]).size,0));
test('equal distance follows timetable order',()=>assert.ok(assign(plan,[{...log,time:'12:00'}]).has('am')));
test('an entry is matched only once',()=>assert.equal(assign(plan,[log]).size,1));
function read(raw, valid = x => !!x && typeof x.name === 'string') {
  return new Function('localStorage','key','fresh','presets','categories','valid',
    section('let recovery = null;', 'async function recoveryCopy(')+'const value=readData(); return {value,recovery};')(
    {getItem:()=>raw}, 'test', ()=>({name:''}), [], [], valid);
}
test('valid stored profile loads',()=>assert.equal(read('{"custom":["Piano"],"name":"Sample"}').value.name,'Sample'));
test('malformed JSON enters recovery and preserves original',()=>{
  const result=read('{bad'); assert.equal(result.recovery.raw,'{bad'); assert.equal(result.value.name,'');
});
test('invalid structure enters recovery',()=>assert.equal(read('{"name":42}').recovery.raw,'{"name":42}'));
test('absent profile starts normally',()=>assert.equal(read(null).recovery,null));
test('empty or null stored JSON is not silently replaced',()=>{
  for(const raw of ['', 'null']) assert.equal(read(raw).recovery.raw,raw);
});

test('bounded history selection matches stable full sort', () => {
  const logs = Array.from({length:80}, (_,i)=>({...activity,id:'x'+i,title:['Read','Read notes','Read a book','Other'][i%4],date:'2026-12-'+String(1+i%20).padStart(2,'0'),time:'08:00',rating:1+i%5}));
  const a=scoring({logs});
  const x={...activity,title:'Read notes'};
  const tokens=a.words(x.title);
  const expected=logs.map(y=>({y,s:a.similarity(tokens,a.words(y.title))})).filter(z=>z.s>0).sort((p,q)=>q.s-p.s||q.y.date.localeCompare(p.y.date)).slice(0,5);
  assert.deepEqual(a.nearestEntries(x,tokens),expected);
});

function periods(logs = []) {
  const body = section('const pad =', 'const dateFormats =') +
    section('const goalMonday =', 'function rangeLabel(') +
    section('function goalStats(', 'function goalAmount(');
  return new Function('db','sum', body + 'return {goalWindow, goalStats};')(
    {logs}, rows => rows.reduce((n, r) => n + r.min, 0));
}
for (const [period, date, expected] of [
  ['weekly','2027-01-01',['2026-12-28','2027-01-03']],
  ['monthly','2024-02-29',['2024-02-01','2024-02-29']],
  ['monthly','2026-12-31',['2026-12-01','2026-12-31']],
  ['yearly','2026-04-01',['2026-01-01','2026-12-31']],
  ['daily','2026-03-08',['2026-03-08','2026-03-08']]
]) test(period+' bounds for '+date,()=>assert.deepEqual(periods().goalWindow({period},date),expected));
test('custom dates include both limits, excluding unlinked and out-of-window logs',()=>{
  const logs = [1,2,3,4].map(day=>({date:'2026-02-0'+day,goal:'g',min:25}));
  logs.push({...logs[1],goal:'other'});
  const result = periods(logs).goalStats({id:'g',period:'custom',from:logs[1].date,to:logs[2].date,min:51},logs[2].date);
  assert.deepEqual([result.value,result.done,result.pct],[50,false,98]);
});
test('quantity sums avoid rounding errors',()=>{
  const logs=[0.1,0.2].map(quantity=>({date:'2026-01-05',goal:'g',quantity}));
  const result=periods(logs).goalStats({type:'quantity',id:'g',target:0.3},logs[0].date);
  assert.deepEqual([result.value,result.done,result.pct],[0.3,true,100]);
});
test('milestones count once per period',()=>{
  const dates=['2026-03-03','2026-03-04'];
  const g={type:'milestones',milestones:[{dates},{dates:['2026-03-01']}]};
  assert.equal(periods().goalStats(g,dates[0]).pct,50);
});
test('quiet hours wrap at midnight and are half-open',()=>{
  const db={quietFrom:'22:00',quietTo:'06:00'};
  const quiet=new Function('db',section('function isQuiet(', 'function schedulePhone(')+'return isQuiet;')(db);
  assert.deepEqual(['21:59','22:00','00:00','05:59','06:00'].map(quiet),[false,true,true,true,false]);
  db.quietTo=db.quietFrom;
  assert.equal(quiet('22:00'),false);
});
test('optimized matching agrees with the full ranking on shuffled, tied and repeated logs',()=>{
  const logs=Array.from({length:280},(_,i)=>({...activity,id:i,title:['Walk','Walk far','Walk','Read book'][i%4],
    date:'2026-12-'+String(1+(i*17)%27).padStart(2,'0'),time:i%2?'09:00':'14:00'}));
  const uncached=scoring({logs});
  const memoized=new Function('db',section('function words(', 'function logRow(')+
    'renderMemo={words:new Map(),insights:new Map(),categories:null,sorted:new Set()};return {words,nearestEntries};')({logs});
  for(const row of logs.filter((_,i)=>i%7===0)){
    const actual=memoized.nearestEntries(row,memoized.words(row.title));
    assert.deepEqual(actual,uncached.nearestEntries(row,uncached.words(row.title)));
  }
});
