const $ = s => document.querySelector(s);
const demo = $('#demo'), seek = $('#seek'), stage = $('.stage'), toggle = $('#toggle');
const time = n => '0:' + String(Math.floor(n)).padStart(2,'0');
function update() {
  const total = demo.duration || 8;
  seek.max = total;
  seek.value = demo.currentTime;
  seek.style.setProperty('--played', (100 * demo.currentTime / total) + '%');
  $('#clock').textContent = time(demo.currentTime) + ' / ' + time(total);
  toggle.setAttribute('aria-label', demo.paused ? 'Play demo' : 'Pause demo');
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
  expand.setAttribute('aria-label',document.fullscreenElement || stage.classList.contains('full') ? 'Exit full screen' : 'Full screen');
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
let timer;
function notify(message) {
  clearTimeout(timer);$('.toast').textContent = message;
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
    if(!ok){window.prompt('Copy this command',value);return}
  }
  button.querySelector('use').setAttribute('href','#check');notify('Copied to clipboard');
  setTimeout(()=>button.querySelector('use').setAttribute('href','#copy'),1600);
});
