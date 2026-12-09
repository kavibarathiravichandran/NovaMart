(function () {
  const drawer = document.getElementById('cart-drawer');
  const backdrop = document.getElementById('drawer-backdrop');
  const openDrawerBtn = document.getElementById('open-cart-drawer');
  const closeDrawerBtn = document.getElementById('close-cart-drawer');
  const drawerBody = document.getElementById('drawer-body');
  const drawerFooter = document.getElementById('drawer-footer');
  const headerBadge = document.getElementById('header-cart-count');
  const toastContainer = document.getElementById('toast-container');

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(';') : [];
    for (let i = 0; i < cookies.length; i += 1) {
      const cookie = cookies[i].trim();
      if (cookie.startsWith(name + '=')) {
        return decodeURIComponent(cookie.slice(name.length + 1));
      }
    }
    return '';
  }

  function showToast(message, isError) {
    if (!toastContainer) return;
    const toast = document.createElement('div');
    toast.className = 'toast' + (isError ? ' toast-error' : '');
    toast.textContent = message;
    toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3000);
  }

  function openDrawer() {
    if (!drawer || !backdrop) return;
    drawer.classList.add('open');
    backdrop.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    fetchCartState();
  }

  function closeDrawer() {
    if (!drawer || !backdrop) return;
    drawer.classList.remove('open');
    backdrop.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
  }

  async function postJson(url, payload) {
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken'),
        'X-Requested-With': 'XMLHttpRequest',
      },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok || !data.ok) {
      throw new Error(data.error || 'Request failed.');
    }
    return data;
  }

  async function fetchCartState() {
    try {
      const response = await fetch('/api/cart/', {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
      });
      const data = await response.json();
      if (data.ok) {
        renderCart(data.cart);
      }
    } catch (_err) {
      // Fail silently on passive drawer refresh
    }
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  function renderCart(cart) {
    if (headerBadge) {
      headerBadge.textContent = cart.item_count;
    }

    if (!drawerBody || !drawerFooter) return;

    if (!cart.items || cart.items.length === 0) {
      drawerBody.innerHTML =
        '<div class="empty-state" style="margin-top:24px;">' +
        '<h3>Your cart is empty</h3>' +
        '<p>Browse products and add your favorites to get started.</p>' +
        '</div>';
      drawerFooter.innerHTML =
        '<a href="/cart/" class="btn btn-outline btn-block">View Cart Page</a>';
      return;
    }

    const freeRemaining = parseFloat(cart.free_shipping_remaining || '0');
    const shippingNotice =
      freeRemaining > 0
        ? `Add <strong>$${freeRemaining.toFixed(2)}</strong> more for free shipping.`
        : 'You unlocked <strong>free standard shipping</strong>!';

    drawerBody.innerHTML =
      `<div class="shipping-banner">${shippingNotice}</div>` +
      cart.items
        .map(
          (item) => `
          <div class="drawer-item" data-product-id="${item.product_id}">
            <img src="${escapeHtml(item.image_url)}" alt="${escapeHtml(item.name)}" />
            <div>
              <div style="display:flex;justify-content:space-between;gap:8px;align-items:start;">
                <a href="${escapeHtml(item.url)}" style="font-weight:600;font-size:0.94rem;">${escapeHtml(item.name)}</a>
                <strong style="font-size:0.94rem;">$${escapeHtml(item.line_total)}</strong>
              </div>
              <div style="color:var(--text-muted);font-size:0.82rem;margin:2px 0 8px;">
                $${escapeHtml(item.price)} each
              </div>
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
                <div class="qty-stepper" style="height:32px;">
                  <button type="button" class="drawer-qty-btn" data-action="dec" data-id="${item.product_id}" data-qty="${item.quantity - 1}" style="height:32px;width:30px;">−</button>
                  <span style="padding:0 10px;font-size:0.86rem;font-weight:600;">${item.quantity}</span>
                  <button type="button" class="drawer-qty-btn" data-action="inc" data-id="${item.product_id}" data-qty="${item.quantity + 1}" style="height:32px;width:30px;" ${item.quantity >= item.stock ? 'disabled' : ''}>+</button>
                </div>
                <button type="button" class="btn btn-ghost btn-sm drawer-remove-btn" data-id="${item.product_id}">Remove</button>
              </div>
            </div>
          </div>
        `
        )
        .join('');

    drawerFooter.innerHTML = `
      <div class="summary-row"><span>Subtotal</span><strong>$${escapeHtml(cart.subtotal)}</strong></div>
      <div class="summary-row"><span>Shipping</span><strong>${parseFloat(cart.shipping) === 0 ? 'Free' : '$' + escapeHtml(cart.shipping)}</strong></div>
      <div class="summary-total" style="margin-bottom:14px;"><span>Total</span><span>$${escapeHtml(cart.total)}</span></div>
      <div style="display:grid;gap:8px;">
        <a href="/checkout/" class="btn btn-primary btn-block">Proceed to Checkout</a>
        <a href="/cart/" class="btn btn-outline btn-block">View Full Cart</a>
      </div>
    `;
  }

  // Open/close drawer bindings
  if (openDrawerBtn) openDrawerBtn.addEventListener('click', openDrawer);
  if (closeDrawerBtn) closeDrawerBtn.addEventListener('click', closeDrawer);
  if (backdrop) backdrop.addEventListener('click', closeDrawer);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeDrawer();
  });

  // Intercept Add-to-Cart forms across catalog & detail pages
  document.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!form.classList.contains('js-add-to-cart-form')) return;
    event.preventDefault();

    const submitBtn = form.querySelector('button[type="submit"]');
    const productId = form.querySelector('input[name="product_id"]')?.value;
    const qtyInput = form.querySelector('input[name="quantity"]');
    const quantity = qtyInput ? parseInt(qtyInput.value || '1', 10) : 1;

    if (submitBtn) submitBtn.disabled = true;
    try {
      const data = await postJson('/api/cart/add/', { product_id: productId, quantity });
      renderCart(data.cart);
      showToast(data.message || 'Added to cart.');
      openDrawer();
    } catch (err) {
      showToast(err.message, true);
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
  });

  // Quantity stepper buttons on product detail page
  document.addEventListener('click', (event) => {
    const decBtn = event.target.closest('.js-detail-qty-dec');
    const incBtn = event.target.closest('.js-detail-qty-inc');
    if (decBtn || incBtn) {
      const stepper = event.target.closest('.qty-stepper');
      const input = stepper?.querySelector('input[name="quantity"]');
      if (!input) return;
      const min = parseInt(input.min || '1', 10);
      const max = parseInt(input.max || '99', 10);
      let val = parseInt(input.value || '1', 10);
      val = incBtn ? Math.min(max, val + 1) : Math.max(min, val - 1);
      input.value = val;
    }
  });

  // Drawer item quantity & remove actions
  if (drawerBody) {
    drawerBody.addEventListener('click', async (event) => {
      const qtyBtn = event.target.closest('.drawer-qty-btn');
      const removeBtn = event.target.closest('.drawer-remove-btn');
      try {
        if (qtyBtn) {
          const id = qtyBtn.dataset.id;
          const qty = parseInt(qtyBtn.dataset.qty, 10);
          const data = await postJson('/api/cart/update/', { product_id: id, quantity: qty });
          renderCart(data.cart);
          if (document.body.dataset.page === 'cart') {
            window.location.reload();
          }
        } else if (removeBtn) {
          const id = removeBtn.dataset.id;
          const data = await postJson('/api/cart/remove/', { product_id: id });
          renderCart(data.cart);
          showToast('Item removed.');
          if (document.body.dataset.page === 'cart') {
            window.location.reload();
          }
        }
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  // Cart page AJAX quantity stepper & remove
  const cartPageList = document.getElementById('cart-page-items');
  if (cartPageList) {
    cartPageList.addEventListener('click', async (event) => {
      const btn = event.target.closest('.js-cart-page-qty');
      if (!btn) return;
      const id = btn.dataset.id;
      const qty = parseInt(btn.dataset.qty, 10);
      try {
        await postJson('/api/cart/update/', { product_id: id, quantity: qty });
        window.location.reload();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }
})();
