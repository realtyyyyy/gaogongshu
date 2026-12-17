// Optional high-resolution PNG export. Requires Node.js, Playwright and Chrome.
const {chromium}=require('playwright');
const path=require('path'),fs=require('fs');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const p=await browser.newPage({viewport:{width:1200,height:700},deviceScaleFactor:2});
  for(let i=1;i<=4;i++){
    let name=path.join(__dirname,'figures','fig'+i);
    await p.setContent('<style>body{margin:0}</style>'+fs.readFileSync(name+'.svg','utf8'));
    await p.screenshot({path:name+'.png'});
  }
 }finally{await browser.close()}
})();
