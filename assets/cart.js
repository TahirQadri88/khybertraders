// ── Shared cart / checkout logic ────────────────────────────────────────
// Loaded by both index.html (full catalog app) and every /s/*.html product
// page (single-product page). Keep this the ONLY copy of this logic —
// index.html and /s/ pages must never have their own separate versions.
//
// On index.html, product lookups fall back to the full `allProducts` array.
// On a /s/ page, there is no full catalog fetch — the single product's data
// is embedded inline as `window.__PRODUCT__` by the page generator.

const firebaseConfig = {
    apiKey:            "AIzaSyDmP8suwaaxxklzxLn3tYx0TsYTDAzaank",
    authDomain:        "khyber-traders.firebaseapp.com",
    projectId:         "khyber-traders",
    storageBucket:     "khyber-traders.firebasestorage.app",
    messagingSenderId: "292355832428",
    appId:             "1:292355832428:web:5983dcc70914cf18fb3649"
};
firebase.initializeApp(firebaseConfig);
const db = firebase.firestore();

const BASE_URL = 'https://animalhealth.pk';

// Cloudinary-hosted product photos are served at whatever resolution they
// were uploaded at, with no resize applied -- the browser was downloading
// full-size originals just to paint a 280px-wide card thumbnail. Cloudinary
// supports resizing/compressing on the fly via URL segments, so this is a
// non-destructive view of the same asset (the original upload is untouched).
// Non-Cloudinary images (plain files under /images/) pass through unchanged
// since there's no transform service in front of them.
function cldOptimize(url, width) {
    if (!url || !url.includes('res.cloudinary.com') || !url.includes('/upload/')) return url;
    return url.replace('/upload/', `/upload/w_${width},q_auto,f_auto,c_limit/`);
}

let shopSettings = { minOrderValue: 0 };
let cart = [];
let _pdpPackSize = null;

// Cart persistence: items are self-contained snapshots (name, price, pack
// size, image, qty) taken at add-time, not live references to product data,
// so writing/reading the whole array is safe on both index.html and every
// /s/ page. Fails silently if storage is unavailable (private browsing,
// quota) -- the cart still works in-memory for that session either way.
const CART_STORAGE_KEY = 'kt_cart_v1';
function saveCartToStorage() {
    try { localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart)); } catch (e) {}
}
function restoreCartFromStorage() {
    try {
        const raw = localStorage.getItem(CART_STORAGE_KEY);
        if (!raw) return;
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
            cart = parsed.filter(x => x && typeof x === 'object' && typeof x.name === 'string' && typeof x.key === 'string');
            cart.forEach(x => { if (x.priceDisplay) x.priceDisplay = fmtPrice(x.priceDisplay); if (x.packSize && x.packSize.price) x.packSize.price = fmtPrice(x.packSize.price); });
        }
    } catch (e) {}
}

// Prices are typed by hand in the admin panel ("Rs 500", "Rs. 10000",
// "Rs.40000", "Rs 80/-", "2000"). Show them in one brand format,
// "Rs. 12,500". A plain price becomes that; an Rs amount inside a longer
// note ("@235 (Rs 9400)") is formatted in place; anything else is left as
// typed. Idempotent. Mirrors fmt_price() in scripts/pagegen_helpers.py.
function fmtPrice(str) {
    const s = String(str == null ? '' : str).trim();
    const group = n => String(parseInt(n.replace(/,/g, ''), 10)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    const whole = s.match(/^(?:Rs\.?|PKR)?\s*(\d{1,3}(?:,\d{3})+|\d+)\s*(?:\/-)?$/i);
    if (whole) return 'Rs. ' + group(whole[1]);
    return s.replace(/(?:Rs\.?|PKR)\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\s*\/-)?/gi, (_, n) => 'Rs. ' + group(n));
}
// Brand rule: no emoji in product text. Names and descriptions typed in
// the admin panel sometimes carry flags, ticks or animal emoji; strip them
// for display only (names stay unchanged as cart keys and in URLs). ©, ®
// and ™ are kept: dropping the U+FE0F after ® makes it plain text again.
// Mirrors strip_emoji() in scripts/pagegen_helpers.py.
function stripEmoji(str) {
    return String(str == null ? '' : str)
        .replace(/[\u{1F000}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE0F}\u{200D}\u{20E3}]/gu, '')
        .split('\n').map(l => l.replace(/[ \t]{2,}/g, ' ').trim()).join('\n').trim();
}
function parsePrice(str) {
    if (!str) return null;
    const m = str.replace(/,/g, '').match(/\d+/);
    return m ? parseInt(m[0]) : null;
}
function formatPKR(num) {
    return 'Rs. ' + num.toLocaleString('en-PK');
}

function findProduct(name) {
    if (window.__PRODUCT__ && window.__PRODUCT__.name === name) return window.__PRODUCT__;
    if (typeof allProducts !== 'undefined') return allProducts.find(x => x.name === name);
    return null;
}

// Must stay identical to the private copy in admin.html and to
// get_clean_slug() in scripts/pagegen_helpers.py -- checked by
// scripts/test_js_python_parity.py rather than physically shared, since
// admin.html can't also load this file (duplicate firebase.initializeApp()).
function getCleanSlug(name) {
    if (!name) return '';
    return name.toLowerCase().replace(/&/g, 'and').replace(/\s+/g, '-').replace(/[^a-z0-9-]/g, '');
}

// Mirrors cat_title() in scripts/pagegen_helpers.py so share captions match
// the category-page headings instead of shouting in ALL CAPS. Checked by
// scripts/test_js_python_parity.py. Capitalizes each run of letters
// separately (matching Python's str.title(), which treats a hyphen as a
// word boundary) rather than each whitespace-delimited token -- otherwise
// "anti-lice" only capitalized the leading "A" and stayed "Anti-lice".
function catTitle(cat) {
    return (cat || '').replace(/[a-z]+/gi, w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
        .replace(/\bAnd\b/g, 'and').replace(/\bFor\b/g, 'for').replace(/\bOf\b/g, 'of')
        .replace(/\bDewromer\b/g, 'Dewormer'); // the category is misspelt in Firestore; its URL slug keeps the old spelling
}

// Product descriptions are typed for WhatsApp, where *text* means bold, so
// the site was showing literal asterisks. waDescHtml escapes first, then
// turns *text* into <strong>; waDescPlain is for clamped/plain-text spots.
function waDescPlain(s) {
    return String(s || '').replace(/\*([^*\n]+)\*/g, '$1').replace(/\*/g, '');
}
function waDescHtml(s) {
    const escaped = String(s || '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;' }[c]));
    const out = escaped.replace(/\*([^*\n]+)\*/g, '<strong>$1</strong>').replace(/\*/g, '');
    // Urdu-only lines read right to left in Nastaliq (mirrors wa_desc_html).
    return out.split('\n').map(l => /[\u0600-\u06FF]/.test(l) && !/[A-Za-z]/.test(l.replace(/<[^>]+>/g, '')) ? `<span class="ur-line" lang="ur" dir="rtl">${l}</span>` : l).join('\n');
}

async function fetchSettings() {
    try {
        const doc = await db.collection('settings').doc('shop').get();
        if (doc.exists) shopSettings = { ...shopSettings, ...doc.data() };
        const note = document.getElementById('cart-min-order-note');
        if (note && shopSettings.minOrderValue > 0) {
            note.innerHTML = 'Minimum order value for delivery: <strong>' + formatPKR(shopSettings.minOrderValue) + '</strong><br>Delivery Charges Apply according to your area and vehicle';
            note.classList.remove('hidden');
        }
        const policyLine = document.getElementById('policy-min-order-line');
        const policyVal  = document.getElementById('policy-min-order');
        if (policyLine && policyVal && shopSettings.minOrderValue > 0) {
            policyVal.textContent = formatPKR(shopSettings.minOrderValue);
            policyLine.classList.remove('hidden');
        }
        const coLine = document.getElementById('checkout-min-order-line');
        const coVal  = document.getElementById('checkout-min-order');
        if (coLine && coVal && shopSettings.minOrderValue > 0) {
            coVal.textContent = formatPKR(shopSettings.minOrderValue);
            coLine.classList.remove('hidden');
        }
        if (typeof generateTiles === 'function' && typeof allProducts !== 'undefined' && allProducts.length) generateTiles();
    } catch (e) { /* settings not yet configured — silent */ }
}

// ── Shared UI style (new brand style, Dec 2026) ─────────────────────────
// Buttons in normal case on rounded corners, narrow Archivo headings, cream
// and stone neutrals. Used by the homepage, product pages, the order list,
// the product popup and checkout, so every screen speaks the same style.
(function ktUiStyles() {
    if (document.getElementById('kt-ui-style')) return;
    const st = document.createElement('style'); st.id = 'kt-ui-style';
    st.textContent = `.kt-btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:0 18px;border-radius:6px;border:1px solid transparent;font:700 16px/1.2 Manrope,sans-serif;text-transform:none;letter-spacing:0;text-decoration:none;cursor:pointer;transition:background-color .15s,color .15s,border-color .15s}
.kt-btn-sm{min-height:42px;font-size:15px;padding:0 14px}
.kt-btn-block{display:flex;width:100%}
.kt-btn-dark{background:#131313;color:#fff}.kt-btn-dark:hover{background:#000}
.kt-btn-wa{background:#15803D;color:#fff}.kt-btn-wa:hover{background:#166534}
.kt-btn-yellow{background:#FFF200;color:#131313}.kt-btn-yellow:hover{background:#131313;color:#FFF200}
.kt-btn-line{background:#fff;color:#131313;border-color:#131313}.kt-btn-line:hover{background:#F6F3EA}
.kt-h{font-family:Archivo,Manrope,sans-serif;font-stretch:78%;font-weight:800;line-height:1.1;color:#131313}
.kt-note{background:#F6F3EA;border-left:4px solid #131313;padding:10px 12px;font:400 15px/1.45 Manrope,sans-serif;color:#131313;border-radius:4px}
.kt-meta{font:400 14px/1.4 Manrope,sans-serif;color:#4B5563}
#cart-drawer{background:#fff}
.kt-cart-row{display:flex;align-items:center;gap:10px;background:#fff;border:1px solid #E7E3D8;border-radius:8px;padding:10px}
.kt-cart-qty{width:36px;height:36px;border-radius:6px;background:#F6F3EA;color:#131313;font:700 18px/1 Manrope,sans-serif;display:flex;align-items:center;justify-content:center}
.kt-cart-qty:hover{background:#131313;color:#fff}
.kt-size{min-width:120px;padding:10px 12px;border:1px solid #9CA3AF;border-radius:6px;background:#fff;text-align:left;font:700 15px/1.3 Manrope,sans-serif;color:#131313;cursor:pointer}
.kt-size span{display:block;font-weight:400;font-size:14px;color:#4B5563}
.kt-size:hover{border-color:#131313}
.kt-size.selected{border:2px solid #131313;background:#F6F3EA;padding:9px 11px}
.kt-size-msg{margin:10px 0 6px;font:700 15px/1.3 Manrope,sans-serif;color:#B42318}
.kt-size-msg[hidden]{display:none}
.kt-need-size .kt-pack,.kt-need-size .pdp-ps-btn,.kt-need-size .pack-btn{border:2px solid #B42318!important;animation:ktShake .35s}
@keyframes ktShake{0%,100%{transform:none}25%{transform:translateX(-4px)}75%{transform:translateX(4px)}}
@media (prefers-reduced-motion:reduce){.kt-need-size .kt-pack,.kt-need-size .pdp-ps-btn,.kt-need-size .pack-btn{animation:none}}`;
    document.head.appendChild(st);
})();

