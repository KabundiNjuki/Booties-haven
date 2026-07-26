// Booties Haven — shared front-end behaviour (server-rendered version)

function getCookie(name){
  const m = document.cookie.match('(^|;)\\s*'+name+'\\s*=\\s*([^;]+)');
  return m ? m.pop() : '';
}
const CSRF_TOKEN = () => getCookie('csrftoken');

// -------- Reveal on scroll --------
function observeReveal(root){
  const els = (root||document).querySelectorAll(".reveal:not(.in)");
  const io = new IntersectionObserver((entries)=>{
    entries.forEach(e=>{ if(e.isIntersecting){ e.target.classList.add("in"); io.unobserve(e.target); } });
  },{threshold:.1});
  els.forEach(el=>io.observe(el));
}

// -------- Header: scroll shadow + mobile menu + search toggle --------
function initHeader(){
  const hdr = document.getElementById("siteHeader");
  if(hdr){ window.addEventListener("scroll",()=>hdr.classList.toggle("scrolled",window.scrollY>10)); }

  const menuToggle = document.getElementById("menuToggle");
  const nav = document.getElementById("mainNav");
  if(menuToggle && nav){
    menuToggle.addEventListener("click",()=>nav.classList.toggle("open"));
  }

  const toggle = document.getElementById("searchToggle");
  const panel = document.getElementById("headerSearch");
  const input = document.getElementById("headerSearchInput");
  const closeBtn = document.getElementById("searchClose");
  if(toggle && panel){
    toggle.addEventListener("click",()=>{
      const open = !panel.hasAttribute("hidden");
      if(open){ panel.setAttribute("hidden",""); toggle.setAttribute("aria-expanded","false"); }
      else{ panel.removeAttribute("hidden"); toggle.setAttribute("aria-expanded","true"); setTimeout(()=>input&&input.focus(),50); }
    });
    closeBtn && closeBtn.addEventListener("click",()=>{ panel.setAttribute("hidden",""); toggle.setAttribute("aria-expanded","false"); });
  }
}

// -------- Toast --------
let toastTimer;
function showToast(msg){
  const t = document.getElementById("toast");
  if(!t) return;
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(()=>t.classList.remove("show"), 3200);
}

// -------- Cart count bump --------
function setCartCount(n){
  const el = document.getElementById("cartCount");
  if(!el) return;
  el.textContent = n;
  el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump");
}

// -------- Cart drawer --------
function openDrawer(){
  document.getElementById("drawerBackdrop").classList.add("open");
  document.getElementById("cartDrawer").classList.add("open");
  document.body.style.overflow = "hidden";
  refreshDrawer();
}
function closeDrawer(){
  document.getElementById("drawerBackdrop").classList.remove("open");
  document.getElementById("cartDrawer").classList.remove("open");
  if(!document.getElementById("qvModal").classList.contains("open")) document.body.style.overflow = "";
}
function refreshDrawer(){
  fetch(window.CART_DRAWER_URL, {headers:{"x-requested-with":"fetch"}})
    .then(r=>r.text()).then(html=>{ document.getElementById("cartDrawerBody").innerHTML = html; observeReveal(document.getElementById("cartDrawerBody")); });
}
function renderDrawerHtml(html){
  document.getElementById("cartDrawerBody").innerHTML = html;
}

// -------- Quick view modal --------
function openQuickView(url){
  const backdrop = document.getElementById("qvBackdrop");
  const modal = document.getElementById("qvModal");
  backdrop.classList.add("open");
  modal.classList.add("open");
  document.body.style.overflow = "hidden";
  document.getElementById("qvBody").innerHTML = '<div class="empty" style="padding:60px"><p>Loading…</p></div>';
  fetch(url, {headers:{"x-requested-with":"fetch"}})
    .then(r=>r.text()).then(html=>{ document.getElementById("qvBody").innerHTML = html; });
}
function closeQuickView(){
  document.getElementById("qvBackdrop").classList.remove("open");
  document.getElementById("qvModal").classList.remove("open");
  if(!document.getElementById("cartDrawer").classList.contains("open")) document.body.style.overflow = "";
}
window.openQuickView = openQuickView;

