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
