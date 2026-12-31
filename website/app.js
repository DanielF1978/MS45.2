(()=>{
'use strict';
const views=[...document.querySelectorAll('.language-view')];
const strings={de:{toc:'Auf dieser Seite',none:'Keine Treffer. Versuche einen anderen Suchbegriff.'},en:{toc:'On this page',none:'No results. Try a different search term.'}};
let lang=document.documentElement.lang==='de'?'de':'en';
const getView=()=>views.find(v=>v.dataset.lang===lang);
function route(scroll=true){
  let [id,anchor]= (location.hash.slice(1)||'home').split('/');
  try{anchor=decodeURIComponent(anchor||'')}catch(_){anchor=''}
  for(const view of views){
    const pages=[...view.querySelectorAll('article[data-page]')], nav=[...view.querySelectorAll('nav a[data-page]')], sidebar=view.querySelector('.sidebar'), toggle=view.querySelector('.menu'), toc=view.querySelector('.toc'), results=view.querySelector('.search-results');
    const target=pages.find(p=>p.dataset.page===id)||pages[0];
    for(const p of pages)p.hidden=p!==target;
    const exact=nav.find(a=>a.getAttribute('href')==='#'+target.dataset.page+'/'+anchor);
    for(const a of nav){const active=exact?a===exact:a.dataset.page===target.dataset.page;a.classList.toggle('active',active);if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')}
    for(const b of view.querySelectorAll('[data-set-lang]'))b.setAttribute('aria-pressed',String(b.dataset.setLang===lang));
    toc.replaceChildren();let label=document.createElement('strong');label.textContent=strings[view.dataset.lang].toc;toc.append(label);
    for(const h of target.querySelectorAll('h2[data-anchor],h3[data-anchor]')){let a=document.createElement('a');a.textContent=h.textContent;a.href='#'+target.dataset.page+'/'+encodeURIComponent(h.dataset.anchor);if(h.tagName==='H3')a.style.paddingLeft='23px';toc.append(a)}
    sidebar.classList.remove('open');toggle.setAttribute('aria-expanded','false');results.hidden=true;
    if(view.dataset.lang===lang){
      document.title=target.dataset.title+' | MS45.2 Wiki';
      const elem=anchor?[...target.querySelectorAll('[data-anchor]')].find(e=>e.dataset.anchor===anchor):null;
      if(scroll)requestAnimationFrame(()=>{if(elem)elem.scrollIntoView({block:'start'});else window.scrollTo({top:0,behavior:'instant'})});
    }
  }
}
function setLanguage(next){
  if(next!=='de'&&next!=='en')return;
  lang=next;document.documentElement.lang=lang;
  try{localStorage.setItem('ms45-wiki-language',lang)}catch(_){}
  try{const url=new URL(location.href);if(url.searchParams.has('lang')){url.searchParams.set('lang',lang);history.replaceState(null,'',url)}}catch(_){}
  route();
}
for(const view of views){
  const sidebar=view.querySelector('.sidebar'),toggle=view.querySelector('.menu'),input=view.querySelector('input[type="search"]'),results=view.querySelector('.search-results');
  for(const button of view.querySelectorAll('[data-set-lang]'))button.addEventListener('click',()=>setLanguage(button.dataset.setLang));
  toggle.addEventListener('click',()=>{let open=sidebar.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open))});
  const index=[...view.querySelectorAll('article[data-page]')].flatMap(p=>{let title=p.dataset.title,id=p.dataset.page,items=[{id,title,anchor:'',text:p.textContent}];for(const h of p.querySelectorAll('h2[data-anchor],h3[data-anchor]')){let s=h.nextElementSibling,body='';while(s&&!/^H[23]$/.test(s.tagName)){body+=' '+s.textContent;s=s.nextElementSibling}items.push({id,title:title+' · '+h.textContent,anchor:h.dataset.anchor,text:body})}return items});
  const norm=s=>s.toLocaleLowerCase(view.dataset.lang).normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
  function search(){
    const q=norm(input.value),words=q.split(/\s+/).filter(Boolean);results.replaceChildren();if(!q){results.hidden=true;return}
    const found=index.filter(x=>words.every(w=>norm(x.title+' '+x.text).includes(w))).map(x=>({...x,score:words.filter(w=>norm(x.title).includes(w)).length*5+(x.anchor?1:0)})).sort((a,b)=>b.score-a.score).slice(0,10);
    for(const x of found){let a=document.createElement('a');a.href='#'+x.id+(x.anchor?'/'+encodeURIComponent(x.anchor):'');a.textContent=x.title;let small=document.createElement('small');small.textContent=x.text.replace(/\s+/g,' ').trim().slice(0,140)+'…';a.append(small);a.addEventListener('click',()=>{results.hidden=true;input.blur()});results.append(a)}
    if(!found.length){let p=document.createElement('p');p.textContent=strings[view.dataset.lang].none;results.append(p)}results.hidden=false;
  }
  input.addEventListener('input',search);input.addEventListener('focus',search);input.addEventListener('keydown',e=>{if(e.key==='Escape'){results.hidden=true;input.blur()}else if(e.key==='Enter'){let a=results.querySelector('a');if(a){e.preventDefault();a.click()}}});
  document.addEventListener('click',e=>{if(!e.target.closest('.search'))results.hidden=true});
}
window.addEventListener('hashchange',()=>route());
document.addEventListener('keydown',e=>{if(e.key==='/'&&!['INPUT','TEXTAREA'].includes(document.activeElement.tagName)){e.preventDefault();getView().querySelector('input[type="search"]').focus()}});
route();
})();
