"""Same-process synthetic rendering benchmark. Never reads a real profile."""
import json
import os
import statistics
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium")
    for url in os.getenv("DAYCOMPASS_URL", "http://127.0.0.1:17349/").split(","):
        page = browser.new_page(viewport={"width":390, "height":840}, reduced_motion="reduce")
        page.goto(url)
        page.get_by_role("button", name="Skip setup").click()
        for n in (1200, 5000):
            page.evaluate("""n => {
                db.logs=Array.from({length:n},(_,i)=>({
                    id:'sample'+i,title:['Read book','Study maths','Walk outside','Read notes'][i%4],
                    cat:['Study','Study','Exercise','Study'][i%4],date:shift(today(),-Math.floor(i/10)),
                    time:clock(480+i%10*30),min:30,rating:1+i%5
                }));
                if(!persist())throw Error("Fixture did not fit");
            }""", n)
            runs = page.evaluate("""() => Array.from({length:12},()=>Object.fromEntries(
                ["Today","Week","Calendar","Goals","Timetable","Nova"].map(v=>{
                    const before=performance.now();
                    view=v; draw(); void main.offsetHeight;
                    return [v,performance.now()-before];
                })))""")[2:]
            print(json.dumps(dict(url=url, entries=n, median_ms={
                v:round(statistics.median(r[v] for r in runs),2) for v in runs[0]
            })), flush=True)
        page.close()
    browser.close()
