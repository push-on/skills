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
  // Only the real Copy buttons access the clipboard. The demo draws a sample chat.
  const art = (path, fill='none') => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="${fill}" stroke="currentColor" stroke-width="2"><path d="${path}"/></svg>`;
  const check = art('M4 12l5 5L20 6');
  const pointer = touch
    ? art('M9 12V4a2 2 0 0 1 4 0v6c1-2 4-1 4 1 2-1 4 0 4 2v4l-3 5H9l-6-8q-1-4 3-2l3 3Z','#fff')
    : art('M3 2l18 11-8 1-4 8Z','#fff');
  const symbols = [
    art('M6 15H3V3h12v3M9 9h12v12H9z'),
    art('M8 5H4v17h16V5h-4M8 11h8m-8 5h6M8 2h8v5H8z'),
    art('M2 10 22 2l-7 20-4-9-9-3Zm9 3L22 2')
  ];

  function tutorial(host, first) {
    const names = ['Copy','Paste','Send'];
    const tips = ['Choose Copy on Setup instructions.', 'Open Claude Code or Codex. '+paste, 'Press Send in your chat.'];
    const keys = touch ? '<b>Hold</b> &rarr; <kbd>Paste</kbd>' :
      `<kbd>${modifier}</kbd> + <kbd>V</kbd>`;
    const stages = [
      `<div class="sample-card">
        <div class="sample-title">${art('M12 2v13m-5-5 5 5 5-5M3 16v5h18v-5')}Setup instructions</div>
        <div class="sample-actions"><span>${art('M2 5q5-3 10 0 5-3 10 0v15q-5-3-10 0-5-3-10 0ZM12 5v15')}Read</span>
          <span class="sample-copy"><i>${symbols[0]}Copy</i><i>${check}Copied!</i><em>${pointer}</em></span></div>
      </div>`,
      `<div class="shortcut">${keys}</div>
       <div class="message"><div class="insertion"></div><div class="sample-lines"></div><em>${pointer}</em><span class="send-arrow">${art('M12 20V4m-7 7 7-7 7 7')}</span></div>`,
      `<div class="sent-sample">${check}<div class="sample-lines"></div></div>
       <div class="message"><div class="sample-lines"></div>
       <span class="send-arrow">${art('M12 20V4m-7 7 7-7 7 7')}<em>${pointer}</em></span></div>`
    ];
    host.innerHTML = `<div class="demo-visual" aria-hidden="true"></div>
      <div class="demo-bar" role="group" aria-label="Tutorial steps">
      ${names.map((name,i) => i < first ? '' : `<button type="button" data-step="${i}" aria-label="${name} demo">${symbols[i]}${name}</button>`).join('')}
      <button type="button" class="playback"></button></div>
      <span class="sr-only" role="status"></span>`;
    host.classList.toggle('touch-demo',touch);
    const visual = host.querySelector('.demo-visual');
    const toggle = host.querySelector('.playback');
    const tabs = [...host.querySelectorAll('[data-step]')];
    let step, paused, finished;
    function controls() {
      const replay = finished;
      toggle.setAttribute('aria-label',replay ? 'Replay tutorial' : paused ? 'Play tutorial' : 'Pause tutorial');
      toggle.innerHTML = replay ? art('M3 11a9 9 0 1 1 2 7M3 4v7h7') :
        paused ? art('M6 3v18l14-9Z','currentColor') : art('M8 5v14m8-14v14');
      toggle.hidden = still;
      host.classList.toggle('paused',paused);
    }
    function show(i) {
      step = i;
      finished = false;
      paused = still;
      host.dataset.scene = names[i];
      host.style.setProperty('--duration',i===1?'4.6s':'3.4s');
      tabs.forEach(tab => tab.setAttribute('aria-current',Number(tab.dataset.step)===step?'step':'false'));
      visual.innerHTML = `<div class="demo-window"><div class="window-title">
          <span></span>${i===0?'Push On':'Claude Code or Codex'}</div>
          <div class="demo-body">${stages[i]}</div></div><div class="demo-time"></div>`;
      host.querySelector('[role=status]').textContent = tips[i];
      controls();
    }
    visual.addEventListener('animationend', e => {
      if (e.animationName !== 'guide-time' || !host.isConnected) return;
      if (step<2) show(step+1);
      else { finished = true; controls(); }
    });
    toggle.onclick = () => {
      if (finished) return show(first);
      paused = !paused;
      controls();
    };
    tabs.forEach(tab => tab.onclick = () => show(Number(tab.dataset.step)));
    motionPref.addEventListener('change',() => { if (host.isConnected) show(step ?? first); });
    return () => show(first);
  }

  const help = document.querySelector('.help');
  if (help) {
    const walk = document.createElement('dialog');
    walk.className = 'walk';
    walk.setAttribute('aria-labelledby','how-title');
    walk.innerHTML = `<div class="dialog-top"><h2 id="how-title">How to use a prompt</h2>
      <button class="close" aria-label="Close help">&times;</button></div>
      <div class="demo"></div><a href="#setup">Go to setup instructions</a>`;
    const start = tutorial(walk.querySelector('.demo'),0);
    document.body.append(walk);
    closeOnBackdrop(walk);
    help.onclick = () => { walk.showModal(); start(); };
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
  coach.innerHTML = `<div class="coach-top">${check}<strong></strong>
    <button aria-label="Dismiss instructions">&times;</button></div><div class="demo"></div>`;
  const playNext = tutorial(coach.querySelector('.demo'),1);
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
    status.textContent = title+' '+instructions;
    const before = row.getBoundingClientRect().top;
    row.after(coach);
    playNext();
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
