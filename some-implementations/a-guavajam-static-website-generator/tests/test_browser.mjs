import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {chromium, firefox, webkit} from 'playwright';
import axe from 'axe-core';
import {publicationMetadataDisclosure, publicationMetadataPrint, skipLinkBypass} from './interaction_contract.mjs';
const fixtureFile=path.resolve(process.argv[2]),output=path.resolve(process.argv[3]);
const fixture=JSON.parse(await fs.readFile(fixtureFile,'utf8'));
const root=path.join(path.dirname(fixtureFile),'view');
await fs.mkdir(output,{recursive:true});
const reports=[];
async function routeAssets(route){
 const request=route.request(),url=new URL(request.url());
 // Axe creates a local blob worker in Firefox; it performs no network read.
 if(url.protocol==='file:'||url.protocol==='data:'||(url.protocol==='blob:'&&url.pathname.startsWith('null/')))return route.continue();
 assert.equal(url.origin,fixture.origin,'view requested an unapproved remote resource: '+url.href);
 const record=fixture.assets[url.pathname];assert(record,'unknown fixture asset request');
 const raw=Buffer.from(record.body,'base64');const range=request.headers().range;
 let status=200,body=raw;const headers={'Content-Type':record.mime,'Accept-Ranges':'bytes','Access-Control-Allow-Origin':'*'};
 if(range){const match=/^bytes=(\d+)-(\d*)$/.exec(range);assert(match,'unexpected native player range');const start=Number(match[1]),end=match[2]?Math.min(Number(match[2]),raw.length-1):raw.length-1;
  if(start>=raw.length){status=416;body=Buffer.alloc(0);headers['Content-Range']='bytes */'+raw.length;}
  else{status=206;body=raw.subarray(start,end+1);headers['Content-Range']=`bytes ${start}-${end}/${raw.length}`;}}
 headers['Content-Length']=String(body.length);await route.fulfill({status,headers,body});
}
async function open(context,name,width=1280,scheme='light',enlarge=false){
 const page=await context.newPage();page.setDefaultTimeout(15000);page.setDefaultNavigationTimeout(15000);await page.setViewportSize({width,height:900});await page.emulateMedia({colorScheme:scheme});
 await page.goto(pathToFileURL(path.join(root,name)).href);await page.evaluate(()=>document.fonts.ready);
 if(enlarge)await page.evaluate(()=>{const root=document.documentElement;root.style.fontSize=parseFloat(getComputedStyle(root).fontSize)*2+'px';root.style.lineHeight='1.8';root.style.letterSpacing='.12em';root.style.wordSpacing='.16em';});
 await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));return page;
}
for(const [engine,type] of Object.entries({chromium, firefox, webkit}).filter(([name]) => (process.env.GUAVAJAM_BROWSER_ENGINES || 'chromium,firefox,webkit').split(',').includes(name))){
 const browser=await type.launch();const context=await browser.newContext({deviceScaleFactor:1,reducedMotion:'reduce'});await context.route('**/*',routeAssets);
 try{
  for(const name of ['index.html','supporting/note.html','supporting/lantern-current.html','supporting/lantern-alternate.html']){
   for(const [width,scheme,enlarge] of [[360,'light',false],[1280,'dark',false],[360,'light',true],[768,'dark',true]]){
    const page=await open(context,name,width,scheme,enlarge);
    const shape=await page.evaluate(()=>({h1:document.querySelectorAll('h1').length,ids:[...document.querySelectorAll('[id]')].map(n=>n.id),width:document.documentElement.scrollWidth,viewport:innerWidth,scripts:document.scripts.length,main:document.querySelectorAll('main').length,csp:document.querySelector('meta[http-equiv="Content-Security-Policy"]').content}));
    assert.equal(await page.locator('.guavajam-reader-metadata h1').count(),1);
    assert.equal(await page.locator('.guavajam-reader-metadata a[download][type="application/json"]').count(),1);
    await publicationMetadataDisclosure(page, {leaveOpen: true});
    const metadataLinks=page.locator('.guavajam-metadata-links');
    assert.equal(await metadataLinks.count(),1);
    assert.deepEqual(await metadataLinks.locator('a').allTextContents(),['Source document','Draft source identity']);
    assert(await metadataLinks.evaluate(n=>{
      const style=getComputedStyle(n),row=n.closest('.guavajam-metadata-field');
      const box=n.getBoundingClientRect();
      return row.querySelector('dt').textContent==='Links' && row===row.parentElement.lastElementChild &&
        style.flexWrap==='wrap' && style.overflowX==='visible' && n.scrollWidth<=n.clientWidth+1 &&
        [...n.querySelectorAll('a')].every(a=>{
          const r=a.getBoundingClientRect();
          return r.left>=box.left-1 && r.right<=box.right+1 && r.height>=23;
        });
    }),engine+' portable metadata links wrap and stay in their final field');
    if(name==='index.html'&&width===360&&!enlarge){
      const link=metadataLinks.locator('a').first(),before=await link.locator('svg').evaluate(n=>getComputedStyle(n).color);
      await link.hover();
      assert.notEqual(await link.locator('svg').evaluate(n=>getComputedStyle(n).color),before);
      assert.equal(await link.locator('span').evaluate(n=>getComputedStyle(n).textDecorationLine),'none');
      await link.focus();await page.keyboard.press('Tab');await page.keyboard.press('Shift+Tab');
      assert(await link.evaluate(n=>n===document.activeElement&&getComputedStyle(n).outlineStyle!=='none'));
    }
    assert.equal(await page.locator('article.guavajam-edition > hr.guavajam-document-divider').count(),1);
    assert(await page.locator('.guavajam-document-divider').evaluate(n=>{
      const style=getComputedStyle(n);
      return style.borderTopWidth==='1px'&&style.borderTopStyle==='solid'&&
        style.borderTopColor===getComputedStyle(document.querySelector('footer')).borderTopColor&&
        !n.hasAttribute('id')&&!n.hasAttribute('tabindex');
    }),'the document divider shares the decorative rule color and creates no fragment or tab stop');
    const title=page.locator('.guavajam-reader-metadata h1');
    assert.equal(await title.evaluate(n=>getComputedStyle(n).font),await title.locator('..').evaluate(n=>getComputedStyle(n).font));
    assert.equal(shape.h1,1);assert.equal(shape.main,1);assert.equal(shape.scripts,0);assert.equal(shape.ids.length,new Set(shape.ids).size);if(shape.width>shape.viewport+1){const overflow=await page.evaluate(()=>[...document.querySelectorAll('main *')].map(n=>({tag:n.tagName,id:n.id,cls:n.className?.baseVal??n.className,left:n.getBoundingClientRect().left,right:n.getBoundingClientRect().right})).filter(n=>n.right>innerWidth+1||n.left< -1).slice(0,12));assert.fail(`${engine} ${name} ${width} enlarged=${enlarge} overflows: ${JSON.stringify(overflow)}`);}assert(shape.csp.includes("script-src 'none'"));
    if(name==='supporting/note.html'){
      const lists=await page.evaluate(()=>{
        const passage=document.querySelector('#numbered-passage'),list=passage.querySelector(':scope > ol');
        const item=list.firstElementChild,lead=item.firstElementChild;
        const rect=n=>n.getBoundingClientRect(),style=n=>getComputedStyle(n);
        const ordinary=['ordinary-numbered-list','ordinary-single-item','ordinary-bullet-list','quoted-numbered-list'].map(id=>{
          const node=document.querySelector('#'+id).querySelector('ol,ul');
          return {padding:parseFloat(style(node).paddingInlineStart),marker:style(node).listStylePosition};
        });
        const deep=document.querySelector('#adaptive-indent-list'),deepCode=deep.querySelector('pre');
        const explicit=document.querySelector('#adaptive-indent-counter ol');
        const rem=parseFloat(style(document.documentElement).fontSize);
        const narrow=matchMedia('screen and (max-width: 36rem)').matches;
        const step=narrow?Math.min(rem,Math.max(rem/2,innerWidth*.025)):rem;
        return {step,narrow,deep:[...deep.querySelectorAll('ul')].map(n=>({
            padding:parseFloat(style(n).paddingInlineStart),marker:style(n).listStylePosition})),
          explicit:{start:explicit.start,padding:parseFloat(style(explicit).paddingInlineStart),marker:style(explicit).listStylePosition},
          code:{start:parseFloat(style(deepCode).paddingInlineStart),end:parseFloat(style(deepCode).paddingInlineEnd),
            text:deepCode.querySelector('code').textContent,white:style(deepCode.querySelector('code')).whiteSpace,
            overflow:style(deepCode).overflowX,contained:rect(deepCode).right<=rect(deep).right+1},
          quote:parseFloat(style(document.querySelector('#quoted-numbered-list blockquote')).paddingInlineStart),
          start:list.start,items:list.children.length,padding:parseFloat(style(list).paddingInlineStart),
          marker:style(list).listStylePosition,lead:style(lead).display,
          aligned:Math.abs(rect(item).left-rect(passage).left)<1,
          codeAligned:Math.abs(rect(item.querySelector(':scope > pre, :scope > div.sourceCode')).left-rect(passage).left)<1,
          nested:style(item.querySelector('ul')).listStylePosition,
          rail:parseFloat(style(item.querySelector('blockquote')).borderInlineStartWidth),
          ordinary,links:passage.querySelectorAll('.guavajam-permalink').length};
      });
      assert.equal(lists.start,24);assert.equal(lists.items,1);
      assert.equal(lists.padding,0);assert(lists.aligned&&lists.codeAligned,JSON.stringify(lists));
      assert.equal(lists.marker,'inside');
      assert.equal(lists.lead,'inline');
      assert.equal(lists.nested,'outside');assert(lists.rail>0);
      assert(lists.ordinary.every(x=>x.padding>0&&x.marker==='outside'),JSON.stringify(lists));
      assert.equal(lists.links,1);
      assert.equal(lists.deep.length,5);
      assert(lists.deep.every(x=>x.padding>0&&x.marker==='outside'),JSON.stringify(lists.deep));
      assert.equal(lists.explicit.start,99);
      assert.equal(lists.explicit.marker,'outside');
      assert(lists.explicit.padding>=39.5,'reserve room for explicit counters');
      const steps=await page.evaluate(()=>{
        return [1,2,3,9,10,99,100,123456789].map(number=>{
          const node=document.querySelector('#numbered-step-'+number);
          const ol=node.querySelector(':scope > ol'),item=ol.firstElementChild,p=item.querySelector(':scope > p');
          return {number:ol.start,width:node.dataset.guavajamNumberWidth,
            padding:parseFloat(getComputedStyle(ol).paddingInlineStart),
            left:p.getBoundingClientRect().left,marker:getComputedStyle(ol).listStylePosition,
            paragraphs:node.querySelectorAll('p').length,items:ol.children.length,
            permalink:p.querySelector(':scope > .guavajam-permalink')?.getAttribute('href'),
            links:node.querySelectorAll('.guavajam-permalink').length};
        });
      });
      assert.deepEqual(steps.map(s=>s.number),[1,2,3,9,10,99,100,123456789]);
      assert.deepEqual(steps.map(s=>s.width),['1','1','1','2','2','3','3','9']);
      for(const group of [steps.slice(0,3),steps.slice(3,5),steps.slice(5,7)]){
        assert(group.every(s=>Math.abs(s.left-group[0].left)<1&&Math.abs(s.padding-group[0].padding)<1),
          'consecutive source passages must share the widest marker gutter: '+JSON.stringify(group));
      }
      assert(steps.every(s=>s.marker==='outside'&&s.paragraphs===1&&s.items===1&&s.links===1&&
        s.permalink==='#numbered-step-'+s.number),'one inline permalink per native numbered passage');
      if(lists.narrow&&!enlarge)assert(steps[0].padding<30&&steps[3].padding>steps[0].padding,
        'short explicit starts receive adaptive indentation; two-digit runs reserve more space');
      assert(steps[7].padding>steps[6].padding,'long counters retain their native marker allowance');
      assert(Math.abs(lists.code.start-lists.step)<1&&Math.abs(lists.code.end-lists.step)<1);
      assert.equal(lists.code.text,'if ready:\n    run()');
      assert.equal(lists.code.white,'pre');
      assert.equal(lists.code.overflow,'auto');
      assert(lists.code.contained);
      assert(Math.abs(lists.quote-lists.step)<1);
      if(lists.narrow&&!enlarge){
        assert(lists.deep.every(x=>x.padding<25),'reclaim width at every nested level');
        assert(lists.ordinary.every(x=>x.padding<30),'compact ordinary list markers');
      }
    }
    // Check the shared inset on generated reading structures, including
    // the font-relative minimum when the reader enlarges text.
    const insetErrors=await page.evaluate(()=>{
      const rem=parseFloat(getComputedStyle(document.documentElement).fontSize);
      const narrow=matchMedia('screen and (max-width: 36rem)').matches;
      const step=narrow?Math.min(rem,Math.max(rem/2,innerWidth*.025)):rem;
      const expected=[
        ['blockquote:not(.guavajam-turn-quotation)',step],
        ['blockquote.guavajam-turn-quotation',Math.min(.65*rem,step)],
        ['div.guavajam-citation',step],
        ['.guavajam-metadata-leaf > .guavajam-metadata-fields',step],
        ['.guavajam-contents ul ul',1.2*step]
      ];
      return expected.flatMap(([selector,padding])=>[...document.querySelectorAll(selector)]
        .filter(n=>Math.abs(parseFloat(getComputedStyle(n).paddingInlineStart)-padding)>=1)
        .map(n=>({selector,padding,actual:getComputedStyle(n).paddingInlineStart})));
    });
    assert.deepEqual(insetErrors,[],engine+' shared reading indentation');
    if(name==='index.html'){
      const footnotes=await page.locator('.footnotes > ol').evaluate(n=>({
        padding:parseFloat(getComputedStyle(n).paddingInlineStart),marker:getComputedStyle(n).listStylePosition,
        rem:parseFloat(getComputedStyle(document.documentElement).fontSize),
        narrow:matchMedia('screen and (max-width: 36rem)').matches}));
      assert.equal(footnotes.marker,'outside');
      if(footnotes.narrow)assert(footnotes.padding>=1.9*footnotes.rem-.5,'retain footnote citation gutter');
      const units=await page.locator(':is(.guavajam-media-unit-video,.guavajam-media-unit-audio)').evaluateAll(nodes=>nodes.map(unit=>{
        const transcript=unit.querySelector('.guavajam-transcript'),heading=transcript.firstElementChild;
        const player=unit.querySelector('audio,video'),rect=unit.getBoundingClientRect(),text=transcript.getBoundingClientRect(),media=player.getBoundingClientRect(),article=unit.closest('article').getBoundingClientRect(),style=getComputedStyle(unit);
        return {kind:player.tagName,heading:heading.id,label:transcript.getAttribute('aria-labelledby'),
          edges: Math.abs(rect.left-media.left)<1&&Math.abs(rect.right-media.right)<1&&Math.abs(rect.top-media.top)<1,
          textAligned: Math.abs(text.left-article.left)<1&&Math.abs(text.right-article.right)<1,
          audioAligned: Math.abs(text.left-media.left)<1&&Math.abs(text.right-media.right)<1,
          surface: style.backgroundColor!==getComputedStyle(document.body).backgroundColor,
          borderless: style.borderTopWidth==='0px'&&style.borderLeftWidth==='0px'&&style.borderRadius==='0px',
          permalink: !heading.querySelector('.guavajam-permalink'),
          actions: [...unit.querySelectorAll('.guavajam-media-linkline a')].map(a=>a.getAttribute('aria-label')),
          targets: [...unit.querySelectorAll('.guavajam-media-linkline .guavajam-permalink')].map(a=>a.getAttribute('href')),
          wrap: (()=>{const line=unit.querySelector('.guavajam-media-linkline'),s=getComputedStyle(line);
            return s.flexWrap==='wrap'&&s.overflowX==='visible'&&line.scrollWidth<=line.clientWidth+1&&
              [...line.querySelectorAll('a')].every(a=>a.getBoundingClientRect().width<=line.clientWidth+1)})()};
      }));
      assert.equal(units.length,2);
      for (const [kind, mime] of [['video', 'video/mp4'], ['audio', 'audio/mpeg']]) {
        const control = page.getByRole('link', {name: 'Download ' + kind + ' (' + mime + ')', exact: true});
        assert.equal(await control.count(), 1);
        assert.equal(await control.locator('svg').count(), 1);
        assert.equal(await control.locator('svg.guavajam-icon-file-' + kind).count(), 1);
        assert.equal(await control.getAttribute('type'), mime);
        assert.equal(await control.getAttribute('download'), '');
        assert((await control.getAttribute('href')).startsWith(fixture.origin + '/sha256/'));
        assert.equal(await control.locator('..').locator('.guavajam-link-mime').textContent(), '(' + mime + ')');
      }
      for(const unit of units){
        assert(unit.textAligned&&unit.surface&&unit.borderless&&unit.permalink&&unit.heading===unit.label,
          engine+' media reading surface: '+JSON.stringify(unit));
        assert(unit.kind==='VIDEO'?unit.edges:unit.audioAligned,engine+' media alignment: '+JSON.stringify(unit));
        const video=unit.kind==='VIDEO',label=video?'Video':'Audio',kind=label.toLowerCase();
        assert.deepEqual(unit.actions,[label+' permalink','Transcript permalink','Download '+kind+' ('+(video?'video/mp4':'audio/mpeg')+')']);
        assert.deepEqual(unit.targets,[video?'#movie':'#sound','#'+unit.heading]);
        assert(unit.wrap,engine+' media actions must wrap without horizontal overflow');
      }
    }
    if(name==='index.html'){
      const images=page.locator('.guavajam-media-unit-image');
      assert.equal(await images.count(),3);
      const pair=page.locator('.guavajam-media-unit-image:has(.guavajam-media-description)');
      assert.equal(await pair.count(),1);
      const photo=pair.locator('img');
      await photo.evaluate(n=>n.decode());
      assert.equal(await photo.getAttribute('alt'),'A blue rectangle');
      const geometry=await pair.evaluate(unit=>{
        const image=unit.querySelector('img'),description=unit.querySelector('.guavajam-media-description');
        const a=unit.getBoundingClientRect(),b=image.getBoundingClientRect(),c=description.getBoundingClientRect();
        const article=unit.closest('article').getBoundingClientRect();
        const line=unit.querySelector('.guavajam-media-linkline');
        return {edge:Math.abs(a.left-b.left)<1&&Math.abs(a.right-b.right)<1,
          text:Math.abs(c.left-article.left)<1&&Math.abs(c.right-article.right)<1,
          wrap:getComputedStyle(line).flexWrap==='wrap'&&line.scrollWidth<=line.clientWidth+1,
          labels:[...line.querySelectorAll('a')].map(n=>n.getAttribute('aria-label')),
          targets:[...line.querySelectorAll('.guavajam-permalink')].map(n=>n.getAttribute('href'))};
      });
      assert(geometry.edge&&geometry.text&&geometry.wrap,engine+' image geometry '+JSON.stringify(geometry));
      assert.deepEqual(geometry.labels,['Image permalink','Description permalink','Download image (image/png)']);
      assert.deepEqual(geometry.targets,['#image-figure','#image-words']);
      const small=page.locator('.guavajam-media-unit-image:has([data-guavajam-media-scope="image-only"]) img');
      await small.evaluate(n=>n.decode());
      assert(await small.evaluate(n=>n.getBoundingClientRect().width<=n.naturalWidth+1),'small SVG is not upscaled');
      for(const image of await images.locator('img').all())assert(await image.evaluate(n=>{
        const b=n.getBoundingClientRect(),s=getComputedStyle(n);
        return b.width<=n.naturalWidth+1&&Math.abs(b.width/b.height-n.naturalWidth/n.naturalHeight)<.02&&
          s.backgroundColor==='rgba(0, 0, 0, 0)'&&s.filter==='none'&&s.opacity==='1'&&s.mixBlendMode==='normal';
      }),'native image proportions and transparent pixels are preserved');
      assert.equal(await page.locator('.guavajam-media-unit-image:has([data-guavajam-media-scope="image-unanchored"])').count(),1);
    }
    if(name==='index.html'){
      // Geometry follows an actual adjacent textual counterpart, never
      // media type, caption, or the presence of a citation/download list.
      const surfaces=await page.locator('.guavajam-media-unit').evaluateAll(nodes=>nodes.map(unit=>{
        const bounds=unit.getBoundingClientRect(),reading=unit.closest('article').getBoundingClientRect(),s=getComputedStyle(unit);
        const paired=!!unit.querySelector(':scope > :is(.guavajam-transcript,.guavajam-media-description)');
        const pre=unit.querySelector(':scope > .guavajam-code > pre, :scope > .guavajam-code > div.sourceCode > pre');
        const line=unit.querySelector('.guavajam-media-linkline');
        const img=unit.querySelector(':scope > .guavajam-image img');
        const aligned=b=>Math.abs(b.left-reading.left)<1&&Math.abs(b.right-reading.right)<1;
        const transparent=s.backgroundColor==='rgba(0, 0, 0, 0)';
        const code=pre&&{aligned:aligned(pre.getBoundingClientRect()),
          padding:getComputedStyle(pre).padding,
          paper:getComputedStyle(pre).backgroundColor===getComputedStyle(document.body).backgroundColor};
        return {kind:unit.className,paired,transparent,
          wash:!transparent&&s.backgroundColor!==getComputedStyle(document.body).backgroundColor,
          aligned:aligned(bounds),extends:bounds.left<reading.left&&bounds.right>reading.right,
          padding:s.padding,code,
          imageFits:!img||img.getBoundingClientRect().width<=reading.width+1,
          links:!line||aligned(line.getBoundingClientRect())};
      }));
      assert(surfaces.some(unit=>unit.paired)&&surfaces.some(unit=>!unit.paired),'exercise both association states');
      assert(surfaces.some(unit=>unit.code)&&surfaces.some(unit=>unit.code===null&&!unit.paired),'exercise standalone code and images');
      for(const unit of surfaces){
        const message=engine+' association-only wash: '+JSON.stringify(unit);
        assert(unit.links,message);
        if(unit.paired)assert(unit.wash&&unit.extends,message);
        else{
          assert(unit.transparent&&unit.aligned&&unit.padding==='0px'&&unit.imageFits,message);
          if(unit.code)assert(unit.code.aligned&&unit.code.padding==='0px'&&unit.code.paper,message);
        }
      }
    }
    if(name==='index.html'){
      const washed=page.locator(':is(.guavajam-transcript[aria-labelledby="transcript"],.guavajam-media-description[aria-labelledby="image-words"]) pre');
      assert.equal(await washed.count(),2);
      for(const block of await washed.all()){
        const style=await block.evaluate(n=>{
          const s=getComputedStyle(n),root=getComputedStyle(document.documentElement);
          const light=matchMedia('(prefers-color-scheme: light)').matches;
          return {background:s.backgroundColor,border:s.borderTopWidth,white:getComputedStyle(n.querySelector('code')).whiteSpace,
            type:s.getPropertyValue('--guavajam-code-type').trim(),attribute:s.getPropertyValue('--guavajam-code-attribute').trim(),
            expectedType:light?'#24758d':root.getPropertyValue('--guavajam-code-type').trim(),
            expectedAttribute:light?'#dc0000':root.getPropertyValue('--guavajam-code-attribute').trim(),
            contrast:(()=>{
              const context=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
              function luminance(color){
                context.fillStyle=color;context.fillRect(0,0,1,1);
                const rgb=[...context.getImageData(0,0,1,1).data].slice(0,3).map(c=>c/255);
                const linear=rgb.map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
                return linear.reduce((sum,c,i)=>sum+c*[.2126,.7152,.0722][i],0);
              }
              const paper=luminance(getComputedStyle(n.closest('.guavajam-media-unit')).backgroundColor);
              return ['keyword','control','type','function','string','comment','number','variable','constant','attribute','error'].map(name=>{
                const ink=luminance(s.getPropertyValue('--guavajam-code-'+name).trim()),a=Math.max(ink,paper),b=Math.min(ink,paper);
                return {name,ratio:(a+.05)/(b+.05)};
              });
            })()};
        });
        assert.equal(style.background,'rgba(0, 0, 0, 0)',engine+' code must share the surrounding wash');
        assert.equal(style.border,'0px');assert.equal(style.white,'pre');
        assert.equal(style.type,style.expectedType);assert.equal(style.attribute,style.expectedAttribute);
        assert.equal(style.contrast.length,11);
        for(const token of style.contrast)assert(token.ratio>=4.5,engine+' washed syntax contrast '+JSON.stringify(token));
      }
    }
    if(name==='index.html'){
      const listing=page.locator('.guavajam-media-unit-code:has([data-guavajam-media-scope="code-only"])');
      assert.equal(await listing.count(),1);
      assert.equal(await listing.locator('pre code').textContent(),Buffer.from(fixture.code_payload,'base64').toString().replace(/\n$/,''));
      const style=await listing.locator('pre').evaluate(n=>({paper:getComputedStyle(n).backgroundColor,
        reading:getComputedStyle(document.body).backgroundColor,border:getComputedStyle(n).borderTopWidth,
        text:getComputedStyle(n).color,ink:getComputedStyle(document.body).color,white:getComputedStyle(n.querySelector('code')).whiteSpace}));
      assert.equal(style.paper,style.reading);assert.equal(style.text,style.ink);assert.equal(style.border,'0px');assert.equal(style.white,'pre');
      assert.equal(await listing.locator('pre a svg, pre button').count(),0,'code remains selectable source without generated controls');
      assert.deepEqual(await listing.locator('.guavajam-media-linkline a').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('aria-label'))),['Code permalink','Download code (text/plain)']);
      assert(await listing.locator('.guavajam-media-linkline').evaluate(n=>getComputedStyle(n).flexWrap==='wrap'&&n.scrollWidth<=n.clientWidth+1));
      await listing.locator('pre').focus();assert.equal(await listing.locator('pre').evaluate(n=>n===document.activeElement),true);
      if(engine==='chromium'&&width===360&&!enlarge)await listing.screenshot({path:path.join(output,'code-'+scheme+'.png')});
    }
    await page.evaluate(axe.source);const audit=await page.evaluate(()=>axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}}));
    assert.deepEqual(audit.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})),[],`${engine} accessibility ${name}`);
    reports.push({engine,name,width,scheme,enlarge,ids:shape.ids.length,violations:0});
    if(name==='index.html'&&width===360&&!enlarge)await page.screenshot({path:path.join(output,engine+'-mobile.png'),fullPage:true});
    await page.close();
   }
  }
  // Every fragment enters a fresh document with the same screen settings.
  for(const [name,anchor] of [['index.html','eq-1'],['index.html','wide'],['index.html','transcript'],['index.html','audio-transcript'],['index.html','image-figure'],['index.html','image-words'],['index.html','code-listing'],['supporting/note.html','claim'],['supporting/note.html','document-metadata'],['supporting/note.html','quote-heading'],['supporting/note.html','quote-body']]){
   const page=await open(context,name,360,'light',true);await page.goto(pathToFileURL(path.join(root,name)).href+'#'+anchor);await page.waitForTimeout(100);
   const target=await page.locator('[id="'+anchor+'"]').evaluate(node=>{const rect=node.getBoundingClientRect(),mark=getComputedStyle(node,'::before');return {top:rect.top,bottom:rect.bottom,height:innerHeight,marker:mark.content,position:mark.position};});
   assert(target.top>=-1&&target.top<target.height-10&&target.bottom>0,`${engine} obscured fragment ${anchor}: ${JSON.stringify(target)}`);
   if(anchor==='quote-heading'||anchor==='quote-body')assert.notEqual(target.marker,'none',`${engine} missing quotation target marker`);
   await page.close();
  }
  const accessible=await open(context,'index.html',360);
  await accessible.emulateMedia({forcedColors:'active'});
  assert(await accessible.locator('.guavajam-code pre').first().evaluate(n=>getComputedStyle(n).color===getComputedStyle(n.querySelector('code .kw')||n.querySelector('code')).color));
  if(await accessible.evaluate(()=>matchMedia('(forced-colors: active)').matches))
    assert(await accessible.locator('.guavajam-media-unit').evaluateAll(nodes=>nodes.every(n=>
      getComputedStyle(n).backgroundColor===getComputedStyle(document.body).backgroundColor)));
  if(await accessible.evaluate(()=>matchMedia('(forced-colors: active)').matches))
    assert(await accessible.locator('.guavajam-transcript pre,.guavajam-media-description pre').evaluateAll(nodes=>nodes.every(n=>
      getComputedStyle(n).backgroundColor===getComputedStyle(document.body).backgroundColor&&
      getComputedStyle(n).color===getComputedStyle(n.querySelector('code .kw')||n.querySelector('code')).color)));
  await accessible.emulateMedia({forcedColors:'none',media:'print'});
  assert(await accessible.locator('.guavajam-transcript pre,.guavajam-media-description pre').evaluateAll(nodes=>nodes.every(n=>
    getComputedStyle(n).backgroundColor===getComputedStyle(document.body).backgroundColor)));
  assert(await accessible.locator('.guavajam-media-unit').evaluateAll(nodes=>nodes.every(n=>
    getComputedStyle(n).backgroundColor==='rgba(0, 0, 0, 0)'&&getComputedStyle(n).padding==='0px')));
  assert.equal(await accessible.locator('.guavajam-code .guavajam-media-linkline').first().evaluate(n=>getComputedStyle(n).display),'none');
  assert.equal(await accessible.locator('.guavajam-code pre').first().evaluate(n=>getComputedStyle(n).breakInside),'auto');
  await accessible.close();
  const page=await open(context,'index.html',360);await skipLinkBypass(page);
  const code=page.locator('pre').filter({hasText:'long_identifier'});await code.focus();const before=await code.evaluate(n=>n.scrollLeft);await page.keyboard.press('ArrowRight');await page.waitForTimeout(200);assert((await code.evaluate(n=>n.scrollLeft))>before,engine+' code overflow is not keyboard scrollable');
  // Bring native controls into view before playback; WebKit may suspend offscreen video.
  // WebKit exposes the native play button one Tab after the media element.
  // Exact generated MP3/H.264/AAC bytes and a loaded WebVTT track must still play.
  const movie=page.locator('video');await movie.scrollIntoViewIfNeeded();await movie.evaluate(video=>{video.muted=true;});await movie.focus();if(engine==='webkit')await page.keyboard.press('Tab');await page.keyboard.press('Space');await page.waitForFunction(()=>{const v=document.querySelector('video');return v.currentTime>0||v.dataset.playError;});assert((await movie.evaluate(v=>v.currentTime))>0,engine+' video did not advance: '+await movie.evaluate(v=>v.dataset.playError));
  assert.equal(await movie.evaluate(v=>v.textTracks.length),1);await movie.evaluate(v=>{v.textTracks[0].mode='showing';});await page.waitForFunction(()=>document.querySelector('video').textTracks[0].cues?.length>0,{},{timeout:15000});await movie.evaluate(v=>v.pause());
  const sound=page.locator('audio');await sound.scrollIntoViewIfNeeded();await sound.evaluate(audio=>{audio.muted=true;});await sound.focus();if(engine==='webkit')await page.keyboard.press('Tab');await page.keyboard.press('Space');await page.waitForFunction(()=>{const a=document.querySelector('audio');return a.currentTime>0||a.dataset.playError;});assert((await sound.evaluate(v=>v.currentTime))>0,engine+' audio did not advance: '+await sound.evaluate(v=>v.dataset.playError));
  await page.close();
  if(engine==='chromium')for(const name of ['index.html','supporting/note.html','supporting/lantern-current.html'])for(const format of ['A4','Letter']){
   const print=await open(context,name);await print.emulateMedia({media:'print',colorScheme:'light'});await publicationMetadataPrint(print);await print.pdf({path:path.join(output,path.basename(name,'.html')+'-'+format+'.pdf'),format,printBackground:true,preferCSSPageSize:false});await print.close();
  }
  if(engine==='chromium'){
   const print=await open(context,'supporting/note.html',360,'light',true);
   await print.emulateMedia({media:'print',colorScheme:'light'});await publicationMetadataPrint(print);
   await print.pdf({path:path.join(output,'note-enlarged-A4.pdf'),format:'A4',printBackground:true});await print.close();
  }
  console.log(engine+' screen, fragment, keyboard and native playback checks passed.');
 }finally{await context.close();await browser.close();}
}
await fs.writeFile(path.join(output,'browser-report.json'),JSON.stringify({revision:fixture.revision,checks:reports},null,2)+'\n');
console.log(`GuavaJam: ${reports.length} screen/accessibility checks, native keyboard playback/captions in ${new Set(reports.map(r => r.engine)).size} engine(s), and print output passed.`);
