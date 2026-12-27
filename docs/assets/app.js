const $ = s => document.querySelector(s);
const translations = {
 'Primary':'Ana menü','Toggle navigation':'Menüyü aç veya kapat','Copy installation command':'Kurulum komutunu kopyala',
 'PyReels 3D demo':'PyReels 3D önizlemesi','Animated floating castle rendered with PyReels':'PyReels ile oluşturulmuş uçan kale animasyonu',
 'Play demo':'Oynat','Pause demo':'Duraklat','Seek demo':'Videoda konum seç','Full screen':'Tam ekran','Exit full screen':'Tam ekrandan çık',
 'Features':'Özellikler','Copy quickstart commands':'Hızlı başlangıç komutlarını kopyala',
 'Unable to play this video.':'Video oynatılamadı.','Copy this command':'Komutu kopyala','Copied to clipboard':'Panoya kopyalandı'
};
const translate = text => document.documentElement.lang==='tr' ? translations[text] || text : text;
const demo = $('#demo'), seek = $('#seek'), stage = $('.stage'), toggle = $('#toggle');
const time = n => '0:' + String(Math.floor(n)).padStart(2,'0');
function update() {
  const total = demo.duration || 8;
  seek.max = total;
  seek.value = demo.currentTime;
  seek.style.setProperty('--played', (100 * demo.currentTime / total) + '%');
  $('#clock').textContent = time(demo.currentTime) + ' / ' + time(total);
  toggle.setAttribute('aria-label', translate(demo.paused ? 'Play demo' : 'Pause demo'));
  toggle.querySelector('use').setAttribute('href', demo.paused ? '#play' : '#pause');
}
function playPause() {
  if (demo.paused) demo.play().catch(() => notify('Unable to play this video.'));
  else demo.pause();
}
for (const e of ['play','pause','loadedmetadata','timeupdate','seeked']) demo.addEventListener(e,update);
seek.addEventListener('input', () => {demo.currentTime = Number(seek.value);update()});
toggle.onclick = demo.onclick = playPause;
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) demo.play().catch(update);
const expand = $('#expand');
function labelExpand() {
  expand.setAttribute('aria-label', translate(document.fullscreenElement || stage.classList.contains('full') ? 'Exit full screen' : 'Full screen'));
}
document.addEventListener('fullscreenchange',labelExpand);
expand.onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else if (stage.classList.contains('full')) stage.classList.remove('full');
    else if (stage.requestFullscreen) await stage.requestFullscreen();
    else if (demo.webkitEnterFullscreen) demo.webkitEnterFullscreen();
    else stage.classList.add('full');
  } catch {stage.classList.toggle('full')}
  labelExpand();
};
const menu = $('.menu'), nav = $('#nav');
function setMenu(open) {nav.classList.toggle('open',open);menu.setAttribute('aria-expanded',String(open))}
menu.onclick = () => setMenu(!nav.classList.contains('open'));
document.addEventListener('click',e=>{if(!menu.contains(e.target)) setMenu(false)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){setMenu(false);stage.classList.remove('full');labelExpand()}});
function active(){
  const hash = location.hash || '#overview';
  nav.querySelectorAll('a').forEach(a=>a.classList.toggle('active',a.hash===hash && a.origin===location.origin));
}
window.addEventListener('hashchange',active);active();
const enTitle=document.title;
const description=$('meta[name="description"]'), enDescription=description.content;
const labels=[...document.querySelectorAll('[aria-label]')].map(el=>[el,el.getAttribute('aria-label')]);
const languages=document.querySelectorAll('[data-lang]');
function setLanguage(lang,save=false){
  document.documentElement.lang=lang;
  document.title=lang==='tr'?'PyReels — Python ile 2D ve 3D video üretimi':enTitle;
  description.content=lang==='tr'?'Python ile 2D ve 3D animasyonlar oluştur, seslendirmeyi eşleştir ve videoları bilgisayarında MP4 olarak kaydet.':enDescription;
  labels.forEach(([el,label])=>el.setAttribute('aria-label',translate(label)));
  languages.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.lang===lang)));
  update();labelExpand();
  if(save){
    try{localStorage.setItem('pyreels-language',lang)}catch{}
    try{const u=new URL(location.href);u.searchParams.set('lang',lang);history.replaceState(null,'',u)}catch{}
  }
}
let language=new URLSearchParams(location.search).get('lang');
if(!['en','tr'].includes(language)){try{language=localStorage.getItem('pyreels-language')}catch{}}
setLanguage(language==='tr'?'tr':'en');
languages.forEach(el=>el.onclick=()=>setLanguage(el.dataset.lang,true));
let timer;
function notify(message) {
  clearTimeout(timer);$('.toast').textContent = translate(message);
  timer=setTimeout(()=>$('.toast').textContent='',2100);
}
const commands=$('#commands'), initial=commands.textContent;
document.querySelectorAll('[data-template]').forEach(tab=>tab.onclick=()=>{
  document.querySelectorAll('[data-template]').forEach(t=>t.setAttribute('aria-pressed',String(t===tab)));
  commands.textContent=initial.replace('ranking_bars',tab.dataset.template);
});
document.querySelectorAll('.copy').forEach(button=>button.onclick=async ()=>{
  const value=button.dataset.copy || commands.textContent;
  try {await navigator.clipboard.writeText(value)}
  catch {
    const field=document.createElement('textarea');field.value=value;field.style.position='fixed';field.style.top='0';
    document.body.append(field);field.select();
    let ok=false;try{ok=document.execCommand('copy')}catch{}finally{field.remove();button.focus()}
    if(!ok){window.prompt(translate('Copy this command'),value);return}
  }
  button.querySelector('use').setAttribute('href','#check');notify('Copied to clipboard');
  setTimeout(()=>button.querySelector('use').setAttribute('href','#copy'),1600);
});
