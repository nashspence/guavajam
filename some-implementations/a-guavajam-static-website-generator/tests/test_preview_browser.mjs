// Exercise the actual rendered draft and authenticated loopback handler in browsers.
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
import {chromium, firefox, webkit} from 'playwright';
import {previewServer} from '../../../src/guavajam/resources/storage/preview.mjs';

const fixture=JSON.parse(await fs.readFile(process.argv[2],'utf8'));
async function qualify(fixture){
const token='d'.repeat(64),endpoint='https://private-storage.publisher.test';
const env={ASSET_HOST:new URL(fixture.origin).host,S3_ENDPOINT:endpoint,S3_REGION:'us-east-1',
  S3_BUCKET:'assets',S3_ACCESS_KEY_ID:'fixture-readonly',S3_SECRET_ACCESS_KEY:'fixture-secret'};
const originalFetch=globalThis.fetch;
let storageReads=0;
globalThis.fetch=async(target,options)=>{
  const url=new URL(target);
  assert.equal(url.origin,endpoint);
  assert(!options.headers.Cookie);
  const key=url.pathname.slice('/assets/'.length),pin=fixture.preview_manifest.assets[key];
  assert(pin);assert.equal(options.headers['if-match'],pin.etag);
  assert.equal(url.searchParams.get('versionId'),pin.version_id);
  const record=fixture.assets['/'+key],raw=Buffer.from(record.body,'base64');
  let body=raw,status=200;
  const headers={'Content-Type':record.mime,'ETag':pin.etag,'x-amz-version-id':pin.version_id};
  if(options.headers.range){
    const [,first,last]=/^bytes=(\d*)-(\d*)$/.exec(options.headers.range);
    const start=first?Number(first):Math.max(0,raw.length-Number(last));
    const end=first&&last?Math.min(Number(last),raw.length-1):raw.length-1;
    body=raw.subarray(start,end+1);status=206;
    headers['Content-Range']=`bytes ${start}-${end}/${raw.length}`;
  }
  headers['Content-Length']=String(body.length);storageReads++;
  return new Response(options.method==='HEAD'?null:body,{status,headers});
};
const listener=previewServer(env,fixture.preview_root,fixture.preview_manifest,token);
const mediaResponses=[];
listener.on('request',(req,res)=>{
  const extension=/\.(mp3|mp4)(?:\?|$)/.exec(req.url)?.[1];
  if(extension)res.on('finish',()=>mediaResponses.push({
    extension,status:res.statusCode,authenticated:!!req.headers.cookie,range:!!req.headers.range}));
});
await new Promise(resolve=>listener.listen(0,'127.0.0.1',resolve));
const origin='http://127.0.0.1:'+listener.address().port;
try{
  for(const [engine,type] of Object.entries({chromium, firefox, webkit}).filter(([name]) => (process.env.GUAVAJAM_BROWSER_ENGINES || 'chromium,firefox,webkit').split(',').includes(name))){
    const browser=await type.launch(),context=await browser.newContext();
    try{
      const page=await context.newPage();page.setDefaultTimeout(15000);
      const anonymous=await page.goto(origin+'/');
      assert.equal(anonymous.status(),404);
      const before=storageReads;
      const key=Object.keys(fixture.preview_manifest.assets)[0];
      assert.equal((await context.request.get(origin+'/_assets/'+key)).status(),404);
      assert.equal(storageReads,before);
      await page.goto(origin+'/_session?token='+token);
      assert.equal(page.url(),origin+'/');
      const [cookie]=await context.cookies();assert(cookie.httpOnly);assert.equal(cookie.sameSite,'Strict');
      const routes=Object.keys(fixture.preview_manifest.files).filter(name=>name.endsWith('.html'));
      for(const route of routes){
        await page.goto(origin+'/'+route);
        assert.equal(await page.locator('.guavajam-preview-accessible').innerText(),'Unsigned proposed edition, not issued.');
        assert.equal(await page.locator('.guavajam-status, aside[aria-label="Private preview"]').count(),0);
        for(const width of [390,1280]) for(const colorScheme of ['light','dark']){
          await page.setViewportSize({width,height:900});await page.emulateMedia({colorScheme});
          const shape=await page.evaluate(()=>{
            const root=document.documentElement,rail=getComputedStyle(root,'::after');
            return {width:rail.width,height:parseFloat(rail.height),document:root.getBoundingClientRect().height,
              color:rail.backgroundColor,overflow:root.scrollWidth>innerWidth+1};
          });
          assert.equal(shape.width,'2px');assert(Math.abs(shape.height-shape.document)<=1,engine+' incomplete document rail');
          assert.equal(shape.color,colorScheme==='light'?'rgb(45, 164, 78)':'rgb(63, 185, 80)');assert(!shape.overflow);
        }
        await page.emulateMedia({media:'print'});
        assert.equal(await page.evaluate(()=>getComputedStyle(document.documentElement,'::after').display),'none');
        await page.emulateMedia({media:'screen',forcedColors:'active'});
        assert.equal(await page.evaluate(()=>getComputedStyle(document.documentElement,'::after').width),'2px');
        await page.emulateMedia({forcedColors:'none'});
      }
      await page.goto(origin+'/');
      assert.equal(await page.evaluate(()=>document.referrer),'');
      const reader=origin+'/editions/'+fixture.preview_manifest.revision+'/read/';
      const query = async (url, term) => {
        await page.goto(url);
        if (await page.locator('#guavajam-index-search').isHidden())
          await page.locator('#guavajam-search-toggle').click();
        await page.locator('input[name=q]').fill(term);
        await page.locator('#guavajam-search button[type=submit]').click();
        await page.waitForFunction(() => {
          const results=document.querySelector('#guavajam-search-results');
          return !results.hidden && !results.hasAttribute('aria-busy') &&
            results.querySelectorAll(':scope > li mark').length > 0;
        });
        assert.equal(await page.locator('#guavajam-search').getAttribute('data-preview'),'true');
        assert.equal(await page.locator('.guavajam-preview-accessible').innerText(),'Unsigned proposed edition, not issued.');
      };
      // The actual shared runtime, authenticated worker/WASM and scoped SQLite
      // files must work; prebuilt lists alone do not qualify a complete preview.
      await query(origin+'/', 'Draft');
      assert.equal(await page.locator('#guavajam-search-results h3 .guavajam-link-label').textContent(),'Draft');
      await query(reader+'documents.html', 'Reviewed supporting note');
      assert.equal(await page.locator('#guavajam-search-results > li').count(),1);
      const note=page.locator('#guavajam-search-results h3 a');
      assert.equal(new URL(await note.getAttribute('href'),page.url()).pathname,
        new URL(reader+'supporting/note.html').pathname);
      await query(reader+'search.html', 'synthetic');
      assert(await page.locator('#guavajam-search-results > li').count()>0);
      assert.equal(await page.locator('#guavajam-search-results time').count(),0,'source matches have no invented publication date');
      await page.goto(reader+'index.html');
      const provisionalCitations = async links => {
        for (const link of await links.all()) {
          const response=await context.request.get(new URL(await link.getAttribute('href'),page.url()).href);
          assert.equal(response.status(),200);
          const cited=await response.json();
          assert.equal(cited.provisional,true);
          assert.equal(cited.publication,false);
          assert.equal(cited.revision,fixture.preview_manifest.revision);
          assert(!cited.published,'draft citation invents no issuance');
        }
      };
      const csp=await page.locator('meta[http-equiv="Content-Security-Policy"]').getAttribute('content');
      assert.match(csp,/media-src[^;]*'self'/);
      const requests=[];page.on('request',request=>requests.push(request.url()));
      // Same-origin session rewriting makes real image downloads possible
      // without exposing storage credentials or changing the committed bytes.
      const imageUnits=page.locator('.guavajam-media-unit-image');
      assert.equal(await imageUnits.count(),3);
      for(const unit of await imageUnits.all()){
        const image=unit.locator('img'),src=await image.getAttribute('src');
        const download=unit.getByRole('link',{name:/^Download image \(image\//});
        const href=await download.getAttribute('href');
        let expected;
        if(src.startsWith('/_assets/')){
          assert.equal(href,src,'managed retrieval follows the same session-bound image route');
          expected=Buffer.from(fixture.assets['/'+src.slice('/_assets/'.length)].body,'base64');
          const reads=storageReads;
          const outsider=await browser.newContext();
          assert.equal((await outsider.request.get(new URL(href,origin).href)).status(),404);
          assert.equal(storageReads,reads,'anonymous image retrieval never reaches storage');
          await outsider.close();
        }else{
          assert(src.startsWith('data:image/svg+xml;base64,'));
          assert(href.startsWith('downloads/'));
          expected=Buffer.from(src.split(',')[1],'base64');
        }
        const waiting=page.waitForEvent('download');await download.click();const saved=await waiting;
        assert.equal(await saved.failure(),null);
        assert.deepEqual(await fs.readFile(await saved.path()),expected);
        assert.match(saved.suggestedFilename(),/^[0-9a-f]{64}\.(png|svg)$/);
        assert.equal(page.url(),reader+'index.html','image retrieval retains the reader and session');
        await provisionalCitations(unit.locator('.guavajam-passage-cite'));
      }
      console.log(engine+' private image downloads preserve exact bytes and session isolation.');
      const codeDownload=page.getByRole('link',{name:'Download code (text/plain)',exact:true});
      assert.equal(await codeDownload.count(),1);
      const codeHref=await codeDownload.getAttribute('href');
      const outsider=await browser.newContext();
      assert.equal((await outsider.request.get(new URL(codeHref,origin).href)).status(),404);await outsider.close();
      const codeWaiting=page.waitForEvent('download');await codeDownload.click();const codeSaved=await codeWaiting;
      assert.equal(await codeSaved.failure(),null);
      assert.deepEqual(await fs.readFile(await codeSaved.path()),Buffer.from(fixture.code_payload,'base64'));
      assert.match(codeSaved.suggestedFilename(),/^[0-9a-f]{64}\.txt$/);
      assert.equal(page.url(),reader+'index.html');
      const codeCitations=page.locator('[data-guavajam-media-scope="code-only"] .guavajam-passage-cite');
      assert.equal(await codeCitations.count(),1);await provisionalCitations(codeCitations);
      console.log(engine+' private code downloads preserve committed bytes and session isolation.');

      for(const selector of ['video','audio']){
        const media=page.locator(selector);await media.scrollIntoViewIfNeeded();
        assert((await media.locator('source').getAttribute('src')).startsWith('/_assets/'));
        await media.evaluate(element=>{element.muted=true;});
        await media.focus();
        if(engine==='webkit') await page.keyboard.press('Tab');
        await page.keyboard.press('Space');
        try {
          await page.waitForFunction(selector=>{const element=document.querySelector(selector);return element.currentTime>0||element.dataset.playError;},selector);
        } catch (error) {
          const state=await media.evaluate(element=>({readyState:element.readyState,
            networkState:element.networkState,paused:element.paused,ended:element.ended,
            errorCode:element.error?.code??null,currentTime:element.currentTime}));
          throw new Error(engine+' '+selector+' native playback did not advance: '+JSON.stringify({
            ...state,responses:mediaResponses.filter(row=>row.extension===(selector==='audio'?'mp3':'mp4'))}),{cause:error});
        }
        assert((await media.evaluate(element=>element.currentTime))>0,engine+' '+selector+' playback failed: '+await media.evaluate(element=>element.dataset.playError));
        await media.evaluate(element=>element.pause());
      }
      await page.locator('video').evaluate(video=>{video.textTracks[0].mode='showing';});
      await page.waitForFunction(()=>document.querySelector('video').textTracks[0].cues?.length>0);
      assert(requests.every(value=>{const url=new URL(value);return url.origin===origin&&['http:','blob:'].includes(url.protocol);}));
      const source=await context.request.get(reader+'source.gfm');
      assert.equal(source.headers()['cache-control'],'private, no-store');
      assert((await source.text()).includes(fixture.origin));
      assert.equal((await context.request.get(origin+'/PREVIEW.json')).status(),404);
      const response=await context.request.get(origin+'/_assets/'+key,{headers:{Range:'bytes=0-9'}});
      // Native media supports ranges; small images are delivered whole.
      assert.equal(response.headers()['cache-control'],'private, no-store');
      const fresh=await browser.newContext();
      assert.equal((await fresh.request.get(origin+'/_assets/'+key)).status(),404);await fresh.close();
      console.log(engine+' private session, source custody, same-origin native playback/captions and anonymous denial passed.');
    }finally{await context.close();await browser.close();}
  }
}finally{
  globalThis.fetch=originalFetch;listener.closeAllConnections();await new Promise(resolve=>listener.close(resolve));
}

}
await qualify(fixture);