// The order list drawer, built here for every page (the homepage and the
// product pages used to keep separate hand-written copies).
function ensureCartShell() {
    const drawer = document.getElementById('cart-drawer');
    if (!drawer || drawer.dataset.ktShell) return;
    drawer.dataset.ktShell = '1';
    drawer.setAttribute('role', 'dialog'); drawer.setAttribute('aria-modal', 'true'); drawer.setAttribute('aria-label', 'Your order');
    drawer.innerHTML = `
    <div class="flex items-center justify-between px-4 py-3 bg-brand-dark text-white flex-shrink-0">
        <div class="flex items-center gap-3"><i class="fas fa-cart-shopping text-brand-gold"></i><span class="kt-h" style="font-size:22px;color:#fff">Your order</span></div>
        <button type="button" onclick="closeCart()" aria-label="Close order list" class="w-10 h-10 flex items-center justify-center text-2xl text-white">&times;</button>
    </div>
    <div id="cart-empty-state" class="flex-1 flex flex-col items-center justify-center p-8 text-center">
        <div class="w-16 h-16 rounded-full bg-[#F6F3EA] flex items-center justify-center text-2xl text-brand-dark"><i class="fas fa-cart-shopping"></i></div>
        <p class="kt-h mt-4" style="font-size:24px">Your order is empty</p>
        <p class="kt-meta mt-1">Browse products and tap <strong class="text-brand-dark">Add</strong> to build your order.</p>
        <button type="button" onclick="closeCart(); var s=document.getElementById('products'); if(s) s.scrollIntoView({behavior:'smooth'}); else location.href='/#products';" class="kt-btn kt-btn-dark mt-5">Browse products</button>
    </div>
    <div id="cart-filled" class="hidden flex-1 flex flex-col overflow-hidden">
        <div class="relative flex-1 overflow-hidden">
            <div id="cart-items-list" class="h-full overflow-y-scroll px-4 py-3 space-y-2"></div>
            <div id="cart-scroll-fade" class="pointer-events-none absolute bottom-0 left-0 right-0 h-10 transition-opacity duration-200" style="background:linear-gradient(to top,#fff 20%,transparent)"></div>
        </div>
        <div class="px-4 pb-5 pt-3 flex-shrink-0 bg-white border-t border-[#E7E3D8] space-y-1">
            <button type="button" onclick="openCheckout()" class="kt-btn kt-btn-dark kt-btn-block">Review order &amp; checkout <i class="fas fa-arrow-right text-sm"></i></button>
            <button type="button" onclick="clearCart()" class="w-full py-2 text-sm text-[#4B5563] hover:text-[#B42318] underline underline-offset-4">Clear all items</button>
        </div>
    </div>`;
    if (!document.getElementById('cart-toast')) {
        const t = document.createElement('div'); t.id = 'cart-toast';
        t.className = 'hidden fixed bottom-28 left-1/2 -translate-x-1/2 z-[300] bg-brand-dark text-white text-sm font-bold px-4 py-3 rounded-md shadow-xl pointer-events-none max-w-xs text-center';
        document.body.appendChild(t);
    }
}