// -------- Delegated events (work for content injected later, e.g. quick view) --------
function initDelegatedEvents(){
  document.addEventListener("click", function(e){
    // Size chip selection
    const chip = e.target.closest(".size-chip");
    if(chip && !chip.classList.contains("disabled")){
      const list = chip.closest(".size-list");
      list.querySelectorAll(".size-chip").forEach(c=>c.classList.remove("active"));
      chip.classList.add("active");
      const form = chip.closest("form");
      if(form){ const hidden = form.querySelector('input[name="size"]'); if(hidden) hidden.value = chip.dataset.size; }
    }

    // Gallery thumb swap (product detail + quick view)
    const thumb = e.target.closest(".gallery-thumb");
    if(thumb){
      const gallery = thumb.closest(".gallery");
      gallery.querySelectorAll(".gallery-thumb").forEach(t=>t.classList.remove("active"));
      thumb.classList.add("active");
      const main = gallery.querySelector(".gallery-main");
      if(main) main.src = thumb.dataset.src;
    }

    // Cart drawer open/close
    const cartIcon = e.target.closest("#cartIconBtn");
    if(cartIcon && cartIcon.dataset.authenticated === "1"){ e.preventDefault(); openDrawer(); }
    if(e.target.closest("#drawerClose") || e.target.closest("#drawerBackdrop") || e.target.closest("#drawerKeepShopping")){ closeDrawer(); }

    // Quick view close
    if(e.target.closest("#qvClose") || e.target.closest("#qvBackdrop")){ closeQuickView(); }

    // Remove from cart (inside drawer)
    const removeBtn = e.target.closest(".cl-remove[data-remove-url]");
    if(removeBtn){
      e.preventDefault();
      fetch(removeBtn.dataset.removeUrl, {
        method:"POST",
        headers:{"X-CSRFToken":CSRF_TOKEN(), "x-requested-with":"fetch"},
      }).then(r=>r.json()).then(data=>{
        if(data.drawer_html!==undefined) renderDrawerHtml(data.drawer_html);
        if(data.cart_count!==undefined) setCartCount(data.cart_count);
        showToast("Removed from your bag.");
      });
    }
  });

  document.addEventListener("keydown", function(e){
    if(e.key === "Escape"){ closeDrawer(); closeQuickView(); }
  });

  // Ajax add-to-cart (product detail page + quick view modal)
  document.addEventListener("submit", function(e){
    const form = e.target.closest(".ajax-add-form");
    if(!form) return;
    if(document.body.dataset.authenticated !== "1") return; // let it submit normally -> login redirect
    e.preventDefault();
    const btn = form.querySelector('button[type="submit"]');
    if(btn){ btn.classList.add("btn-loading"); btn.disabled = true; }
    fetch(form.action, {
      method:"POST",
      headers:{"x-requested-with":"fetch"},
      body:new FormData(form),
    }).then(r=>r.json()).then(data=>{
      if(btn){ btn.classList.remove("btn-loading"); btn.disabled = false; }
      if(data.success){
        showToast(data.message);
        setCartCount(data.cart_count);
        if(data.drawer_html!==undefined) renderDrawerHtml(data.drawer_html);
        closeQuickView();
        openDrawer();
      } else {
        showToast(data.message || "Please choose a size.");
      }
    }).catch(()=>{
      if(btn){ btn.classList.remove("btn-loading"); btn.disabled = false; }
      showToast("Something went wrong — please try again.");
    });
  });
}

// -------- Horizontal category / brand strips: drag-to-scroll + arrow buttons --------
function initHorizontalScrollers(){
  document.querySelectorAll("[data-hscroll]").forEach(track=>{
    let isDown=false, startX, scrollLeft;
    track.addEventListener("pointerdown", e=>{ isDown=true; track.classList.add("dragging"); startX=e.pageX; scrollLeft=track.scrollLeft; });
    window.addEventListener("pointerup", ()=>{ isDown=false; track.classList.remove("dragging"); });
    track.addEventListener("pointerleave", ()=>{ isDown=false; track.classList.remove("dragging"); });
    track.addEventListener("pointermove", e=>{ if(!isDown) return; track.scrollLeft = scrollLeft - (e.pageX - startX); });

    const wrap = track.closest("[data-hscroll-wrap]");
    if(wrap){
      const prev = wrap.querySelector("[data-hscroll-prev]");
      const next = wrap.querySelector("[data-hscroll-next]");
      const step = ()=> Math.min(track.clientWidth*0.8, 480);
      prev && prev.addEventListener("click", ()=> track.scrollBy({left:-step(), behavior:"smooth"}));
      next && next.addEventListener("click", ()=> track.scrollBy({left:step(), behavior:"smooth"}));
    }
  });
}

document.addEventListener("DOMContentLoaded",()=>{
  initHeader();
  observeReveal();
  initDelegatedEvents();
  initHorizontalScrollers();
});

