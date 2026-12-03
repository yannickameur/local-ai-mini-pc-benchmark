"use strict";
document.querySelectorAll(".explorer").forEach(root => {
  const tabs = Array.from(root.querySelectorAll(".explorer-tab"));
  const panels = Array.from(root.querySelectorAll(".explorer-panel"));
  if (!tabs.length) return;
  const list = root.querySelector(".explorer-tabs");
  list.setAttribute("role","tablist");
  list.setAttribute("aria-orientation","vertical");
  function activate(key, updateHash=false, focus=false) {
    const chosen = tabs.find(tab => tab.dataset.target === key) || tabs[0];
    tabs.forEach((tab,i) => {
      const active = tab === chosen;
      tab.setAttribute("role","tab");
      tab.id = "tab-" + tab.dataset.target;
      tab.setAttribute("aria-controls",tab.dataset.target);
      tab.setAttribute("aria-selected",String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    panels.forEach(panel => {
      panel.setAttribute("role","tabpanel");
      panel.setAttribute("aria-labelledby","tab-" + panel.dataset.panel);
      panel.hidden = panel.dataset.panel !== chosen.dataset.target;
    });
    if (updateHash) history.pushState(null,"","#"+encodeURIComponent(chosen.dataset.target));
    if (focus) chosen.focus();
  }
  function hashKey(){try{return decodeURIComponent(location.hash.slice(1));}catch{return "";}}
  tabs.forEach((tab,i)=>{
    tab.addEventListener("click",event=>{event.preventDefault();activate(tab.dataset.target,true,true);});
    tab.addEventListener("keydown",event=>{
      let target;
      if(["ArrowDown","ArrowRight"].includes(event.key)) target=(i+1)%tabs.length;
      else if(["ArrowUp","ArrowLeft"].includes(event.key)) target=(i+tabs.length-1)%tabs.length;
      else if(event.key==="Home") target=0;
      else if(event.key==="End") target=tabs.length-1;
      else return;
      event.preventDefault();activate(tabs[target].dataset.target,true,true);
    });
  });
  window.addEventListener("hashchange",()=>activate(hashKey()));
  window.addEventListener("popstate",()=>activate(hashKey()));
  activate(hashKey());
  root.classList.add("ready");
});
document.querySelectorAll(".filterable").forEach(root=>{
  const filters=Array.from(root.querySelectorAll("select[data-filter]"));
  const rows=Array.from(root.querySelectorAll("tbody > tr"));
  const count=root.querySelector(".filter-count");
  function update(){
    let shown=0;
    rows.forEach(row=>{
      const visible=filters.every(filter=>!filter.value||row.dataset[filter.dataset.filter]===filter.value);
      row.hidden=!visible;
      if(visible)shown++;
    });
    count.textContent=shown+" "+count.dataset.countLabel;
    const empty=root.querySelector(".filter-empty");
    if(empty)empty.hidden=shown!==0;
  }
  filters.forEach(filter=>filter.addEventListener("change",update));
  update();
});