function openCart() {
    ensureCartShell();
    document.getElementById('cart-overlay').classList.remove('hidden');
    document.getElementById('cart-drawer').classList.add('open');
    renderCart();
    const list = document.getElementById('cart-items-list');
    if (list && !list._scrollBound) {
        list.addEventListener('scroll', updateCartScrollFade);
        list._scrollBound = true;
    }
    if (typeof trapFocus === 'function') trapFocus(document.getElementById('cart-drawer'));
}
function closeCart() {
    if (typeof releaseFocusTrap === 'function') releaseFocusTrap();
    document.getElementById('cart-overlay').classList.add('hidden');
    document.getElementById('cart-drawer').classList.remove('open');
}
// A product with several sizes needs one chosen before it can be added. Rather
// than a small toast in a corner (easy to miss behind the floating buttons),
// the size buttons themselves turn red with "Choose a size first" above them,
// and the screen scrolls to them. Works on a homepage card (pass the card),
// the product popup and the product pages.
function ktAskForSize(scope) {
    const popup = document.querySelector('#product-detail-page:not(.is-closed)');
    const root = scope || popup || document;
    const btn = root.querySelector(scope ? '.kt-pack' : popup ? '.pdp-ps-btn' : '.pack-btn, .pdp-ps-btn');
    if (!btn || !btn.offsetParent) return false;
    const group = btn.parentElement;
    group.classList.remove('kt-need-size'); void group.offsetWidth; // restart the shake
    group.classList.add('kt-need-size');
    let msg = group.previousElementSibling;
    if (!msg || !msg.classList.contains('kt-size-msg')) {
        msg = document.createElement('p'); msg.className = 'kt-size-msg'; msg.setAttribute('role', 'alert');
        msg.textContent = 'Choose a size first';
        group.parentElement.insertBefore(msg, group);
    }
    msg.hidden = false;
    group.scrollIntoView({ behavior: 'smooth', block: 'center' });
    setTimeout(() => btn.focus({ preventScroll: true }), 300);
    const clear = () => { group.classList.remove('kt-need-size'); msg.hidden = true; group.removeEventListener('click', clear); };
    group.addEventListener('click', clear);
    return true;
}
window.ktAskForSize = ktAskForSize;
window.addToCart = function(name, packSize) {
    const p = findProduct(name);
    if (!p || p.inStock === false) return;
    if (p.packSizes && p.packSizes.length > 1 && !packSize) {
        if (ktAskForSize()) return;
        if (typeof closeCategoryModal === 'function') closeCategoryModal();
        if (typeof openProductDetailPage === 'function') { openProductDetailPage(p); return; }
        return;
    }
    const ps  = packSize || (p.packSizes && p.packSizes.length === 1 ? p.packSizes[0] : null);
    const key = name + (ps ? '‖' + ps.size : '');
    const minQty = ktPackMin(p, ps);
    const existing = cart.find(x => x.key === key);
    if (existing) { existing.qty++; } else {
        cart.push({ key, name: p.name, category: p.category, packSize: ps, priceDisplay: ps ? ps.price : (p.priceDisplay || ''), image: p.images[0] || '', minQty, qty: minQty });
    }
    if (typeof gtag !== 'undefined') {
        gtag('event', 'add_to_cart', {
            item_name: p.name,
            item_category: p.category,
            value: parsePrice(ps ? ps.price : p.priceDisplay) || undefined,
            currency: 'PKR'
        });
    }
    saveCartToStorage();
    updateCartBadge();
    openCart();
};
window.removeFromCart = function(idx) {
    const row = document.querySelectorAll('#cart-items-list .kt-cart-row')[idx];
    if (row && row.dataset.leaving) return;              // already on its way out
    const done = () => {
        cart.splice(idx, 1);
        saveCartToStorage();
        updateCartBadge();
        renderCart();
        if (typeof window.ktUpdateOrderBar === 'function') window.ktUpdateOrderBar();
    };
    if (!row || ktReduceMotion()) { done(); return; }
    // Delete collapse: shrink the row to nothing, then remove it.
    row.dataset.leaving = '1';
    row.style.height = row.offsetHeight + 'px';
    void row.offsetHeight;
    row.classList.add('kt-collapse');
    Object.assign(row.style, { height: '0px', paddingTop: '0px', paddingBottom: '0px', marginTop: '0px', marginBottom: '0px', borderWidth: '0px' });
    setTimeout(done, 230);
};
window.updateCartQty = function(idx, qty) {
    const item = cart[idx];
    if (!item) return;
    const min = item.minQty || 1;
    if (qty < 1 && min === 1) { window.removeFromCart(idx); return; }
    if (qty < min) {
        item.qty = min;
        showCartToast('Minimum order: ' + min + ' units for this item');
    } else {
        item.qty = qty;
    }
    saveCartToStorage();
    updateCartBadge();
    renderCart();
};
// ── Motion (Dec 2026) ────────────────────────────────────────────────
// Five named micro-interactions, plain CSS plus a few lines, no library:
//   skeleton handoff  (grey card outlines while products load, then cards fade in)
//   checkmark draw    (a tick draws itself on "Add" after adding)
//   number odometer   (order-bar counts roll to the new number)
//   toast stack       ("Added to your order" messages stack, newest at the bottom)
//   delete collapse   (a removed cart row shrinks away instead of jumping)
// Each is short and turns off for people whose phone is set to reduce motion.
const ktReduceMotion = () => !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
(function ktMotionStyles() {
    if (document.getElementById('kt-motion-style')) return;
    const s = document.createElement('style'); s.id = 'kt-motion-style';
    s.textContent = `
.kt-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.kt-skel{background:#fff;border:1px solid #E7E3D8;border-radius:8px;overflow:hidden;padding-bottom:4px}
.kt-skel i{display:block;border-radius:4px;margin:10px 12px;background:linear-gradient(90deg,#EFECE4 0,#F8F6F0 40%,#EFECE4 80%);background-size:200% 100%;animation:ktShim 1.2s linear infinite}
.kt-skel .im{height:190px;margin:0;border-radius:0}
.kt-skel .l1{height:14px;width:80%}.kt-skel .l2{height:12px;width:45%}.kt-skel .l3{height:36px}
@keyframes ktShim{to{background-position:-200% 0}}
@media(max-width:767px){.kt-skel .im{height:145px}}
#kt-home-catalogue.kt-fresh .kt-card{animation:ktIn .28s ease-out both}
@keyframes ktIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.kt-add.kt-added{display:inline-flex;align-items:center;justify-content:center;gap:5px;white-space:nowrap}
.kt-check{flex:none;width:15px;height:15px;vertical-align:-3px;fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:24;stroke-dashoffset:24;animation:ktDraw .32s .05s ease-out forwards}
@keyframes ktDraw{to{stroke-dashoffset:0}}
.kt-roll{display:inline-flex;flex-direction:column;height:1.3em;line-height:1.3em;overflow:hidden;vertical-align:bottom}
.kt-roll>span{display:block;white-space:nowrap;animation:ktRollUp .26s ease-out forwards}
.kt-roll.down>span{animation-name:ktRollDown}
@keyframes ktRollUp{from{transform:translateY(0)}to{transform:translateY(-100%)}}
@keyframes ktRollDown{from{transform:translateY(-100%)}to{transform:translateY(0)}}
#kt-toasts{position:fixed;left:50%;transform:translateX(-50%);bottom:132px;z-index:300;display:flex;flex-direction:column;align-items:center;gap:6px;width:320px;max-width:calc(100% - 32px);pointer-events:none}
#kt-toasts .kt-toast{position:static;left:auto;right:auto;bottom:auto;margin:0;width:100%}
@media(max-width:767px){#kt-toasts{bottom:120px}}
.kt-cart-row.kt-collapse{overflow:hidden;opacity:0;transition:height .22s ease,padding .22s ease,margin .22s ease,opacity .16s ease}
#kt-category-strip{position:relative;z-index:0}
#kt-category-strip .kt-cat{position:relative;background:transparent!important;border-color:#131313}
#kt-category-strip .kt-cat::before{content:'';position:absolute;inset:-1px;border-radius:999px;background:#131313;z-index:-1}
#kt-category-strip .kt-cat>span{position:relative;z-index:2}
#kt-category-strip .kt-cat.active{border-color:#FFF200}
.kt-glide{position:absolute;left:0;top:0;z-index:1;border-radius:999px;background:#FFF200;pointer-events:none;opacity:0;transition:transform .26s cubic-bezier(.3,.7,.2,1),width .26s cubic-bezier(.3,.7,.2,1)}
.kt-glide.kt-glide-now{transition:none}
.kt-check-lg{width:34px;height:34px;margin:0;stroke-width:2.6}
@media (prefers-reduced-motion: reduce){.kt-glide{transition:none}.kt-skel i,.kt-check,.kt-roll>span,#kt-home-catalogue.kt-fresh .kt-card{animation:none!important}.kt-check{stroke-dashoffset:0}.kt-cart-row.kt-collapse{transition:none}}`;
    (document.head || document.documentElement).appendChild(s);
})();
// Tap pill glide: one highlight pill slides to the chosen option.
function ktGlide(box, activeSel, instant) {
    const g = box && box.querySelector(':scope > .kt-glide');
    const a = box && box.querySelector(activeSel);
    if (!g) return;
    if (!a || !a.offsetWidth) { if (!a) g.style.opacity = '0'; return; }   // not laid out yet
    box.classList.add('kt-glide-ready');
    if (instant || ktReduceMotion()) g.classList.add('kt-glide-now');
    g.style.opacity = '1';
    g.style.width = a.offsetWidth + 'px';
    g.style.height = a.offsetHeight + 'px';
    g.style.transform = 'translate(' + a.offsetLeft + 'px,' + a.offsetTop + 'px)';
    box._ktGlidePos = { x: a.offsetLeft, y: a.offsetTop, w: a.offsetWidth, h: a.offsetHeight };
    if (instant || ktReduceMotion()) { void g.offsetWidth; g.classList.remove('kt-glide-now'); }
}
window.ktGlide = ktGlide;
// After a list of options is rebuilt, start the pill where it was, then glide.
function ktGlideFromLast(box, activeSel) {
    const g = box && box.querySelector(':scope > .kt-glide'), last = box && box._ktGlidePos;
    if (!g || !last || ktReduceMotion()) { ktGlide(box, activeSel, true); return; }
    g.classList.add('kt-glide-now');
    Object.assign(g.style, { opacity: '1', width: last.w + 'px', height: last.h + 'px', transform: 'translate(' + last.x + 'px,' + last.y + 'px)' });
    box.classList.add('kt-glide-ready');
    void g.offsetWidth;
    g.classList.remove('kt-glide-now');
    requestAnimationFrame(() => ktGlide(box, activeSel));
}
window.addEventListener('resize', () => { const s = document.getElementById('kt-category-strip'); if (s) ktGlide(s, '.kt-cat.active', true); });
function ktSkeleton(n) {
    const card = '<div class="kt-skel"><i class="im"></i><i class="l1"></i><i class="l2"></i><i class="l3"></i></div>';
    return '<div class="kt-grid" aria-hidden="true">' + card.repeat(n || 6) + '</div><span class="kt-sr" role="status">Loading products…</span>';
}
function ktCheckSvg() {
    return '<svg class="kt-check" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7"/></svg>';
}
// Number odometer: roll an element's text to a new value.
function ktRoll(el, text) {
    if (!el) return;
    const old = el.dataset.ktVal !== undefined ? el.dataset.ktVal : el.textContent;
    el.dataset.ktVal = text;
    if (old === text) { if (el.textContent !== text) el.textContent = text; return; }
    const shown = el.offsetParent !== null;
    if (ktReduceMotion() || !shown || !old) { el.textContent = text; return; }
    const up = (parseInt(text, 10) || 0) >= (parseInt(old, 10) || 0);
    const a = up ? old : text, b = up ? text : old;
    el.innerHTML = '<span class="kt-roll' + (up ? '' : ' down') + '"><span>' + ktEsc(a) + '</span><span>' + ktEsc(b) + '</span></span>';
    clearTimeout(el._ktRoll);
    el._ktRoll = setTimeout(() => { if (el.dataset.ktVal === text) el.textContent = text; }, 300);
}
// Toast stack: each message is its own toast; at most three on screen.
function ktToast(text) {
    let box = document.getElementById('kt-toasts');
    if (!box) { box = document.createElement('div'); box.id = 'kt-toasts'; box.setAttribute('role', 'status'); box.setAttribute('aria-live', 'polite'); document.body.appendChild(box); }
    const t = document.createElement('div'); t.className = 'kt-toast'; t.textContent = text;
    box.appendChild(t);
    while (box.children.length > 3) box.removeChild(box.firstChild);
    requestAnimationFrame(() => t.classList.add('show'));
    setTimeout(() => { t.classList.remove('show'); setTimeout(() => t.remove(), 220); }, 1800);
}
// Minimum order per pack size (Dec 2026): a pack size may carry its own minQty
// (e.g. 1 Litre: 6 bottles, 5 Litre: 2 cans); otherwise the product's minQty.
function ktPackMin(p, ps) {
    const m = ps && parseInt(ps.minQty, 10);
    return Math.max(1, m || Number(p && p.minQty) || 1);
}
// "Minimum 6 units" or, when sizes differ, "Minimum: 1 Litre 6 · 5 Litre 2".
function ktMoqText(p) {
    const packs = (p && Array.isArray(p.packSizes)) ? p.packSizes.filter(x => x && x.size) : [];
    if (packs.some(x => parseInt(x.minQty, 10) > 1)) {
        const parts = packs.map(x => x.size + ' ' + ktPackMin(p, x)).filter((t, i) => ktPackMin(p, packs[i]) > 1);
        return parts.length ? 'Minimum: ' + parts.join(' · ') : '';
    }
    const m = Math.max(1, Number(p && p.minQty) || 1);
    return m > 1 ? 'Minimum ' + m + ' units' : '';
}
window.ktPackMin = ktPackMin; window.ktMoqText = ktMoqText;
function showCartToast(text) {
    const toast = document.getElementById('cart-toast');
    if (!toast) return;
    toast.textContent = text;
    toast.classList.remove('hidden');
    clearTimeout(toast._t);
    toast._t = setTimeout(() => toast.classList.add('hidden'), 2200);
}
function updateCartBadge() {
    const total = cart.reduce((s, x) => s + x.qty, 0);
    const badge = document.getElementById('cart-badge');
    if (badge) {
        badge.textContent = total > 9 ? '9+' : String(total);
        total > 0 ? badge.classList.remove('hidden') : badge.classList.add('hidden');
    }
}
function updateCartScrollFade() {
    const list = document.getElementById('cart-items-list');
    const fade = document.getElementById('cart-scroll-fade');
    if (!list || !fade) return;
    const canScroll = list.scrollHeight > list.clientHeight + 4;
    const atBottom  = list.scrollHeight - list.scrollTop <= list.clientHeight + 8;
    fade.style.opacity = (canScroll && !atBottom) ? '1' : '0';
}
function renderCart() {
    ensureCartShell();
    const filled = document.getElementById('cart-filled');
    const empty  = document.getElementById('cart-empty-state');
    const list   = document.getElementById('cart-items-list');
    if (cart.length === 0) { filled.classList.add('hidden'); empty.classList.remove('hidden'); return; }
    empty.classList.add('hidden');
    filled.classList.remove('hidden');
    let totalAmt = 0, allPriced = cart.length > 0;
    list.innerHTML = cart.map((item, idx) => {
        const unitPrice = parsePrice(item.priceDisplay);
        if (unitPrice !== null) totalAmt += unitPrice * item.qty;
        else allPriced = false;
        return `<div class="kt-cart-row">
            ${item.image ? `<img src="${cldOptimize(item.image,150)}" alt="" class="w-14 h-14 object-contain bg-white rounded-md border border-[#E7E3D8] flex-shrink-0">` : '<div class="w-14 h-14 rounded-md bg-[#F6F3EA] flex-shrink-0 flex items-center justify-center"><i class="fas fa-box-open text-[#4B5563]"></i></div>'}
            <div class="flex-1 min-w-0">
                <div class="font-bold text-brand-dark text-sm leading-snug line-clamp-2">${ktEsc(stripEmoji(item.name))}</div>
                <div class="kt-meta">${item.packSize ? ktEsc(item.packSize.size) : ktEsc(catTitle(item.category))}</div>
                ${item.priceDisplay ? '<div class="text-sm font-bold text-brand-dark">' + ktEsc(item.priceDisplay) + (item.qty > 1 ? ' × ' + item.qty : '') + '</div>' : ''}
                ${(item.minQty || 1) > 1 ? '<div class="kt-meta">Minimum ' + item.minQty + ' units</div>' : ''}
            </div>
            <div class="flex flex-col items-end gap-1.5 flex-shrink-0">
                <div class="flex items-center gap-1">
                    <button type="button" aria-label="One less" onclick="window.updateCartQty(${idx},${item.qty-1})" class="kt-cart-qty">−</button>
                    <span class="w-7 text-center text-sm font-bold">${item.qty}</span>
                    <button type="button" aria-label="One more" onclick="window.updateCartQty(${idx},${item.qty+1})" class="kt-cart-qty">+</button>
                </div>
                <button type="button" aria-label="Remove ${ktEsc(stripEmoji(item.name))}" onclick="window.removeFromCart(${idx})" class="text-sm text-[#4B5563] hover:text-[#B42318] underline underline-offset-4">Remove</button>
            </div>
        </div>`;
    }).join('') + (cart.length > 0 ? `<div class="flex justify-between items-center border-t border-dashed border-[#E7E3D8] pt-3 mt-1 px-1">
            <span class="text-sm font-bold text-brand-dark">Estimated total</span>
            <span class="text-brand-maroon" style="font-family:Archivo,sans-serif;font-stretch:78%;font-weight:800;font-size:18px;line-height:1">${totalAmt > 0 ? (allPriced ? formatPKR(totalAmt) : '~ ' + formatPKR(totalAmt) + '+') : '—'}</span>
        </div>` : '');
    setTimeout(updateCartScrollFade, 0);
}
function clearCart() {
    if (!cart.length) return;
    cart = [];
    saveCartToStorage();
    updateCartBadge();
    renderCart();
}
// ── Checkout ─────────────────────────────────────────────────────────
// One screen for the homepage and every product page: built here, so the
// two never drift. Order first, then delivery details (labelled, 16px so
// phones don't zoom, phone checked, optional map location, remembered on
// this phone), terms folded away. Sending opens WhatsApp with the order and
// shows a confirmation with "Open WhatsApp again", so a blocked pop-up never
// loses the order.
const KT_DETAILS_KEY = 'kt_customer_details_v1';
// The Urdu face (Mehr Nastaliq, ~43 KB, assets/fonts/README.md), declared only
// when an Urdu line is about to show (video section, checkout), so it never
// competes with the first screen. Shared by the homepage and product pages.
window.ktLoadUrduFont = function () {
    if (document.getElementById('nastaliq-font')) return;
    const style = document.createElement('style');
    style.id = 'nastaliq-font';
    style.textContent = "@font-face{font-family:'KT Nastaliq';src:url('/assets/fonts/mehr-nastaliq-web-urdu.woff2') format('woff2');font-display:swap;unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF,U+200C-200F,U+2026;}";
    document.head.appendChild(style);
};
let _ktLocation = null; // { lat, lng, acc }
const ktEsc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function ktLoadDetails() { try { return JSON.parse(localStorage.getItem(KT_DETAILS_KEY) || 'null') || {}; } catch (e) { return {}; } }
function ktSaveDetails(d) { try { if (d) localStorage.setItem(KT_DETAILS_KEY, JSON.stringify(d)); else localStorage.removeItem(KT_DETAILS_KEY); } catch (e) {} }
// Pakistani numbers as people type them: 0300 1234567, 0300-1234567,
// +92 300 1234567, 923001234567, or a landline with its area code.
function ktPhoneOk(v) { const d = String(v || '').replace(/[^\d]/g, ''); return /^(0\d{9,10}|92\d{9,10})$/.test(d); }
function ktTotals() {
    let total = 0, allPriced = true, units = 0;
    cart.forEach(x => { const up = parsePrice(x.priceDisplay); units += x.qty; if (up !== null) total += up * x.qty; else allPriced = false; });
    return { total, allPriced, units };
}
function ktField(id, label, input, hint) {
    return `<div class="kt-co-field" data-for="${id}">
        <label for="${id}" class="block text-sm font-bold text-brand-dark mb-1">${label}</label>
        ${input}
        ${hint ? `<p class="text-xs text-gray-600 mt-1">${hint}</p>` : ''}
        <p class="kt-co-err hidden text-sm text-[#B42318] mt-1" role="alert"></p>
    </div>`;
}
function ktCheckoutStyles() {
    if (document.getElementById('kt-co-style')) return;
    const st = document.createElement('style'); st.id = 'kt-co-style';
    st.textContent = `.kt-co-input{display:block;width:100%;border:1px solid #9ca3af;border-radius:6px;background:#fff;padding:12px;font:400 16px/1.35 Manrope,sans-serif;color:#131313}
.kt-co-input:focus{outline:none;border-color:#131313;box-shadow:0 0 0 3px rgba(255,242,0,.7)}
.kt-co-field.has-error .kt-co-input{border-color:#B42318;border-width:2px}
.kt-co-card{background:#fff;border:1px solid #E7E3D8;border-radius:10px}
.kt-co-h{font-family:Archivo,sans-serif;font-stretch:78%;font-weight:800;font-size:22px;line-height:1.1;color:#131313}
.kt-co-terms summary{cursor:pointer;list-style:none;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:14px 16px;font:700 14px Manrope,sans-serif;color:#131313}
.kt-co-terms summary::-webkit-details-marker{display:none}
.kt-co-terms summary::after{content:'+';font-size:20px;line-height:1}
.kt-co-terms[open] summary::after{content:'\\2212'}
.kt-co-loc{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:48px;border:1px dashed #131313;border-radius:6px;background:#fff;font:700 15px Manrope,sans-serif;color:#131313;cursor:pointer}
.kt-co-loc.done{border-style:solid;background:#F6F3EA}
.kt-ur{font-family:'KT Nastaliq','Noto Nastaliq Urdu',serif;font-weight:400}`;
    document.head.appendChild(st);
}
function ktOrderRows() {
    return cart.map(item => {
        const up = parsePrice(item.priceDisplay);
        return `<div class="flex justify-between items-start gap-3 px-4 py-3 border-b border-[#E7E3D8]">
            <div class="min-w-0">
                <div class="text-sm font-bold text-brand-dark leading-snug">${ktEsc(stripEmoji(item.name))}${item.packSize ? ' <span class="text-gray-600 font-normal">(' + ktEsc(item.packSize.size) + ')</span>' : ''}</div>
                <div class="text-sm text-gray-600 mt-0.5">${item.qty} × ${ktEsc(item.priceDisplay || 'price on confirmation')}</div>
            </div>
            <div class="text-sm font-bold text-brand-dark whitespace-nowrap">${up !== null ? formatPKR(up * item.qty) : '—'}</div>
        </div>`;
    }).join('');
}
function openCheckout() {
    if (!cart.length) return;
    ktCheckoutStyles();
    if (typeof window.ktLoadUrduFont === 'function') window.ktLoadUrduFont();
    const screen = document.getElementById('checkout-screen');
    const d = ktLoadDetails();
    const { total, allPriced, units } = ktTotals();
    const minVal = (typeof shopSettings !== 'undefined' && shopSettings.minOrderValue) || 0;
    const totalTxt = total > 0 ? formatPKR(total) + (allPriced ? '' : '+') : '—';
    const belowMin = minVal > 0 && total > 0 && total < minVal;
    _ktLocation = d.location || null;
    const cities = ['Karachi','Hyderabad','Lahore','Islamabad','Rawalpindi','Faisalabad','Multan','Peshawar','Quetta','Sukkur','Larkana','Nawabshah','Mirpur Khas','Thatta','Badin','Sanghar','Tando Adam','Gujranwala','Sialkot','Bahawalpur'];
    screen.innerHTML = `
    <div class="flex items-center gap-3 px-4 py-3 bg-brand-dark text-white flex-shrink-0">
        <button type="button" onclick="closeCheckout()" class="w-10 h-10 flex items-center justify-center text-white" aria-label="Back to order list"><i class="fas fa-arrow-left"></i></button>
        <span class="font-bold text-base">Checkout</span>
        <button type="button" onclick="closeCheckout(); closeCart();" class="ml-auto w-10 h-10 flex items-center justify-center text-2xl text-white" aria-label="Close checkout">&times;</button>
    </div>
    <div class="flex-1 overflow-y-auto" id="kt-co-body">
      <div class="max-w-lg mx-auto px-4 py-5 space-y-4">
        <section class="kt-co-card overflow-hidden" aria-labelledby="kt-co-order-h">
            <div class="flex items-center justify-between px-4 pt-4 pb-2">
                <h2 id="kt-co-order-h" class="kt-co-h">1. Your order</h2>
                <button type="button" onclick="closeCheckout()" class="text-sm font-bold underline underline-offset-4 text-brand-dark">Edit</button>
            </div>
            ${ktOrderRows()}
            <div class="flex justify-between items-center px-4 py-3 bg-[#F6F3EA]">
                <span class="text-sm font-bold text-brand-dark">${allPriced ? 'Total' : 'Approx. total'} · ${units} unit${units !== 1 ? 's' : ''}</span>
                <span class="kt-co-h">${totalTxt}</span>
            </div>
            ${minVal > 0 ? `<p class="px-4 py-3 text-sm ${belowMin ? 'font-bold text-[#B42318]' : 'text-gray-700'}">${belowMin ? 'Below the minimum for delivery (' + formatPKR(minVal) + '). You can still send it and we will confirm on WhatsApp.' : 'Minimum order for delivery: ' + formatPKR(minVal)}</p>` : ''}
        </section>

        <section class="kt-co-card px-4 py-4 space-y-4" aria-labelledby="kt-co-details-h">
            <div>
                <h2 id="kt-co-details-h" class="kt-co-h">2. Delivery details</h2>
                ${d.name ? '<p class="text-sm text-gray-700 mt-1">Welcome back. Your saved details are filled in; check them before sending.</p>' : ''}
                <p class="kt-ur mt-1 text-right" lang="ur" dir="rtl" style="font-size:19px;line-height:1.9;color:#302E29">اپنا نام، فون نمبر اور پتہ لکھیں</p>
            </div>
            ${ktField('cart-customer-name', 'Your name', `<input id="cart-customer-name" class="kt-co-input" type="text" autocomplete="name" autocapitalize="words" enterkeyhint="next" value="${ktEsc(d.name || '')}">`)}
            ${ktField('cart-customer-phone', 'Mobile number', `<input id="cart-customer-phone" class="kt-co-input" type="tel" inputmode="tel" autocomplete="tel" placeholder="0300 1234567" enterkeyhint="next" value="${ktEsc(d.phone || '')}">`, 'We will confirm your order on this number.')}
            ${ktField('cart-customer-city', 'City / area', `<input id="cart-customer-city" class="kt-co-input" type="text" list="kt-co-cities" autocomplete="address-level2" placeholder="e.g. Karachi, Malir" enterkeyhint="next" value="${ktEsc(d.city || '')}"><datalist id="kt-co-cities">${cities.map(c => `<option value="${c}">`).join('')}</datalist>`)}
            ${ktField('cart-customer-address', 'Full address', `<textarea id="cart-customer-address" class="kt-co-input" rows="2" autocomplete="street-address" placeholder="Shop / house no., street, area, nearest landmark">${ktEsc(d.address || '')}</textarea>`)}
            <div>
                <button type="button" id="kt-co-loc" class="kt-co-loc" onclick="ktShareLocation()"></button>
                <p id="kt-co-loc-msg" class="text-xs text-gray-600 mt-1">Optional. Helps the rider find you; adds a Google Maps link to your order.</p>
            </div>
            <label class="flex items-center gap-3 text-sm text-brand-dark cursor-pointer select-none">
                <input type="checkbox" id="kt-co-remember" class="w-5 h-5 accent-black" checked>
                Remember my details on this phone
            </label>
        </section>

        <section class="space-y-2" aria-label="Terms">
            <details class="kt-co-terms kt-co-card">
                <summary>Order &amp; delivery terms</summary>
                <ul class="px-4 pb-4 text-sm text-gray-700 space-y-1 leading-relaxed">
                    ${minVal > 0 ? `<li>• Minimum order value for delivery: <strong class="text-brand-dark">${formatPKR(minVal)}</strong></li>` : ''}
                    <li>• Delivery charges depend on your area and vehicle, confirmed at time of order</li>
                    <li>• Orders are dispatched after payment confirmation</li>
                    <li>• Delivery time will be confirmed by our WhatsApp representative</li>
                    <li>• Cold chain items (vaccines) are only delivered within Karachi</li>
                </ul>
            </details>
            <details class="kt-co-terms kt-co-card">
                <summary>Returns &amp; exchange</summary>
                <div class="px-4 pb-4 text-sm text-gray-700 leading-relaxed space-y-1">
                    <p>• Unopened items may be returned within 7 days of delivery; delivery charges apply</p>
                    <p>• Opened items cannot be returned or exchanged</p>
                    <p>• Never returnable: vaccines, sprays, imported products, surgical items, items with less than 6 months to expiry, damaged or soiled packaging</p>
                    <a href="/policy.html" target="_blank" rel="noopener" class="inline-block mt-1 font-bold underline underline-offset-4 text-brand-dark">Full policy</a>
                </div>
            </details>
        </section>
      </div>
    </div>
    <div class="flex-shrink-0 bg-white border-t border-[#E7E3D8] px-4 py-3 shadow-[0_-4px_12px_rgba(0,0,0,0.06)]">
        <div class="max-w-lg mx-auto">
            <button type="button" onclick="checkoutViaWhatsApp()" class="w-full bg-green-700 hover:bg-green-800 text-white font-bold py-4 text-base rounded-md flex items-center justify-center gap-2 transition">
                <i class="fab fa-whatsapp text-xl"></i> Send order on WhatsApp · ${totalTxt}
            </button>
            <p class="text-xs text-gray-600 text-center mt-2">WhatsApp opens with your order written out. Press Send there.</p>
        </div>
    </div>`;
    ktRenderLocation();
    // Clear a field's error as soon as the customer fixes it.
    screen.querySelectorAll('.kt-co-input').forEach(inp => inp.addEventListener('input', () => ktSetError(inp.id, '')));
    screen.classList.remove('hidden');
    if (typeof gtag !== 'undefined') gtag('event', 'begin_checkout', { value: total, currency: 'PKR' });
    if (typeof trapFocus === 'function') trapFocus(screen);
}
function ktRenderLocation() {
    const b = document.getElementById('kt-co-loc'); if (!b) return;
    b.classList.toggle('done', !!_ktLocation);
    b.innerHTML = _ktLocation ? '<i class="fas fa-circle-check text-green-700"></i> Location added · tap to update' : '<i class="fas fa-location-crosshairs"></i> Share my location';
}
window.ktShareLocation = function () {
    const msg = document.getElementById('kt-co-loc-msg');
    if (!('geolocation' in navigator)) { if (msg) msg.textContent = 'This phone cannot share its location. Please write the nearest landmark in the address.'; return; }
    const b = document.getElementById('kt-co-loc'); if (b) b.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i> Finding your location…';
    navigator.geolocation.getCurrentPosition(pos => {
        _ktLocation = { lat: +pos.coords.latitude.toFixed(6), lng: +pos.coords.longitude.toFixed(6), acc: Math.round(pos.coords.accuracy || 0) };
        ktRenderLocation();
        if (msg) msg.textContent = 'A Google Maps link to this spot will be added to your order' + (_ktLocation.acc ? ' (accurate to about ' + _ktLocation.acc + ' m).' : '.');
    }, err => {
        ktRenderLocation();
        if (msg) msg.textContent = err && err.code === 1 ? 'Location permission was not given. That is fine: write the nearest landmark in the address.' : 'Could not get your location. Please write the nearest landmark in the address.';
    }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 });
};
function ktSetError(id, text) {
    const f = document.querySelector('.kt-co-field[data-for="' + id + '"]'); if (!f) return;
    const e = f.querySelector('.kt-co-err');
    f.classList.toggle('has-error', !!text);
    if (e) { e.textContent = text; e.classList.toggle('hidden', !text); }
    const inp = document.getElementById(id); if (inp) inp.setAttribute('aria-invalid', text ? 'true' : 'false');
}
function closeCheckout() {
    if (typeof releaseFocusTrap === 'function') releaseFocusTrap();
    document.getElementById('checkout-screen').classList.add('hidden');
}
function ktOrderMessage(name, phone, city, address) {
    const { total, allPriced, units } = ktTotals();
    const lines = cart.map((x, i) => {
        const up = parsePrice(x.priceDisplay);
        const packStr = x.packSize ? ' (' + x.packSize.size + ')' : '';
        let detail = '';
        if (x.priceDisplay) {
            if (x.qty > 1 && up !== null) detail = '\n   Qty: ' + x.qty + ' x ' + x.priceDisplay + ' = *' + formatPKR(up * x.qty) + '*';
            else if (x.qty > 1) detail = '\n   Qty: ' + x.qty + ' x ' + x.priceDisplay;
            else detail = '  — ' + x.priceDisplay;
        } else if (x.qty > 1) detail = '\n   Qty: ' + x.qty;
        return (i + 1) + '. ' + stripEmoji(x.name) + packStr + detail;
    }).join('\n');
    const SEP = '──────────';
    let msg = '🛒 *Order Request — Khyber Traders*\n' + SEP + '\n';
    msg += '👤 ' + name + '\n';
    msg += '📞 ' + phone + '\n';
    msg += '📍 ' + city + ', ' + address + '\n';
    if (_ktLocation) msg += '🗺️ Location: https://maps.google.com/?q=' + _ktLocation.lat + ',' + _ktLocation.lng + '\n';
    msg += SEP + '\n';
    msg += '*Items (' + units + ' unit' + (units !== 1 ? 's' : '') + '):*\n' + lines + '\n' + SEP + '\n';
    if (total > 0) msg += '💰 ' + (allPriced ? 'Total' : 'Approx. Total') + ': *' + formatPKR(total) + (allPriced ? '' : '+') + '*\n' + SEP + '\n';
    msg += 'Please confirm availability and payment details.';
    msg += '\n' + SEP + '\n';
    msg += '📋 *Order & Delivery Terms*\n';
    if (shopSettings.minOrderValue > 0) msg += '• Minimum order for delivery: *' + formatPKR(shopSettings.minOrderValue) + '*\n';
    msg += '• Delivery charges depend on area and vehicle\n';
    msg += '• Order will be dispatched after payment confirmation\n';
    msg += '• Delivery time will be confirmed by our WhatsApp representative\n';
    msg += '• Cold chain items (vaccines) are only delivered within Karachi';
    return { msg, units, total };
}
function checkoutViaWhatsApp() {
    if (!cart.length) return;
    const val = id => (document.getElementById(id) || {}).value ? document.getElementById(id).value.trim() : '';
    const name = val('cart-customer-name'), phone = val('cart-customer-phone'), city = val('cart-customer-city'), address = val('cart-customer-address');
    const errors = [];
    if (!name) errors.push(['cart-customer-name', 'Please write your name.']);
    if (!phone) errors.push(['cart-customer-phone', 'Please write your mobile number.']);
    else if (!ktPhoneOk(phone)) errors.push(['cart-customer-phone', 'This number looks incomplete. Write it like 0300 1234567.']);
    if (!city) errors.push(['cart-customer-city', 'Please write your city or area.']);
    if (!address) errors.push(['cart-customer-address', 'Please write the delivery address.']);
    ['cart-customer-name', 'cart-customer-phone', 'cart-customer-city', 'cart-customer-address'].forEach(id => ktSetError(id, ''));
    if (errors.length) {
        errors.forEach(([id, text]) => ktSetError(id, text));
        const first = document.getElementById(errors[0][0]);
        if (first) { first.scrollIntoView({ block: 'center', behavior: 'smooth' }); setTimeout(() => first.focus({ preventScroll: true }), 250); }
        return;
    }
    const remember = document.getElementById('kt-co-remember');
    ktSaveDetails(remember && remember.checked ? { name, phone, city, address, location: _ktLocation } : null);
    const { msg, units, total } = ktOrderMessage(name, phone, city, address);
    const url = 'https://wa.me/923352999006?text=' + encodeURIComponent(msg);
    window.open(url, '_blank');
    if (typeof gtag !== 'undefined') gtag('event', 'generate_lead', { method: 'whatsapp_cart', value: units });
    (typeof window.clearCart === 'function' ? window.clearCart : clearCart)();
    // Confirmation, with a way back to WhatsApp if it did not open.
    const body = document.getElementById('kt-co-body');
    const foot = body && body.nextElementSibling;
    if (foot) foot.remove();
    if (body) body.innerHTML = `<div class="max-w-lg mx-auto px-4 py-10 text-center">
        <div class="w-16 h-16 mx-auto rounded-full bg-[#FFF200] flex items-center justify-center text-brand-dark"><svg class="kt-check kt-check-lg" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7"/></svg></div>
        <h2 class="kt-co-h mt-5" style="font-size:30px">Your order is ready in WhatsApp</h2>
        <p class="text-base text-gray-700 mt-2">Press <strong>Send</strong> in WhatsApp to place it. We will confirm the delivery and payment there.</p>
        <p class="kt-ur mt-3" lang="ur" dir="rtl" style="font-size:20px;line-height:1.9;color:#302E29">واٹس ایپ میں بھیجیں کا بٹن دبا کر آرڈر بھیج دیں</p>
        <a href="${url}" target="_blank" rel="noopener" class="mt-6 w-full bg-green-700 hover:bg-green-800 text-white font-bold py-4 text-base rounded-md flex items-center justify-center gap-2"><i class="fab fa-whatsapp text-xl"></i> WhatsApp didn't open? Tap here</a>
        <button type="button" onclick="closeCheckout(); closeCart();" class="mt-3 w-full border border-brand-dark text-brand-dark font-bold py-4 text-base rounded-md">Done</button>
    </div>`;
}
window.inquireProduct = function(name, category, link) {
    const text = '❓ *Question about:* ' + name + '\n🔗 ' + link + '\n\nHi, I’d like to know more about this product before ordering.';
    window.open('https://wa.me/923352999006?text=' + encodeURIComponent(text), '_blank');
    if (typeof gtag !== 'undefined') gtag('event', 'generate_lead', { item_name: name, item_category: category });
};
window.checkoutProduct = function(name, packSize) {
    const p = findProduct(name);
    if (p && p.packSizes && p.packSizes.length > 1 && !packSize) { ktAskForSize(); return; }
    window.addToCart(name, packSize);
    if (cart.length) openCheckout();
};
window.shareProductNative = async (event, name) => {
    const p = findProduct(name);
    if (!p) return;
    const slug = getCleanSlug(name);
    const shareLink = `https://animalhealth.pk/s/${slug}.html`;
    const imgUrl = (p.images && p.images[0]) || '';
    // Strip WhatsApp's own markup characters from dynamic text so a stray
    // asterisk/underscore in a product name or description can't break the
    // bold formatting we apply ourselves below.
    const waSafe = s => (s || '').replace(/[*_~`]/g, '').trim();
    const cleanName = waSafe(name);
    let cleanDesc = waSafe((p.desc || '').replace(/<[^>]*>?/gm, ''));
    if (cleanDesc.length > 160) cleanDesc = cleanDesc.slice(0, 157).trimEnd() + '…';
    if (typeof gtag !== 'undefined') gtag('event', 'share', { method: 'whatsapp', content_type: 'product', content_id: name });
    const btn = event.currentTarget;
    const outOfStock = p.inStock === false;
    const minQty = Math.max(1, Number(p.minQty) || 1);
    const priceLine = (p.packSizes && p.packSizes.length)
        ? `\n💰 ${p.packSizes.map(ps => `${waSafe(ps.size)}: ${waSafe(ps.price)}`).join(', ')}`
        : p.priceDisplay ? `\n💰 ${waSafe(p.priceDisplay)}` : '';
    const stockLine = outOfStock ? `\n⚠️ *Currently out of stock*` : '';
    const moqText = ktMoqText(p);
    const moqLine = (!outOfStock && moqText) ? `\n📦 ${moqText.replace(/^Minimum/, 'Minimum order')}` : '';
    const descLine = cleanDesc ? `\n📝 ${cleanDesc}` : '';
    const ctaLine = outOfStock
        ? `📲 Ask us for the restock date:\n${shareLink}`
        : `🛒 Order now at wholesale rates:\n${shareLink}`;
    const caption = p.isResource
        ? `📄 *${name.replace('Useful Information - ', '')}*\nFree downloadable reference chart\n\n📥 ${shareLink}\n\n_Khyber Traders — Wholesale Veterinary Pharmacy, Karachi_`
        : `📦 *${cleanName}*\n📂 ${catTitle(p.category)}${stockLine}${priceLine}${moqLine}${descLine}\n\n${ctaLine}\n\n_Khyber Traders — Wholesale Veterinary Pharmacy, Karachi_`;
    btn.classList.add('btn-loading');
    try {
        if (imgUrl && navigator.canShare && navigator.share) {
            const tempImg = new Image();
            tempImg.crossOrigin = "anonymous";
            tempImg.src = imgUrl + (imgUrl.includes('?') ? '&' : '?') + 't=' + new Date().getTime();
            await new Promise((res, rej) => {
                tempImg.onload = res;
                tempImg.onerror = rej;
                setTimeout(rej, 4500);
            });
            const canvas = document.getElementById('share-canvas');
            canvas.width = tempImg.width;
            canvas.height = tempImg.height;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(tempImg, 0, 0);
            const blob = await new Promise(res => canvas.toBlob(res, 'image/jpeg', 0.8));
            const file = new File([blob], `${slug}.jpg`, { type: 'image/jpeg' });
            if (navigator.canShare({ files: [file] })) {
                await navigator.share({ files: [file], text: caption });
                btn.classList.remove('btn-loading');
                return;
            }
        }
        if (navigator.share) await navigator.share({ text: caption });
        else { await navigator.clipboard.writeText(caption); alert("Details copied!"); }
    } catch (e) {
        if (e && e.name === 'AbortError') { btn.classList.remove('btn-loading'); return; }
        window.open(`https://wa.me/?text=${encodeURIComponent(caption)}`, '_blank');
    }
    btn.classList.remove('btn-loading');
};

window.openCart = openCart;
window.closeCart = closeCart;
window.clearCart = clearCart;
window.openCheckout = openCheckout;
window.closeCheckout = closeCheckout;
window.checkoutViaWhatsApp = checkoutViaWhatsApp;

restoreCartFromStorage();
updateCartBadge();

/* Single homepage wholesale catalogue controller. */
(function initSingleHomepageCatalogue(){
  function isHome(){return !!document.getElementById('tiles-container') && !!document.getElementById('product-search');}
  if(!isHome()) return;
  const state={category:'All',query:'',qty:Object.create(null),installed:false,activeSection:'All',expanded:Object.create(null)};
  // Phones show 2 cards a row, desktops 4: four per category keeps the
  // homepage short; "Show all" (or a category pill or a search) opens the rest.
  const PREVIEW=4;
  // More sizes than this and the card shows the price range and one "Choose
  // size" button that opens the product screen, where every size is a big
  // button (drench guns: 8 size buttons made a very tall card; a dropdown is
  // too narrow for names like "400ml Syringe Type" in a phone's 2-column grid).
  const MANY_SIZES=3;
  const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const cat=p=>String(p.category||'Other').trim()||'Other';
  const products=()=>typeof allProducts!=='undefined'&&Array.isArray(allProducts)?allProducts.filter(p=>!p.isResource):[];
  const key=p=>p.name;
  const minQty=p=>Math.max(1,Number(p.minQty)||1);
  const totalUnits=()=>cart.reduce((n,x)=>n+(Number(x.qty)||0),0);
  const showToast=text=>ktToast(text);
  function installStyles(){if(document.getElementById('kt-single-catalogue-style'))return;const s=document.createElement('style');s.id='kt-single-catalogue-style';s.textContent=`
#category-modal{display:none!important}#search-results{display:none!important}#tiles-container.kt-source-hidden{display:none!important}
#kt-catalogue-wrap{max-width:1280px;margin:0 auto;padding:0 24px;text-align:left}#kt-catalogue-controls{padding-bottom:8px}#kt-category-nav{position:sticky;top:0;z-index:30;display:flex;align-items:center;gap:6px;background:#F6F3EA;padding:7px 0;border-bottom:1px solid #E7E3D8}#kt-category-strip{display:flex;gap:7px;overflow-x:auto;padding:4px 0 8px;scrollbar-width:none;scroll-behavior:smooth;flex:1;min-width:0}#kt-category-strip::-webkit-scrollbar{display:none}.kt-cat{flex:0 0 auto;border:1px solid #131313;background:#131313;color:#FFF200;border-radius:999px;padding:7px 13px;font:700 12px Manrope,sans-serif;cursor:pointer;transition:background-color .25s ease,color .25s ease,border-color .25s ease}.kt-cat:not(.active):hover{border-color:#FFF200}.kt-cat.active{background:#FFF200;color:#131313;border-color:#FFF200}.kt-cat-arrow{flex:0 0 34px;width:34px;height:34px;border:1px solid #d1d5db;background:#fff;color:#131313;border-radius:50%;display:flex;align-items:center;justify-content:center;cursor:pointer;font:700 16px/1 Manrope,sans-serif;transition:background .15s,border-color .15s,opacity .15s;touch-action:manipulation}.kt-cat-arrow:hover:not(:disabled){background:#F6F3EA;border-color:#9ca3af}.kt-cat-arrow:disabled{opacity:.28;cursor:default}.kt-cat-arrow[hidden]{display:none}@media(max-width:767px){#kt-category-nav{gap:5px}.kt-cat-arrow{flex-basis:32px;width:32px;height:32px}}
#kt-cold-chain-note{display:none;align-items:flex-start;gap:10px;margin:0 0 12px;padding:12px 16px;background:#fff;border:1px solid #d1d5db;border-left:4px solid #131313;color:#131313;font:400 14px/1.5 Manrope,sans-serif;border-radius:6px}#kt-cold-chain-note i{margin-top:3px}#kt-cold-chain-note.show{display:flex}#kt-home-catalogue{padding:8px 0 110px;text-align:left}.kt-cat-section:first-child .kt-cat-divider{margin-top:2px}.kt-cat-divider{display:flex;align-items:center;gap:10px;margin:28px 0 12px;font:800 22px/1.15 Archivo,Manrope,sans-serif;font-stretch:78%;color:#131313}.kt-cat-divider::before{content:'';width:5px;height:22px;background:#FFF200;flex:0 0 auto;border-radius:2px}.kt-cat-divider::after{content:'';flex:1;height:1px;background:#E7E3D8}.kt-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;align-items:start}.kt-card{background:#fff;border:1px solid #E7E3D8;border-radius:8px;overflow:hidden;display:flex;flex-direction:column;min-width:0}.kt-card:hover{border-color:#FFF200;box-shadow:0 7px 20px rgba(0,0,0,.08)}.kt-card-img{width:100%;height:190px;object-fit:contain;background:#fff;display:block;padding:10px}.kt-no-image{display:flex;align-items:center;justify-content:center;color:#4b5563;font:400 12px Manrope,sans-serif;background:#F6F3EA}.kt-card-body{padding:12px;display:flex;flex-direction:column}.kt-card-meta{display:flex;justify-content:flex-start;gap:8px;font:400 12px Manrope,sans-serif;color:#4b5563;margin-bottom:6px;white-space:nowrap}.kt-stock{color:#4b5563}.kt-stock.out{color:#B42318;font-weight:700}.kt-card h3{font:800 18px/1.15 Archivo,Manrope,sans-serif;font-stretch:78%;color:#131313;margin:0}.kt-card-name-link{color:inherit;text-decoration:none}.kt-card-name-link:hover{color:#131313;text-decoration:underline}.kt-brand{font:400 12px Manrope,sans-serif;color:#4b5563;margin-top:4px}.kt-desc{font:400 14px/1.4 Manrope,sans-serif;color:#4b5563;margin-top:6px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.kt-view-row{display:flex;gap:6px;margin-top:8px}.kt-view,.kt-share{flex:1;border:1px solid #d1d5db;background:#fff;color:#131313;border-radius:5px;padding:8px;font:700 12px Manrope,sans-serif;cursor:pointer}.kt-share{flex:0 0 38px;padding:0;display:flex;align-items:center;justify-content:center;font-size:14px}.kt-view:hover,.kt-share:hover{border-color:#131313;background:#F6F3EA}.kt-share-cat{border:1px solid #d1d5db;background:#fff;color:#131313;border-radius:5px;padding:5px 10px;font:700 12px Manrope,sans-serif;text-transform:uppercase;letter-spacing:.04em;cursor:pointer;white-space:nowrap;flex:0 0 auto}.kt-share-cat:hover{border-color:#131313;background:#F6F3EA}.kt-packs{display:flex;flex-wrap:wrap;gap:5px;margin-top:10px}.kt-pack{border:1px solid #d1d5db;background:#fff;border-radius:5px;padding:8px;font:700 12px/1.2 Manrope,sans-serif;color:#131313;cursor:pointer}.kt-pack:hover,.kt-pack.selected{border-color:#131313;background:#F6F3EA}.kt-pack span{display:block;color:#4b5563;font-size:12px;font-weight:400;margin-top:2px}.kt-choose{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;height:44px;margin-top:12px;border:0;border-radius:5px;background:#131313;color:#fff;font:700 14px Manrope,sans-serif;cursor:pointer}.kt-choose i{font-size:11px;color:#FFF200}.kt-choose:hover{background:#000}.kt-price{font:800 20px/1 Archivo,Manrope,sans-serif;font-stretch:78%;color:#131313;margin-top:10px}.kt-buy-row{display:flex;gap:7px;margin-top:12px}.kt-qty{display:flex;align-items:center;border:1px solid #d1d5db;border-radius:5px;overflow:hidden;height:38px}.kt-qty-btn{width:31px;height:100%;border:0;background:#F6F3EA;font-size:17px;font-weight:700;cursor:pointer}.kt-qty-value{min-width:31px;text-align:center;font:700 12px Manrope,sans-serif}.kt-add{flex:1;height:38px;border:0;border-radius:5px;background:#131313;color:#fff;font:700 12px Manrope,sans-serif;cursor:pointer}.kt-add:hover{background:#000}.kt-add:disabled{opacity:.45;cursor:not-allowed}.kt-download{display:flex;align-items:center;justify-content:center;width:100%;height:38px;margin-top:12px;border:0;border-radius:5px;background:#131313;color:#fff;font:700 12px Manrope,sans-serif;text-decoration:none;cursor:pointer}.kt-download:hover{background:#000}.kt-moq{font:400 12px Manrope,sans-serif;color:#131313;margin-top:6px}.kt-ask{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;height:38px;margin-top:12px;border:1px solid #131313;border-radius:5px;background:#fff;color:#131313;font:700 12px Manrope,sans-serif;text-decoration:none}.kt-ask i{color:#15803D;font-size:15px}.kt-ask:hover{background:#F6F3EA}.kt-more{display:block;margin:12px auto 0;border:1px solid #131313;background:#fff;color:#131313;border-radius:999px;padding:10px 18px;font:700 14px Manrope,sans-serif;cursor:pointer}.kt-more:hover{background:#FFF200;border-color:#FFF200}.kt-empty{padding:42px 20px;text-align:center;border:1px dashed #d1d5db;border-radius:8px;color:#4b5563;font:700 13px Manrope,sans-serif}.kt-loading{padding:60px 20px;text-align:center;color:#4b5563;font:700 13px Manrope,sans-serif}.kt-loading i{font-size:22px;color:#131313;display:block;margin-bottom:10px}
#kt-order-bar{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:80;width:min(680px,calc(100% - 24px));background:#131313;color:#fff;border:1px solid #333;border-radius:9px;box-shadow:0 12px 32px rgba(0,0,0,.24);display:none;align-items:center;justify-content:space-between;gap:14px;padding:11px 13px}#kt-order-bar.show{display:flex}.kt-review{border:0;border-radius:5px;background:#fff200;color:#131313;font:700 12px Manrope,sans-serif;padding:10px 15px;cursor:pointer;white-space:nowrap}.kt-added{background:#FFF200!important;color:#131313!important}.kt-toast{position:fixed;left:50%;right:auto;bottom:132px;z-index:300;margin-left:-160px;width:320px;text-align:center;background:#131313;color:#fff;padding:10px 14px;border-radius:6px;font:700 12px Manrope,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.2);opacity:0;transform:translateY(8px);pointer-events:none;transition:.18s}.kt-toast.show{opacity:1;transform:translateY(0)}
@media(max-width:1023px){.kt-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:767px){#kt-catalogue-wrap{padding:0}#kt-catalogue-controls{padding-bottom:6px}#kt-home-catalogue{padding:6px 0 105px}.kt-cat-divider{margin:22px 0 10px;font-size:20px}.kt-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.kt-card-img{height:145px;padding:7px}.kt-card-body{padding:9px}.kt-card h3{font-size:16px}.kt-desc{display:none}.kt-view{font-size:12px;padding:8px 6px}.kt-share{flex-basis:36px}.kt-share-cat{font-size:12px;padding:4px 8px}.kt-pack{padding:6px 8px;font-size:12px}.kt-buy-row{gap:5px}.kt-qty-btn{width:27px}.kt-qty-value{min-width:26px}.kt-add{font-size:0}.kt-add::after{content:'Add';font-size:12px}.kt-add.kt-added::after{content:'Added'}#kt-order-bar{bottom:9px}.kt-toast{bottom:120px}}
`;document.head.appendChild(s);}
  function ensureControls(){const search=document.getElementById('product-search');if(!search)return;if(!search.dataset.ktBound){search.dataset.ktBound='1';search.removeAttribute('oninput');search.setAttribute('aria-label','Search wholesale products');search.addEventListener('input',()=>{state.query=search.value.trim().toLowerCase();render();});}const source=document.getElementById('tiles-container');if(!document.getElementById('kt-catalogue-wrap')){const wrap=document.createElement('div');wrap.id='kt-catalogue-wrap';wrap.innerHTML='<div id="kt-catalogue-controls"><div style="display:flex;align-items:center;justify-content:space-between;gap:8px"><span style="font:700 12px Manrope,sans-serif;text-transform:uppercase;letter-spacing:.12em;color:#4b5563;padding:2px 0 3px">Browse categories</span><button type="button" id="kt-share-category" class="kt-share-cat" hidden>Share category</button></div></div><div id="kt-category-nav"><button type="button" class="kt-cat-arrow" id="kt-cat-prev" aria-label="Previous categories">‹</button><div id="kt-category-strip" role="tablist" aria-label="Product categories"></div><button type="button" class="kt-cat-arrow" id="kt-cat-next" aria-label="Next categories">›</button></div><div id="kt-cold-chain-note"><i class="fas fa-snowflake" aria-hidden="true"></i><span>Cold Chain Items — not delivered outside Karachi due to cold storage maintenance requirements.</span></div><div id="kt-home-catalogue" aria-label="Wholesale product catalogue"></div>';search.closest('.mb-4')?.insertAdjacentElement('afterend',wrap);}if(source)source.classList.add('kt-source-hidden');const oldHeading=document.querySelector('#products h2');if(oldHeading)oldHeading.textContent='Wholesale Catalogue';const oldEyebrow=oldHeading?.previousElementSibling;if(oldEyebrow)oldEyebrow.textContent='Products';if(!document.getElementById('kt-order-bar')){const bar=document.createElement('div');bar.id='kt-order-bar';bar.innerHTML='<div><strong id="kt-order-products">0 products</strong><span> · </span><span id="kt-order-units">0 units</span></div><button type="button" class="kt-review">Review order →</button>';document.body.appendChild(bar);bar.querySelector('.kt-review').addEventListener('click',()=>openCart());}}
  function currentActiveCat(){return state.category!=='All'?state.category:(state.activeSection||'All');}
  function refreshActivePill(){const activeCat=currentActiveCat();const strip=document.getElementById('kt-category-strip');if(!strip)return;requestAnimationFrame(()=>ktGlide(strip,'.kt-cat.active'));strip.querySelectorAll('.kt-cat').forEach(b=>{const isActive=b.dataset.cat.toLowerCase()===activeCat.toLowerCase();if(b.classList.contains('active')!==isActive){b.classList.toggle('active',isActive);if(isActive)b.scrollIntoView({behavior:'smooth',inline:'center',block:'nearest'});}});const coldNote=document.getElementById('kt-cold-chain-note');if(coldNote)coldNote.classList.toggle('show',activeCat.toLowerCase()==='vaccines');}
  function computeActiveSection(){if(state.category!=='All'){if(state.activeSection!==null){state.activeSection=null;}refreshActivePill();return;}const root=document.getElementById('kt-home-catalogue');if(!root)return;const dividers=[...root.querySelectorAll('.kt-cat-divider')];if(!dividers.length)return;const nav=document.getElementById('kt-category-nav');const offset=(nav?nav.getBoundingClientRect().bottom:0)+6;let current='All';for(const d of dividers){if(d.getBoundingClientRect().top<=offset)current=d.dataset.cat;else break;}if(current!==state.activeSection){state.activeSection=current;refreshActivePill();}}
  function syncStickyOffset(){const nav=document.querySelector('nav.sticky');const catNav=document.getElementById('kt-category-nav');if(!catNav)return;catNav.style.top=(nav?Math.ceil(nav.getBoundingClientRect().height):0)+'px';}
  function categories(ps){const list=[...new Set(ps.map(cat))].sort((a,b)=>a.localeCompare(b));const strip=document.getElementById('kt-category-strip');if(!strip)return;const activeCat=currentActiveCat();strip.innerHTML=['All',...list].map(c=>`<button type="button" class="kt-cat ${activeCat.toLowerCase()===c.toLowerCase()?'active':''}" data-cat="${esc(c)}"><span>${esc(catTitle(c))}</span></button>`).join('')+'<span class="kt-glide" aria-hidden="true"></span>';ktGlideFromLast(strip,'.kt-cat.active');strip.querySelectorAll('.kt-cat').forEach(b=>b.addEventListener('click',()=>{state.category=b.dataset.cat;state.activeSection=b.dataset.cat==='All'?'All':null;render();}));const shareBtn=document.getElementById('kt-share-category');if(shareBtn){if(state.category==='All'){shareBtn.hidden=true;}else{shareBtn.hidden=false;shareBtn.textContent='Share "'+catTitle(state.category)+'"';shareBtn.dataset.cat=state.category;}if(!shareBtn.dataset.bound){shareBtn.dataset.bound='1';shareBtn.addEventListener('click',(ev)=>{if(typeof shareCategory==='function'&&shareBtn.dataset.cat)shareCategory(ev,shareBtn.dataset.cat);});}}const coldNote=document.getElementById('kt-cold-chain-note');if(coldNote)coldNote.classList.toggle('show',activeCat.toLowerCase()==='vaccines');const prev=document.getElementById('kt-cat-prev'),next=document.getElementById('kt-cat-next');const sync=()=>{const overflow=strip.scrollWidth>strip.clientWidth+2;if(prev)prev.hidden=!overflow;if(next)next.hidden=!overflow;if(overflow){if(prev)prev.disabled=strip.scrollLeft<=2;if(next)next.disabled=strip.scrollLeft+strip.clientWidth>=strip.scrollWidth-2;}};if(prev&&!prev.dataset.bound){prev.dataset.bound='1';prev.addEventListener('click',()=>strip.scrollBy({left:-Math.max(180,strip.clientWidth*.65),behavior:'smooth'}));}if(next&&!next.dataset.bound){next.dataset.bound='1';next.addEventListener('click',()=>strip.scrollBy({left:Math.max(180,strip.clientWidth*.65),behavior:'smooth'}));}if(!strip.dataset.arrowBound){strip.dataset.arrowBound='1';strip.addEventListener('scroll',sync,{passive:true});window.addEventListener('resize',sync);}requestAnimationFrame(sync);}
  // Farmers search the way they speak: Roman Urdu ("keeray ki dawai") or Urdu
  // ("ٹیکہ"). Each group maps those words to the catalogue categories that
  // answer them; the typed text is still matched against names as before.
  const SEARCH_WORDS=[
    [['keera','keeray','keere','keeron','keeda','keeday','kiray','kirm','pait ke','deworm','worm','کیڑے','کیڑوں','کیڑا','کرم'],['dewromer drenches','ivomec & other skin inj.']],
    [['joon','jooen','juen','jooain','chichr','cheechr','chichad','kilni','lice','tick','جوئیں','جوں','چچڑ','چیچڑ','کلنی'],['anti-lice shampoo for cattle','ivomec & other skin inj.']],
    [['teeka','tika','teekay','tikay','teekey','vaccin','ٹیکہ','ٹیکے','ٹیکا','ویکسین'],['vaccines']],
    [['sui','sooi','suee','needle','syringe','injector','سوئی','سرنج'],['steel needles and reusable injectors for vet use','drench guns and drencher syringes']],
    [['khurak','khoraak','wanda','wanda','vanda','mineral','vitamin','premix','خوراک','ونڈا','منرل','وٹامن'],['feed premix & minerals mixture']],
    [['doodh','dudh','mota','motapa','fattening','wazan','qurbani','دودھ','موٹا','وزن','قربانی'],['butter milk for fattening cattle','feed premix & minerals mixture']],
    [['calcium','kalsium','kelsium','calsium','milk fever','doodh bukhar','multivitamin','multi vitamin','vitamin','growvite','کیلشیم','ملک فیور','جیر','دودھ','ملٹی وٹامن','وٹامن'],['calcium & vitamin supplements']],
    [['jer','jair','afterbirth','placenta','utrosan','جیر','بیانے'],['calving & fertility care']],
    [['jigar','hazma','hazmay','bhook','liver','tonic','جگر','ہاضمہ','بھوک'],['liver tonic / growth promoter / digestive support']],
    [['afara','aphara','pait dard','gripe','اپھارہ','پیٹ'],['gripe water','liver tonic / growth promoter / digestive support']],
    [['nipple','nipal','feeder','bachra','bachray','bachhra','نپل','فیڈر','بچھڑا','بچھڑے'],['feeders and nipples']],
    [['tag','nishan','ٹیگ'],['ear tags for cattle & goats']],
    [['zehr','zeher','toxin','fungus','زہر'],['toxin binders']],
    [['shampoo','nehla','شیمپو'],['anti-lice shampoo for cattle']]
  ];
  function searchCats(q){const out=new Set();for(const [words,cats] of SEARCH_WORDS){if(words.some(w=>q.includes(w)))cats.forEach(c=>out.add(c));}return out;}
  function filtered(ps){const q=state.query,cats=q?searchCats(q):null;return ps.filter(p=>(state.category==='All'||cat(p).toLowerCase()===state.category.toLowerCase())&&(!q||[p.name,p.category,p.brand,p.type,p.desc,p.description,p.keywords].filter(Boolean).join(' ').toLowerCase().includes(q)||cats.has(cat(p).toLowerCase())));}
  function card(p){const id=key(p),min=ktPackMin(p,(p.packSizes||[]).length===1?p.packSizes[0]:null),q=state.qty[id]||min,packs=Array.isArray(p.packSizes)?p.packSizes:[],img=p.images?.[0]||'';const slug=getCleanSlug(p.name);const link=`https://animalhealth.pk/s/${slug}.html`;const shown=stripEmoji(p.name),out=p.inStock===false;const plainDesc=waDescPlain(stripEmoji(p.desc)).replace(/\n+/g,' ').trim();const ask=`https://wa.me/923352999006?text=${encodeURIComponent('Hello, when will '+shown+' be back in stock? '+link)}`;const nums=packs.map(x=>parsePrice(x.price)).filter(n=>n!==null),range=nums.length?(Math.min(...nums)===Math.max(...nums)?formatPKR(Math.min(...nums)):formatPKR(Math.min(...nums))+' – '+Math.max(...nums).toLocaleString('en-PK')):'';const many=packs.length>MANY_SIZES;const packHtml=many?(range?`<div class="kt-price">${esc(range)}</div>`:''):packs.length?packs.map((x,i)=>`<button type="button" class="kt-pack" data-pack-index="${i}">${esc(x.size||'Pack')} <span>${esc(x.price||'')}</span></button>`).join(''):`<div class="kt-price">${esc(p.priceDisplay||'Price on confirmation')}</div>`;return `<article class="kt-card" data-name="${esc(p.name)}"><a href="${esc(link)}" target="_blank" rel="noopener" aria-label="${esc(p.name)} — full details">${img?`<img class="kt-card-img" loading="lazy" src="${esc(cldOptimize(img,450))}" alt="${esc(shown)}">`:'<div class="kt-card-img kt-no-image">Product image</div>'}</a><div class="kt-card-body"><div class="kt-card-meta"><span class="kt-stock ${out?'out':''}">${out?'Out of stock':'In stock'}</span></div><h3><a href="${esc(link)}" target="_blank" rel="noopener" class="kt-card-name-link">${esc(shown)}</a></h3>${p.brand?`<div class="kt-brand">${esc(p.brand)}</div>`:''}${plainDesc?`<p class="kt-desc">${esc(plainDesc)}</p>`:''}<div class="kt-packs">${packHtml}</div><div class="kt-view-row"><button type="button" class="kt-view" aria-label="View full details of ${esc(shown)}">Details</button><button type="button" class="kt-share" aria-label="Share ${esc(shown)}" title="Share"><i class="fas fa-share-nodes" aria-hidden="true"></i></button></div>${p.isResource?`<a href="${esc(img)}" download target="_blank" rel="noopener" class="kt-download">Download</a>`:out?`<a class="kt-ask" href="${esc(ask)}" target="_blank" rel="noopener"><i class="fab fa-whatsapp" aria-hidden="true"></i>Ask on WhatsApp</a>`:many?`<button type="button" class="kt-choose">Choose size (${packs.length}) <i class="fas fa-chevron-right" aria-hidden="true"></i></button>${ktMoqText(p)?`<div class="kt-moq">${esc(ktMoqText(p))}</div>`:''}`:`<div class="kt-buy-row"><div class="kt-qty"><button type="button" class="kt-qty-btn" data-dir="-">−</button><span class="kt-qty-value">${q}</span><button type="button" class="kt-qty-btn" data-dir="+">+</button></div><button type="button" class="kt-add">Add to order</button></div>${ktMoqText(p)?`<div class="kt-moq">${esc(ktMoqText(p))}</div>`:''}`}</div></article>`;}
  function add(p,el){const packs=Array.isArray(p.packSizes)?p.packSizes:[],selected=el.querySelector('.kt-pack.selected'),ps=selected?packs[Number(selected.dataset.packIndex)]:packs.length===1?packs[0]:null;if(packs.length>1&&!ps){ktAskForSize(el);return;}const pm=ktPackMin(p,ps),qty=Math.max(pm,state.qty[key(p)]||pm),k=p.name+(ps?'‖'+ps.size:'');const existing=cart.find(x=>x.key===k);if(existing)existing.qty+=qty;else cart.push({key:k,name:p.name,category:p.category,packSize:ps,priceDisplay:ps?ps.price:(p.priceDisplay||''),image:p.images?.[0]||'',minQty:pm,qty});saveCartToStorage();updateCartBadge();updateOrderBar();const b=el.querySelector('.kt-add');b.classList.add('kt-added');b.innerHTML=ktCheckSvg()+'<span>Added</span>';showToast('Added to your order');setTimeout(()=>{b.classList.remove('kt-added');b.textContent='Add to order';},900);}
  function render(){const ps=products();if(!ps.length)return;ensureControls();syncStickyOffset();categories(ps);const visible=filtered(ps),root=document.getElementById('kt-home-catalogue');if(!root)return;if(!visible.length){root.innerHTML='<div class="kt-empty">No products match your search. Try another product name, brand or category.</div>';}else{const catOrder=[...new Set(visible.map(cat))].sort((a,b)=>a.localeCompare(b));const browsing=state.category==='All'&&!state.query;root.innerHTML=catOrder.map(c=>{const inCat=visible.filter(p=>cat(p)===c);const items=inCat.filter(p=>p.inStock!==false).concat(inCat.filter(p=>p.inStock===false));const cut=browsing&&!state.expanded[c]&&items.length>PREVIEW;const shownItems=cut?items.slice(0,PREVIEW):items;return `<section class="kt-cat-section" data-cat="${esc(c)}"><div class="kt-cat-divider" data-cat="${esc(c)}">${esc(catTitle(c))}</div><div class="kt-grid">${shownItems.map(card).join('')}</div>${cut?`<button type="button" class="kt-more" data-cat="${esc(c)}">Show all ${items.length} products</button>`:''}</section>`;}).join('');root.querySelectorAll('.kt-more').forEach(b=>b.addEventListener('click',()=>{state.expanded[b.dataset.cat]=true;render();const next=root.querySelector(`.kt-cat-section[data-cat="${CSS.escape(b.dataset.cat)}"] .kt-card:nth-child(${PREVIEW+1}) a`);if(next)next.focus({preventScroll:true});}));}root.querySelectorAll('.kt-card').forEach(el=>{const p=ps.find(x=>x.name===el.dataset.name);if(!p)return;el.querySelectorAll('.kt-pack').forEach(b=>b.addEventListener('click',()=>{el.querySelectorAll('.kt-pack').forEach(x=>x.classList.remove('selected'));b.classList.add('selected');const pk=(p.packSizes||[])[Number(b.dataset.packIndex)];state.qty[key(p)]=ktPackMin(p,pk);const v=el.querySelector('.kt-qty-value');if(v)v.textContent=state.qty[key(p)];}));el.querySelector('.kt-choose')?.addEventListener('click',()=>{if(typeof openProductByName==='function')openProductByName(p.name);});el.querySelectorAll('.kt-qty-btn').forEach(b=>b.addEventListener('click',()=>{const sel=el.querySelector('.kt-pack.selected'),m=ktPackMin(p,sel?(p.packSizes||[])[Number(sel.dataset.packIndex)]:((p.packSizes||[]).length===1?p.packSizes[0]:null)),cur=state.qty[key(p)]||m;state.qty[key(p)]=b.dataset.dir==='+'?cur+1:Math.max(m,cur-1);el.querySelector('.kt-qty-value').textContent=state.qty[key(p)];}));el.querySelector('.kt-add')?.addEventListener('click',()=>add(p,el));el.querySelector('.kt-view')?.addEventListener('click',()=>{if(typeof openProductByName==='function')openProductByName(p.name);});el.querySelector('.kt-share')?.addEventListener('click',(ev)=>{if(typeof shareProductNative==='function')shareProductNative(ev,p.name);});});updateOrderBar();computeActiveSection();}
  function updateOrderBar(){const bar=document.getElementById('kt-order-bar');if(!bar)return;const units=totalUnits();bar.classList.toggle('show',units>0);ktRoll(document.getElementById('kt-order-products'),cart.length+(cart.length===1?' product':' products'));ktRoll(document.getElementById('kt-order-units'),units+(units===1?' unit':' units'));}
  function install(){if(state.installed)return;state.installed=true;installStyles();ensureControls();syncStickyOffset();let spyTicking=false;window.addEventListener('scroll',()=>{if(!spyTicking){spyTicking=true;requestAnimationFrame(()=>{spyTicking=false;computeActiveSection();});}},{passive:true});window.addEventListener('resize',()=>{syncStickyOffset();computeActiveSection();});const legacy=window.addToCart;window.addToCart=function(name,pack){legacy(name,pack);if(document.getElementById('cart-drawer')?.classList.contains('open'))closeCart();updateOrderBar();};const oldQty=window.updateCartQty;window.updateCartQty=function(i,q){oldQty(i,q);updateOrderBar();};const oldRemove=window.removeFromCart;window.removeFromCart=function(i){oldRemove(i);updateOrderBar();};const oldClear=window.clearCart;window.clearCart=function(){oldClear();updateOrderBar();};window.ktUpdateOrderBar=updateOrderBar;const r0=document.getElementById('kt-home-catalogue');if(r0&&!ktReduceMotion()){r0.classList.add('kt-fresh');setTimeout(()=>r0.classList.remove('kt-fresh'),700);}render();}
  // Category links (/?cat=<slug>, from the category pages' "View the catalogue"
  // button) open the catalogue filtered to that category. They used to open the
  // old category popup, which this catalogue hides, so nothing appeared.
  window.ktShowCategory=function(slug){const ps=products();if(!ps.length)return false;const c=[...new Set(ps.map(cat))].find(x=>getCleanSlug(x)===slug);if(!c)return false;install();state.category=c;state.activeSection=null;render();const el=document.getElementById('products');if(el)el.scrollIntoView({behavior:'smooth'});return true;};
  let tries=0,shellReady=false;function boot(){if(!isHome())return;if(!shellReady){shellReady=true;installStyles();ensureControls();syncStickyOffset();const root=document.getElementById('kt-home-catalogue');if(root&&!state.installed)root.innerHTML=ktSkeleton(6);}if(products().length){install();return;}if(++tries<400)setTimeout(boot,50);}if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',boot,{once:true});else boot();
})();
