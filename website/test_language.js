const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(__dirname + '/language.js', 'utf8');
function detect(language, stored, query='', fallback=[], unavailable=false){
  const document={documentElement:{lang:'en'}};
  vm.runInNewContext(source,{document,navigator:{language,languages:fallback},localStorage:{getItem(){if(unavailable)throw new Error('unavailable');return stored}},location:{search:query},URLSearchParams});
  return document.documentElement.lang;
}
for(const language of ['de','de-DE','de-AT','de-CH','DE-LU','de-LI'])assert.equal(detect(language,null),'de');
for(const language of ['en-US','en-GB','fr-FR','pl-PL','zh-CN','ja-JP',''])assert.equal(detect(language,null),'en');
assert.equal(detect('fr-FR',null,'',['de-DE']),'en');
assert.equal(detect('',null,'',['de-DE']),'de');
assert.equal(detect('de-DE','en'),'en');
assert.equal(detect('en-US','de'),'de');
assert.equal(detect('de-DE','de','?lang=en'),'en');
assert.equal(detect('en-GB','en','?lang=de'),'de');
assert.equal(detect('de-DE','xx','?lang=fr'),'de');
assert.equal(detect('en-US',null,'',[],true),'en');
console.log('Language detection: all assertions passed.');
