// Optional verification: npm install --no-save playwright, then set BROWSER_PATH to Edge or Chrome.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const root = path.resolve(__dirname, '..');
const build = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'cineverse-smoke-'));
const url = 'http://127.0.0.1:'+(process.env.CINEVERSE_SMOKE_PORT||'8524');
const shots = path.join(root, 'documentation/screenshots');
const outcomes = [];
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));

async function main() {
  fs.mkdirSync(shots, {recursive:true});
  const server = spawn(process.env.CINEVERSE_PYTHON || path.join(root, '.venv/Scripts/python.exe'),
    ['-m','streamlit','run','app.py','--server.port',new URL(url).port,'--server.address','127.0.0.1'],
    {cwd:root, windowsHide:true, stdio:'ignore',env:{...process.env,TMDB_READ_ACCESS_TOKEN:'',TMDB_AI_APP_AUTHORIZED:'false',CINEVERSE_DB:path.join(build,'collection.sqlite')}});
  let browser;
  try {
    for (let i=0; i<60; i++) {
      if (await fetch(url+'/_stcore/health').then(r=>r.ok).catch(()=>false)) break;
      await pause(300);
    }
    browser=await chromium.launch({executablePath:process.env.BROWSER_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
    const page=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
    page.setDefaultTimeout(18000);
    const errors=[];
    page.on('pageerror', e=>errors.push(e.message));
    await page.route('**/*', r=>/^https?:/.test(r.request().url()) && !r.request().url().startsWith(url) ? r.abort() : r.continue());
    async function check(label) {
      await pause(450);
      assert.equal(await page.locator('[data-testid="stException"]').count(),0,label);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2),false,label+' horizontal overflow');
      assert.equal(await page.locator('img').evaluateAll(images=>images.filter(i=>i.complete && i.naturalWidth===0).length),0,label+' broken image');
      outcomes.push(label);
    }
    async function shot(name) {
      await page.screenshot({path:path.join(shots,name+'.png'),animations:'disabled'});
    }
    async function go(slug,title) {
      await page.goto(url+'/'+slug);
      await page.getByRole('heading',{name:title,exact:true}).waitFor();
    }
    await page.goto(url);
    await page.getByRole('heading',{name:'Featured films'}).waitFor();
    await check('Home, featured and historical popularity'); await shot('home');
    const search=page.getByRole('combobox',{name:'Search the movie catalogue'});
    await search.fill('Toy Story (1995)');
    await page.getByRole('option',{name:'Toy Story (1995)',exact:true}).click();
    await page.getByRole('button',{name:'Find films like Toy Story'}).click();
    await page.getByRole('button',{name:'Generate recommendations'}).click();
    await page.getByRole('heading',{name:'Your recommendations'}).waitFor();
    await page.locator('article.film').nth(5).waitFor();
    assert.equal(await page.locator('article.film').count(),6);
    await check('Search, prefill and six scored recommendations');
    await shot('recommendation_form');
    await page.getByRole('heading',{name:'Your recommendations'}).evaluate(n=>n.scrollIntoView({block:'start'}));
    await pause(350);
    await shot('recommendations');
    await page.locator('article.film').first().screenshot({path:path.join(shots,'match_detail.png')});
    await page.getByRole('button',{name:'Add to favourites'}).first().click();
    await page.getByRole('button',{name:'Remove favourite'}).first().waitFor();
    await go('favourites','My favourites');
    await page.getByRole('button',{name:'Remove favourite'}).waitFor();
    await page.reload();
    await page.getByRole('button',{name:'Remove favourite'}).waitFor();
    await check('Saved favourite persists across browser sessions'); await shot('favourites');
    await page.getByRole('button',{name:'Recommend from my collection'}).click();
    await page.getByRole('button',{name:'Generate recommendations'}).click();
    await page.getByRole('heading',{name:'Your recommendations'}).waitFor();
    await check('Recommendations from the SQLite collection');
    await go('favourites','My favourites');
    await page.getByRole('button',{name:'Remove favourite'}).click();
    await page.getByText('Your collection is empty.',{exact:false}).waitFor();
    await check('Remove favourite and empty collection');
    await go('discover','Discover movies');
    const input = page.getByRole('textbox',{name:'Search movies'});
    await input.fill('Matrix'); await input.press('Enter');
    await page.getByRole('heading',{name:'The Matrix',exact:true}).waitFor();
    await check('Discover title filter and movie detail cards'); await shot('discover');
    await page.getByText('Movie details',{exact:true}).first().click();
    await page.getByText('MovieLens ID 2571',{exact:true}).waitFor();
    await check('Expandable movie details retain the original MovieLens ID');
    await input.fill('no-such-movie-abcdef'); await input.press('Enter');
    await page.getByText('No titles match these filters.').waitFor();
    await check('Discover empty search state');
    await go('discover','Discover movies');
    const pageNumber=page.getByRole('spinbutton').first();
    await pageNumber.fill('2'); await pageNumber.press('Enter');
    await page.getByText('9,742 results · Page 2 of 1083').waitFor();
    const genre=page.getByRole('combobox',{name:'Genres',exact:true});
    await genre.fill('Animation');
    await page.getByRole('option',{name:'Animation',exact:true}).click();
    await page.locator('article.film').first().waitFor();
    await page.waitForFunction(()=>[...document.querySelectorAll('article.film')].length>0 && [...document.querySelectorAll('article.film')].every(n=>n.innerText.includes('Animation')));
    assert.equal(await pageNumber.inputValue(),'1');
    await check('Genre filter and pagination reset');
    await go('analytics','Dataset analytics');
    await page.locator('.js-plotly-plot').first().waitFor();
    await page.locator('.js-plotly-plot').nth(3).waitFor();
    await check('Interactive analytics charts'); await shot('analytics');
    await page.getByText('Validation',{exact:true}).click();
    await page.getByText('Earlier period used to choose fusion weights.',{exact:false}).waitFor();
    await page.getByRole('combobox',{name:'Evaluation metric'}).click();
    await page.getByRole('option',{name:'Catalogue coverage',exact:true}).click();
    await page.waitForFunction(()=>[...document.querySelectorAll('.js-plotly-plot')].some(e=>
      e.layout?.title?.text==='Catalogue coverage by algorithm' && e.data[0].x.length===16));
    await check('Validation chart contains all 16 configurations and responds to metric choice');
    await page.getByText('Final test',{exact:true}).click();
    await page.waitForFunction(()=>[...document.querySelectorAll('.js-plotly-plot')].some(e=>
      e.layout?.title?.text==='Catalogue coverage by algorithm' && e.data[0].x.length===7));
    await check('Final-test chart contains seven frozen comparisons');
    await go('about','How CINEVERSE works');
    await page.getByRole('heading',{name:'Collaborative filtering'}).waitFor();
    await check('About AI and architecture figure'); await shot('about');
    await page.setViewportSize({width:390,height:844});
    await page.goto(url); await page.getByRole('heading',{name:'Featured films'}).waitFor();
    await check('390-pixel mobile home'); await shot('mobile');
    assert.ok(await page.locator('.cinema-hero').evaluate(n=>n.getBoundingClientRect().right<=innerWidth+1));
    await go('recommend','Find your next film');
    await page.getByRole('button',{name:'Generate recommendations'}).scrollIntoViewIfNeeded();
    await check('Mobile recommendation form and submit control');
    await page.setViewportSize({width:768,height:1024});
    await go('discover','Discover movies');
    await page.locator('article.film').first().waitFor();
    await check('Tablet catalogue and card layout');
    await page.setViewportSize({width:1920,height:1080});
    await go('cinema','Live movie catalogue');
    await page.getByText('Live listings require a configured TMDB connection.',{exact:false}).waitFor();
    await check('1920 × 1080 live catalogue explains unavailable connection');
    await shot('live_offline');
    await go('search','Search both catalogues');
    await page.getByRole('textbox',{name:'Movie title'}).fill('Matrix');
    await page.getByRole('button',{name:'Search films'}).click();
    await page.locator('article.live-card a').filter({hasText:'The Matrix'}).first().click();
    await page.getByRole('button',{name:'Find similar movies'}).click();
    await page.getByRole('heading',{name:'Hybrid AI Recommendation'}).waitFor();
    await check('Offline unified search, stable detail link and hybrid results');
    await page.goto(url+'/film?id=ml:1');
    await page.getByRole('button',{name:'Find similar movies'}).waitFor();
    await shot('dossier');
    await page.setViewportSize({width:1366,height:768});
    await page.goto(url); await page.getByRole('heading',{name:'Featured films'}).waitFor();
    await check('1366 × 768 laptop spotlight, actions and archive');
    assert.deepEqual(errors,[]);
    outcomes.push('No uncaught browser exceptions; external HTTP requests blocked during tests');
    fs.writeFileSync(path.join(root,'outputs/browser_tests.txt'),outcomes.map(v=>'PASS  '+v).join('\n')+'\n');
    console.log(outcomes.join('\n'));
  } finally {
    if(browser) await browser.close();
    if(server.exitCode===null && server.pid){
      if(process.platform==='win32')require('node:child_process').spawnSync('taskkill',['/pid',String(server.pid),'/t','/f'],{windowsHide:true});
      else server.kill();
    }
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});

