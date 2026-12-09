// Read-only browser check against the running app. The browser never needs the TMDB token.
const {chromium} = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const site = new URL(process.env.CINEVERSE_TEST_URL || 'http://127.0.0.1:8501').origin;
const shots = path.resolve(__dirname, '../.build/live-verification');
let step = 'opening the application';

async function verify() {
  fs.mkdirSync(shots, {recursive: true});
  const browser = await chromium.launch({
    executablePath: process.env.BROWSER_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: true
  });
  try {
    const page = await browser.newPage({viewport: {width: 1920, height: 1080}});
    page.setDefaultTimeout(45000);
    let unsafeRequest = false;
    page.on('request', request => {
      const url = new URL(request.url());
      if (url.hostname === 'api.themoviedb.org' || url.searchParams.has('api_key') ||
          (url.hostname === 'image.tmdb.org' && 'authorization' in request.headers())) unsafeRequest = true;
    });
    await page.goto(site);
    step = 'opening the live home shelves';
    await page.getByRole('link', {name: 'Browse Now playing in India'}).waitFor();
    step = 'decoding the cinematic backdrop';
    const heroLoaded = await page.locator('.cinema-hero').evaluate(async element => {
      const url = getComputedStyle(element).backgroundImage.match(/https:\/\/image\.tmdb\.org\/t\/p\/[^"'()\s]+/);
      if (!url) return false;
      const image = new Image();
      image.src = url[0];
      await image.decode();
      return image.naturalWidth >= 780;
    });
    assert.ok(heroLoaded);
    await page.screenshot({path: path.join(shots,'home-desktop.png'), animations:'disabled'});
    step = 'decoding a live shelf thumbnail';
    const thumb = page.locator('.st-key-shelf_trending .one-sheet img').first();
    await thumb.scrollIntoViewIfNeeded();
    assert.ok(await thumb.evaluate(async image => {
      await image.decode();
      return image.currentSrc.startsWith('https://image.tmdb.org/') && image.naturalWidth >= 185;
    }));
    console.log('PASS  Live home shelves, decoded CDN backdrop and thumbnail');
    step = 'opening the latest-release collection';
    await page.getByRole('link',{name:'Browse Latest releases'}).click();
    await page.getByRole('heading',{name:'Live movie catalogue'}).waitFor();
    await page.getByText('Latest Released Movies',{exact:true}).first().waitFor();
    await page.locator('article.live-card').first().waitFor();
    assert.ok(await page.locator('article.live-card').count() > 0);
    for (const [width,height] of [[1920,1080],[1366,768],[768,1024],[390,844]]) {
      step = 'checking catalogue layout at '+width;
      await page.setViewportSize({width,height});
      const cover = page.locator('.one-sheet').first();
      await cover.scrollIntoViewIfNeeded();
      await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth + 1);
      const rect = await cover.boundingBox();
      assert.ok(Math.abs(rect.width / rect.height - 2/3) < .045);
      if (width===1366 || width===390) await page.screenshot({
        path:path.join(shots,'latest-'+width+'.png'),animations:'disabled'
      });
    }
    console.log('PASS  Latest-release deep link and 2:3 posters at four viewport sizes');
    step = 'opening a dossier with an official poster';
    await page.setViewportSize({width:1366,height:768});
    await page.goto(site);
    const first = page.locator('.st-key-shelf_trending article.live-card a').filter({has:page.locator('img')}).first();
    const title = (await first.locator('h3').textContent()).trim();
    assert.ok(title);
    const id = new URL(await first.getAttribute('href'),site).searchParams.get('id');
    step = 'following the poster link';
    await first.locator('h3').click();
    await page.waitForURL(url=>url.pathname==='/film' && url.searchParams.get('id')===id);
    step = 'checking the linked film title';
    await page.getByRole('heading',{name:'Movie details',exact:true}).waitFor();
    await page.locator('.dossier-poster').waitFor();
    assert.equal((await page.locator('.cinema-hero h1').textContent()).trim(),title);
    step = 'decoding the dossier poster';
    const poster = page.locator('.dossier-poster img');
    assert.ok(await poster.evaluate(async img => {await img.decode(); return img.naturalWidth>=342;}));
    assert.equal(await page.locator('[data-testid="stException"]').count(),0);
    assert.ok(!unsafeRequest);
    console.log('PASS  Stable dossier link, decoded full poster and browser credential isolation');
  } finally {
    await browser.close();
  }
}
verify().catch(() => {console.error('Live browser check failed while '+step+'.');process.exitCode=1;});
