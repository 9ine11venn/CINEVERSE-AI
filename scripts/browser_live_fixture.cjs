// Exercise the live presentation with test-only responses and local art, without screenshots.
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const tmp=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'cineverse-contract-'));
const url='http://127.0.0.1:'+ (process.env.CINEVERSE_FIXTURE_PORT||'8526');
const delay=ms=>new Promise(r=>setTimeout(r,ms));

(async()=>{
  const server=spawn(process.env.CINEVERSE_PYTHON||path.join(root,'.venv/Scripts/python.exe'),
    ['-m','streamlit','run','tests/browser_fixture.py','--server.port',new URL(url).port,'--server.headless','true'],
    {cwd:root,windowsHide:true,stdio:'ignore',env:{...process.env,CINEVERSE_DB:path.join(tmp,'test.sqlite'),
      CINEVERSE_FIXTURE_CACHE:path.join(tmp,'metadata.sqlite')}});
  let browser;
  const pass=[];
  try {
    for(let i=0;i<75;i++){if(await fetch(url+'/_stcore/health').then(r=>r.ok).catch(()=>false))break;await delay(300);}
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
    const p=await browser.newPage({viewport:{width:1920,height:1080}});
    p.setDefaultTimeout(20000);
    const errors=[],art=[];
    p.on('pageerror',e=>errors.push(e.message));
    await p.route('**/*',r=>{
      const target=r.request().url();
      if(target.startsWith('https://image.tmdb.org/t/p/')){
        art.push(target); return r.fulfill({path:path.join(root,'assets/images/orbit.jpg'),contentType:'image/jpeg'});
      }
      return /^https?:/.test(target)&&!target.startsWith(url)?r.abort():r.continue();
    });
    await p.goto(url);
    await p.getByRole('heading',{name:'Latest releases',exact:true}).waitFor();
    await p.locator('.one-sheet').first().scrollIntoViewIfNeeded();
    await p.waitForTimeout(400);
    assert.ok(art.some(u=>u.includes('w1280')) && art.some(u=>u.includes('w185')));
    pass.push('Fixture hero and shelves request configured backdrop and poster sizes');
    await p.getByRole('link',{name:'More information'}).first().click();
    await p.getByText('Fixture Director',{exact:false}).waitFor();
    assert.match(await p.getByRole('link',{name:/Watch trailer/}).getAttribute('href'),/^https:\/\/www.youtube.com\/watch/);
    await p.getByText('New Release — Limited Rating History',{exact:true}).waitFor();
    await p.getByRole('button',{name:'Add to favourites'}).first().click();
    await p.getByRole('button',{name:'Remove favourite'}).first().waitFor();
    await p.getByRole('button',{name:'Find similar movies'}).click();
    await p.getByRole('heading',{name:'Content-Based AI Recommendation'}).waitFor();
    await p.locator('article.live-card').filter({hasText:'Fixture Companion'}).waitFor();
    pass.push('Fixture details, official-trailer link, new-release save and sparse content matches');
    await p.goto(url+'/favourites');
    await p.getByRole('button',{name:'Recommend from my collection'}).click();
    await p.getByRole('heading',{name:'Content-Based AI Recommendation'}).waitFor();
    pass.push('TMDB-only favourites survive a browser reload and produce content recommendations');
    await p.goto(url+'/cinema');
    const select=p.getByRole('combobox',{name:'Collection'});
    await select.click(); await p.getByRole('option',{name:'South Indian Cinema'}).click();
    await p.getByRole('combobox',{name:'Film language'}).waitFor();
    await select.fill('Filter the catalogue'); await p.getByRole('option',{name:'Filter the catalogue',exact:true}).click();
    await p.getByRole('combobox',{name:'Country of origin'}).waitFor();
    for(const [w,h] of [[1920,1080],[1366,768],[768,1024],[390,844]]){
      await p.setViewportSize({width:w,height:h});
      await p.locator('article.live-card').nth(1).waitFor();
      await p.locator('.one-sheet').first().evaluate(n=>n.scrollIntoView({block:'center'}));
      await delay(200);
      assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      const shape=await p.locator('.one-sheet').first().boundingBox();
      assert.ok(Math.abs(shape.width/shape.height-2/3)<.04,JSON.stringify(shape));
    }
    pass.push('Film-industry filters and 2:3 fixture cards at all four requested viewport sizes');
    await p.setViewportSize({width:1366,height:768});
    await p.goto(url+'/search'); await p.getByRole('textbox',{name:'Movie title'}).fill('Fixture Original');
    await p.getByRole('button',{name:'Search films'}).click();
    await p.getByRole('heading',{name:'Fixture New Release',exact:true}).waitFor();
    await p.getByText('Offline demo',{exact:true}).first().click();
    await p.getByText('Saved TMDB snapshot',{exact:false}).first().waitFor();
    pass.push('Localized-title search and cache-only discovery after switching to offline demo');
    assert.deepEqual(errors,[]);
    assert.equal(await p.locator('[data-testid="stException"]').count(),0);
    assert.ok(!(await p.content()).includes('synthetic-fixture-value-only'));
    pass.push('Fixture credential absent from rendered HTML; no uncaught browser or Streamlit exceptions');
    fs.writeFileSync(path.join(root,'outputs/browser_fixture.txt'),pass.map(s=>'PASS  '+s).join('\n')+'\n');
    console.log(pass.join('\n'));
  } finally {if(browser)await browser.close();if(server.exitCode===null && server.pid){
    if(process.platform==='win32')require('node:child_process').spawnSync('taskkill',['/pid',String(server.pid),'/t','/f'],{windowsHide:true});
    else server.kill();
  }}
})().catch(e=>{console.error(e);process.exitCode=1;});
