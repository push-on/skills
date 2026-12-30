'use strict';

(() => {
  const dialog = document.querySelector('dialog');
  const field = dialog.querySelector('textarea');
  const manual = dialog.querySelector('.manual');
  const modalCopy = dialog.querySelector('#copy-edit');
  const drafts = new Map();
  const status = document.querySelector('#status');
  const touch = matchMedia('(pointer:coarse)').matches;
  const modifier = /Mac|iPhone|iPad/.test(navigator.platform) ? 'Command' : 'Ctrl';
  const paste = touch ? 'Press and hold the message box. Tap Paste.' :
    'Click the message box. Press ' + modifier + ' + V to paste.';
  let current, lastCopied;

  function closeOnBackdrop(panel) {
    panel.querySelector('.close').onclick = () => panel.close();
    panel.addEventListener('click', event => {
      if (event.target !== panel) return;
      const r = panel.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right ||
          event.clientY < r.top || event.clientY > r.bottom) panel.close();
    });
  }
  closeOnBackdrop(dialog);
  const help = document.querySelector('.help');
  if (help) {
    const walk = document.createElement('dialog');
    walk.className = 'walk';
    walk.setAttribute('aria-labelledby','how-title');
    walk.innerHTML = `<div class="dialog-top"><h2 id="how-title">How to use a prompt</h2>
      <button class="close" aria-label="Close help">&times;</button></div>
      <ol><li><strong>Copy the instructions</strong><p>Find Setup instructions and choose Copy. Already set up? Copy the task you want.</p></li>
      <li><strong>Paste in your chat</strong><p>Open Claude Code or Codex. ${paste}</p></li>
      <li><strong>Press Send</strong><p>Wait for the reply. When setup is done, come back and copy Project setup for your video.</p></li></ol>
      <a href="#setup">Go to setup instructions</a>`;
    const icons = document.querySelectorAll('.flow span svg');
    walk.querySelectorAll('li').forEach((li,i) => li.prepend(icons[i].cloneNode(true)));
    document.body.append(walk);
    closeOnBackdrop(walk);
    help.onclick = () => walk.showModal();
    walk.querySelector('a').onclick = () => walk.close();
  }

  // The same instructions are available on touch through the walkthrough and copy feedback.
  const tip = document.createElement('div');
  tip.className = 'tip';
  tip.hidden = true;
  tip.setAttribute('role','tooltip');
  tip.id = 'action-tip';
  document.body.append(tip);
  let owner, wait;
  function hideTip() {
    clearTimeout(wait);
    tip.hidden = true;
    owner?.removeAttribute('aria-describedby');
    owner = null;
  }
  function scheduleHide() {
    clearTimeout(wait);
    wait = setTimeout(hideTip,140);
  }
  function describe(button,text) {
    function show(delay) {
      hideTip();
      owner = button;
      wait = setTimeout(() => {
        if (!button.isConnected || document.querySelector('dialog[open]')) return;
        tip.textContent = text;
        tip.hidden = false;
        button.setAttribute('aria-describedby',tip.id);
        const r = button.getBoundingClientRect();
        const left = Math.min(document.documentElement.clientWidth-tip.offsetWidth-8,
          Math.max(8, r.left+(r.width-tip.offsetWidth)/2));
        tip.style.left = left + 'px';
        tip.style.top = (r.top > tip.offsetHeight+10 ? r.top-tip.offsetHeight-7 : r.bottom+7) + 'px';
      },delay);
    }
    button.addEventListener('pointerenter', e => { if(e.pointerType==='mouse') show(420); });
    button.addEventListener('pointerleave',scheduleHide);
    button.addEventListener('focus',() => { if (button.matches(':focus-visible')) show(80); });
    button.addEventListener('blur',hideTip);
    button.addEventListener('click',hideTip);
  }
  tip.onpointerenter = () => clearTimeout(wait);
  tip.onpointerleave = hideTip;
  window.addEventListener('scroll',hideTip,{passive:true});
  window.addEventListener('resize',hideTip);
  document.addEventListener('keydown', e => { if(e.key==='Escape') hideTip(); });
  for (const link of document.querySelectorAll('a[download],.actions a:not([download])')) {
    const name = link.closest('article')?.querySelector('h3').textContent;
    const text = link.hasAttribute('download') ?
      (link.getAttribute('aria-label') || (name ? 'Save only the main Edit Video skill.' : 'Save all ten Push On skills in one ZIP file.')) :
      'Open the original website for '+name+'.';
    describe(link,text);
    if(!link.hasAttribute('download')) link.setAttribute('aria-label','Source for '+name);
  }
  const coach = document.createElement('div');
  coach.className = 'coach';
  coach.innerHTML = `<svg class="success" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path pathLength="1" d="m4 12 5 5L20 6"/></svg>
    <div><strong></strong><p></p></div><button aria-label="Dismiss instructions">&times;</button>`;
  coach.querySelector('button').onclick = () => {
    coach.remove();
    lastCopied?.focus({preventScroll:true});
  };
  function reset(button) {
    if (!button) return;
    clearTimeout(button.timer);
    button.classList.remove('done');
    button.querySelector('span').textContent = 'Copy';
  }
  function burst(b){
   const r=b.getBoundingClientRect();
   for(let i=0;i<9;i++){
   const dot=document.createElement('i'),a=Math.PI*(i+1)/10;
   dot.className='bit';dot.style.cssText='position:fixed;left:'+(r.left+r.width/2)+'px;top:'+(r.top+4)+'px;background:'+['#f58e73','#ffcc40','#6bdab6','#9982ec'][i%4];
   document.body.append(dot);
   const dx=Math.cos(a)*(44+i%3*10),dy=-Math.sin(a)*(33+i%4*11);
   dot.animate([{translate:'0 0'},{translate:dx+'px '+dy+'px',opacity:1,offset:.6},{translate:dx*1.15+'px '+(dy+14)+'px',opacity:0}],{duration:570,easing:'ease-out'}).onfinish=()=>dot.remove()
   }
  }
  function copied(source) {
    const row = source.closest('article');
    reset(lastCopied);
    lastCopied = source;
    if(dialog.open) dialog.close();
    source.classList.add('done');
    source.querySelector('span').textContent = 'Copied!';
    source.timer = setTimeout(() => reset(source),2800);
    const title = row.querySelector('h3').textContent+' copied!';
    const next = row.id === 'setup' ? 'Open a new chat in Claude Code or Codex.' :
      'Go to your chat in Claude Code or Codex.';
    const instructions = next+' '+paste+' Press Send.';
    coach.querySelector('strong').textContent = title;
    coach.querySelector('p').textContent = instructions;
    status.textContent = title+' '+instructions;
    const before = row.getBoundingClientRect().top;
    row.after(coach);
    const shift = row.getBoundingClientRect().top-before;
    if(shift) window.scrollBy({top:shift,behavior:'instant'});
    if(!still) burst(source);
    if(coach.getBoundingClientRect().bottom > innerHeight)
      coach.scrollIntoView({block:'nearest'});
  }
  function edit(button) {
    current = button;
    dialog.querySelector('h2').textContent = button.closest('article').querySelector('h3').textContent;
    manual.textContent = '';
    field.value = drafts.get(button) ?? button.dataset.copy;
    modalCopy.disabled = !field.value.trim();
    dialog.showModal();
    field.scrollTop = 0;
    field.setSelectionRange(0,0);
  }
  field.oninput = () => {
    drafts.set(current,field.value);
    modalCopy.disabled = !field.value.trim();
    manual.textContent = '';
  };
  dialog.querySelector('.reset').onclick = () => {
    drafts.delete(current);
    field.value = current.dataset.copy;
    modalCopy.disabled = false;
    manual.textContent = '';
    field.focus();
    field.scrollTop = 0;
  };
  async function copyText(source,text) {
    if(!text.trim()) return edit(source);
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      if(!dialog.open) edit(source);
      field.focus();
      field.select();
      let ok = false;
      try { ok = document.execCommand('copy'); } catch {}
      if(!ok) {
        manual.textContent = (touch ? 'Tap Copy above the selected text.' :
          'Press '+modifier+' + C to copy the selected text.')+' Then paste it in your chat and press Send.';
        return;
      }
    }
    copied(source);
  }
  modalCopy.onclick = () => copyText(current,field.value);
  for(const button of document.querySelectorAll('[data-copy]')) {
    const read = button.parentElement.querySelector('.read');
    describe(read,'See or change the instructions before copying.');
    describe(button,'Copy the instructions to paste into Claude Code or Codex.');
    read.onclick = () => edit(button);
    button.onclick = () => copyText(button,drafts.get(button) ?? button.dataset.copy);
  }
  document.querySelector('nav')?.addEventListener('input',() => coach.remove());
  document.querySelector('nav')?.addEventListener('click',e => {
    if(e.target.closest('button')) coach.remove();
  });
})();
