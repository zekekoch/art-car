const { chromium } = require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({deviceScaleFactor:2});
for (const f of process.argv.slice(2)){await p.goto('file://'+f);const s=await p.$('svg');await s.screenshot({path:f.replace('.svg','.png')});}
await b.close();})();