// -------- Live search dropdown --------
function initLiveSearch(){
  const input = document.getElementById("headerSearchInput");
  const dropdown = document.getElementById("searchDropdown");
  const inner = document.getElementById("searchDropdownInner");
  if(!input || !dropdown || !inner) return;

  let debounceTimer;
  let lastQuery = "";

  function closeDropdown(){
    dropdown.setAttribute("hidden","");
    dropdown.classList.remove("open");
  }

  function openDropdown(){
    dropdown.removeAttribute("hidden");
    dropdown.classList.add("open");
  }

  function formatPrice(p){
    if(!p && p !== 0) return "";
    return "KSh " + Number(p).toLocaleString();
  }

  function renderResults(data, query){
    if(!data.results || data.results.length === 0){
      inner.innerHTML = '<div class="search-no-results">No products found for "<strong>' + escHtml(query) + '</strong>"</div>';
      openDropdown();
      return;
    }
    let html = "";
    data.results.forEach(function(item){
      const imgHtml = item.image
        ? '<img class="search-result-img" src="' + escHtml(item.image) + '" alt="' + escHtml(item.name) + '">'
        : '<div class="search-result-img-placeholder"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="22" height="22"><path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/></svg></div>';
      const meta = [item.category, item.brand].filter(Boolean).join(" · ");
      html += '<a href="' + escHtml(item.url) + '" class="search-result-item">'
        + imgHtml
        + '<div class="search-result-info">'
        + '<div class="search-result-name">' + escHtml(item.name) + '</div>'
        + (meta ? '<div class="search-result-meta">' + escHtml(meta) + '</div>' : '')
        + '</div>'
        + (item.price ? '<span class="search-result-price">' + formatPrice(item.price) + '</span>' : '')
        + '</a>';
    });
    if(data.total > data.results.length){
      html += '<a href="' + window.location.origin + '/shop/?q=' + encodeURIComponent(query) + '" class="search-view-all">View all ' + data.total + ' results →</a>';
    }
    inner.innerHTML = html;
    openDropdown();
  }

  function escHtml(str){
    if(!str) return "";
    return String(str).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
  }

  input.addEventListener("input", function(){
    const q = input.value.trim();
    clearTimeout(debounceTimer);
    if(q.length < 2){ closeDropdown(); lastQuery = ""; return; }
    if(q === lastQuery) return;
    lastQuery = q;
    debounceTimer = setTimeout(function(){
      const url = window.SEARCH_SUGGESTIONS_URL + "?q=" + encodeURIComponent(q);
      fetch(url, {headers:{"x-requested-with":"fetch"}})
        .then(function(r){ return r.json(); })
        .then(function(data){ renderResults(data, q); })
        .catch(function(){ closeDropdown(); });
    }, 220);
  });

  // Close dropdown when clicking outside
  document.addEventListener("click", function(e){
    if(!e.target.closest("#headerSearch")){ closeDropdown(); }
  });

  // Navigate with keyboard
  input.addEventListener("keydown", function(e){
    if(e.key === "Escape"){ closeDropdown(); input.blur(); }
    if(e.key === "Enter"){
      // Let the form submit naturally (goes to /shop/?q=...)
      closeDropdown();
    }
    if(e.key === "ArrowDown"){
      e.preventDefault();
      const first = dropdown.querySelector(".search-result-item");
      if(first) first.focus();
    }
  });

  dropdown.addEventListener("keydown", function(e){
    const items = Array.from(dropdown.querySelectorAll(".search-result-item, .search-view-all"));
    const idx = items.indexOf(document.activeElement);
    if(e.key === "ArrowDown"){ e.preventDefault(); if(idx < items.length-1) items[idx+1].focus(); }
    if(e.key === "ArrowUp"){ e.preventDefault(); if(idx > 0) items[idx-1].focus(); else input.focus(); }
    if(e.key === "Escape"){ closeDropdown(); input.focus(); }
  });
}

// -------- Filter panel toggle --------
function initFilterPanel(){
  const btn = document.getElementById("filterToggleBtn");
  const panel = document.getElementById("filterPanel");
  const overlay = document.getElementById("filterOverlay");
  const closeBtn = document.getElementById("filterPanelClose");
  if(!btn || !panel) return;

  function openPanel(){
    panel.removeAttribute("hidden");
    overlay && overlay.removeAttribute("hidden");
    // Trigger CSS transition
    requestAnimationFrame(function(){
      requestAnimationFrame(function(){
        panel.classList.add("open");
        overlay && overlay.classList.add("open");
      });
    });
    btn.setAttribute("aria-expanded","true");
    document.body.style.overflow = "hidden";
  }

  function closePanel(){
    panel.classList.remove("open");
    overlay && overlay.classList.remove("open");
    btn.setAttribute("aria-expanded","false");
    document.body.style.overflow = "";
    // Hide after transition
    setTimeout(function(){
      if(!panel.classList.contains("open")){
        panel.setAttribute("hidden","");
        overlay && overlay.setAttribute("hidden","");
      }
    }, 360);
  }

  btn.addEventListener("click", function(){
    if(panel.hasAttribute("hidden") || !panel.classList.contains("open")){
      openPanel();
    } else {
      closePanel();
    }
  });

  closeBtn && closeBtn.addEventListener("click", closePanel);
  overlay && overlay.addEventListener("click", closePanel);

  document.addEventListener("keydown", function(e){
    if(e.key === "Escape" && panel.classList.contains("open")) closePanel();
  });
}

// -------- Guest cart: allow cart icon to open drawer for guests too --------
// Override the click handler to allow guest cart access
function patchGuestCart(){
  document.addEventListener("click", function(e){
    const cartIcon = e.target.closest("#cartIconBtn");
    if(cartIcon && cartIcon.dataset.authenticated !== "1"){
      // Guest: navigate to cart page instead of opening drawer
      // (drawer requires session-based cart endpoint)
      // Let the default link behaviour work (href="{% url 'store:cart' %}")
    }
  }, true); // capture phase — runs before the existing delegated handler
}

// -------- Init all new features --------
document.addEventListener("DOMContentLoaded", function(){
  initLiveSearch();
  initFilterPanel();
  patchGuestCart();
});
