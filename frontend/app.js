const state = {
  user: null,
  activeTab: "booths",
  authMode: "login", // "login" | "register"
  boothsPage: 0,
  boothsCity: "",
  productsPage: 0,
  productsFilter: { min_price: "", max_price: "", booth_id: "" },
  editingAddressId: null,
  pageSize: 12,
};

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatPrice(num) {
  return `${Number(num || 0).toLocaleString("fa-IR")} تومان`;
}

function formatDate(iso) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleDateString("fa-IR", {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  } catch {
    return iso;
  }
}

function renderStarsText(rating) {
  const rounded = Math.round(Number(rating || 0));
  return "★".repeat(rounded) + "☆".repeat(Math.max(0, 5 - rounded));
}

function renderSkeletonGrid(count = 6) {
  return Array.from({ length: count }, () => `<div class="skeleton-card"></div>`).join("");
}

function showToast(statusCode, message, type = "success") {
  const container = document.getElementById("toast-container");
  const resolvedType =
    type === "error" && (statusCode === 429 || statusCode === 403) ? "warning" : type;

  const el = document.createElement("div");
  el.className = `toast ${resolvedType}`;
  const label = statusCode ? `HTTP ${statusCode}` : "وضعیت";
  el.innerHTML = `
    <div class="toast-code">${escapeHtml(label)}</div>
    <div>${escapeHtml(message)}</div>
  `;
  el.addEventListener("click", () => el.remove());
  container.appendChild(el);
  setTimeout(() => el.remove(), 4800);
}

async function withButtonLoading(button, loadingText, action) {
  if (!button) return action();
  const originalText = button.textContent;
  button.disabled = true;
  button.textContent = loadingText;
  try {
    return await action();
  } finally {
    button.disabled = false;
    button.textContent = originalText;
  }
}

function bindPasswordToggles(root = document) {
  root.querySelectorAll(".password-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.target);
      if (!target) return;
      const isHidden = target.type === "password";
      target.type = isHidden ? "text" : "password";
      btn.textContent = isHidden ? "مخفی" : "نمایش";
    });
  });
}

function openModal(title, htmlContent) {
  document.getElementById("modal-title").textContent = title;
  document.getElementById("modal-body").innerHTML = htmlContent;
  document.getElementById("modal-overlay").classList.remove("hidden");
  document.body.style.overflow = "hidden";
}

function closeModal() {
  document.getElementById("modal-overlay").classList.add("hidden");
  document.getElementById("modal-body").innerHTML = "";
  document.body.style.overflow = "";
}

function switchTab(tabName) {
  state.activeTab = tabName;
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `tab-${tabName}`);
  });

  if (tabName === "booths") loadBooths();
  if (tabName === "products") loadProducts();
  if (tabName === "my-booth") loadMyBoothTab();
  if (tabName === "account") loadAccountTab();
}

async function checkHealth() {
  const dot = document.getElementById("health-dot");
  const text = document.getElementById("health-text");
  try {
    const res = await api.health();
    dot.className = "dot ok";
    text.textContent = `متصل به سرور (${res.data.database})`;
  } catch {
    dot.className = "dot err";
    text.textContent = "سرور بک‌اند خاموش است";
  }
}

async function syncAuthUser() {
  if (!api.hasSession()) {
    state.user = null;
    renderAuthHeader();
    return;
  }
  try {
    const res = await api.getMe();
    state.user = res.data;
  } catch {
    state.user = null;
  }
  renderAuthHeader();
}

function renderAuthHeader() {
  const box = document.getElementById("auth-header-box");
  if (!state.user) {
    box.innerHTML = `<button class="btn btn-primary btn-sm" id="header-login-btn">ورود / ثبت‌نام</button>`;
    document.getElementById("header-login-btn").addEventListener("click", () => {
      state.authMode = "login";
      switchTab("account");
    });
    return;
  }
  box.innerHTML = `
    <div class="user-pill">
      <span>${escapeHtml(state.user.full_name)}</span>
      <span class="muted ltr">${escapeHtml(state.user.phone_number)}</span>
    </div>
    <button class="btn btn-ghost btn-sm" id="header-logout-btn">خروج</button>
  `;
  const logoutBtn = document.getElementById("header-logout-btn");
  logoutBtn.addEventListener("click", async () => {
    await withButtonLoading(logoutBtn, "در حال خروج...", async () => {
      try {
        const res = await api.logout();
        showToast(res.status, "نشست باطل شد و با موفقیت خارج شدید", "success");
      } catch {
        showToast(200, "از حساب کاربری خارج شدید", "success");
      }
      state.user = null;
      renderAuthHeader();
      switchTab(state.activeTab);
    });
  });
}

async function loadBooths() {
  const grid = document.getElementById("booths-grid");
  grid.innerHTML = renderSkeletonGrid(6);
  try {
    const res = await api.listBooths({
      city: state.boothsCity,
      limit: state.pageSize,
      offset: state.boothsPage * state.pageSize,
    });
    const booths = res.data;
    document.getElementById("booths-page-info").textContent = `صفحه ${(state.boothsPage + 1).toLocaleString("fa-IR")}`;
    document.getElementById("booths-prev").disabled = state.boothsPage === 0;
    document.getElementById("booths-next").disabled = booths.length < state.pageSize;

    if (!booths.length) {
      grid.innerHTML = `
        <div class="empty-state" style="grid-column: 1/-1">
          <h3>غرفه‌ای پیدا نشد</h3>
          <p>می‌توانید فیلتر شهر را تغییر دهید یا از تب «غرفه من» اولین غرفه را بسازید.</p>
        </div>
      `;
      return;
    }

    grid.innerHTML = booths
      .map(
        (b) => `
        <article class="card entity-card">
          <div class="stack" style="gap:8px">
            <div class="card-top">
              <h3 class="card-title">${escapeHtml(b.name)}</h3>
              <span class="badge badge-primary">${escapeHtml(b.city)}</span>
            </div>
            <div class="muted ltr" style="font-size:0.8rem">/${escapeHtml(b.slug)}</div>
            <p class="card-desc">${escapeHtml(b.description || "بدون توضیحات")}</p>
          </div>
          <div class="card-actions">
            <button class="btn btn-primary btn-sm view-booth-btn" data-slug="${escapeHtml(b.slug)}">مشاهده غرفه و محصولات</button>
            <span class="badge badge-neutral">شناسه #${b.id}</span>
          </div>
        </article>
      `
      )
      .join("");

    grid.querySelectorAll(".view-booth-btn").forEach((btn) => {
      btn.addEventListener("click", () => openBoothDetailModal(btn.dataset.slug));
    });
  } catch (err) {
    grid.innerHTML = `<div class="empty-state" style="grid-column: 1/-1">${escapeHtml(err.message)}</div>`;
    showToast(err.status, err.message, "error");
  }
}

async function openBoothDetailModal(slug) {
  openModal("در حال دریافت اطلاعات غرفه...", `<div class="skeleton-card"></div>`);
  try {
    const boothRes = await api.getBoothBySlug(slug);
    const booth = boothRes.data;
    const productsRes = await api.listBoothProducts(booth.id, { limit: 50, offset: 0 });
    const products = productsRes.data;

    const productsHtml = products.length
      ? products
          .map(
            (p) => `
          <div class="card entity-card">
            <div class="card-top">
              <div class="card-title">${escapeHtml(p.title)}</div>
              <span class="badge ${p.stock > 0 ? "badge-success" : "badge-danger"}">
                ${p.stock > 0 ? `موجود (${p.stock})` : "ناموجود"}
              </span>
            </div>
            <div class="price-tag">${formatPrice(p.price)}</div>
            <div class="card-actions">
              <button class="btn btn-soft btn-sm open-product-btn" data-id="${p.id}">جزئیات و نظرات</button>
            </div>
          </div>
        `
          )
          .join("")
      : `<div class="empty-state">این غرفه هنوز محصولی ثبت نکرده است.</div>`;

    openModal(
      `غرفه ${booth.name}`,
      `
      <div>
        <div class="meta-row" style="margin-bottom:8px">
          <span class="badge badge-primary">${escapeHtml(booth.city)}</span>
          <span class="badge badge-neutral ltr">/${escapeHtml(booth.slug)}</span>
          <span class="badge badge-neutral">شناسه غرفه: ${booth.id}</span>
        </div>
        <p class="muted">${escapeHtml(booth.description || "بدون توضیحات")}</p>
        <div class="stats-row">
          <div class="stat-box">
            <div class="stat-value">${booth.products_count}</div>
            <div class="stat-label">تعداد محصولات</div>
          </div>
          <div class="stat-box">
            <div class="stat-value">${Number(booth.average_rating).toFixed(1)} ★</div>
            <div class="stat-label">میانگین امتیاز</div>
          </div>
          <div class="stat-box">
            <div class="stat-value">${booth.reviews_count}</div>
            <div class="stat-label">تعداد نظرات</div>
          </div>
        </div>
      </div>
      <div>
        <h4 class="section-title">محصولات این غرفه</h4>
        <div class="grid cards-grid">${productsHtml}</div>
      </div>
    `
    );

    document.querySelectorAll("#modal-body .open-product-btn").forEach((btn) => {
      btn.addEventListener("click", () => openProductModal(Number(btn.dataset.id)));
    });
  } catch (err) {
    openModal("خطا", `<p class="muted">${escapeHtml(err.message)}</p>`);
    showToast(err.status, err.message, "error");
  }
}

async function loadProducts() {
  const grid = document.getElementById("products-grid");
  grid.innerHTML = renderSkeletonGrid(6);
  try {
    const res = await api.listProducts({
      min_price: state.productsFilter.min_price,
      max_price: state.productsFilter.max_price,
      booth_id: state.productsFilter.booth_id,
      limit: state.pageSize,
      offset: state.productsPage * state.pageSize,
    });
    const products = res.data;
    document.getElementById("products-page-info").textContent = `صفحه ${(state.productsPage + 1).toLocaleString("fa-IR")}`;
    document.getElementById("products-prev").disabled = state.productsPage === 0;
    document.getElementById("products-next").disabled = products.length < state.pageSize;

    if (!products.length) {
      grid.innerHTML = `
        <div class="empty-state" style="grid-column: 1/-1">
          <h3>محصولی یافت نشد</h3>
          <p>فیلترها را تغییر دهید یا از پنل «غرفه من» محصول جدید اضافه کنید.</p>
        </div>
      `;
      return;
    }

    grid.innerHTML = products
      .map(
        (p) => `
        <article class="card entity-card">
          <div class="stack" style="gap:8px">
            <div class="card-top">
              <h3 class="card-title">${escapeHtml(p.title)}</h3>
              <span class="badge ${p.stock > 0 ? "badge-success" : "badge-danger"}">
                ${p.stock > 0 ? `موجود: ${p.stock}` : "ناموجود"}
              </span>
            </div>
            <p class="card-desc">${escapeHtml(p.description || "بدون توضیحات")}</p>
            <div class="price-tag">${formatPrice(p.price)}</div>
            <div class="meta-row">
              <span class="badge badge-neutral">غرفه #${p.booth_id}</span>
              <span class="badge badge-neutral">آماده‌سازی: ${p.lead_time_days} روز</span>
            </div>
          </div>
          <div class="card-actions">
            <button class="btn btn-primary btn-sm view-product-btn" data-id="${p.id}">جزئیات و نظرات</button>
            <span class="badge badge-neutral">کد #${p.id}</span>
          </div>
        </article>
      `
      )
      .join("");

    grid.querySelectorAll(".view-product-btn").forEach((btn) => {
      btn.addEventListener("click", () => openProductModal(Number(btn.dataset.id)));
    });
  } catch (err) {
    grid.innerHTML = `<div class="empty-state" style="grid-column: 1/-1">${escapeHtml(err.message)}</div>`;
    showToast(err.status, err.message, "error");
  }
}

async function openProductModal(productId) {
  openModal("در حال دریافت محصول...", `<div class="skeleton-card"></div>`);
  try {
    const [prodRes, revRes] = await Promise.all([
      api.getProduct(productId),
      api.listReviews(productId, { limit: 50, offset: 0 }),
    ]);
    const p = prodRes.data;
    const reviews = revRes.data;

    const reviewsHtml = reviews.length
      ? reviews
          .map(
            (r) => `
          <div class="review-item">
            <div class="review-head">
              <span style="color:#f59e0b; font-weight:700">${renderStarsText(r.rating)} (${r.rating}/5)</span>
              <span class="muted">کاربر #${r.user_id} • ${formatDate(r.created_at)}</span>
            </div>
            <div>${escapeHtml(r.comment || "بدون متن نظر")}</div>
          </div>
        `
          )
          .join("")
      : `<div class="muted">هنوز نظری برای این محصول ثبت نشده است.</div>`;

    const reviewFormHtml = state.user
      ? `
        <form class="card form-grid" id="create-review-form" style="box-shadow:none">
          <h4 class="section-title" style="margin-bottom:0">ثبت نظر جدید</h4>
          <div class="field">
            <label>امتیاز شما</label>
            <div class="stars" id="star-picker">
              ${[1, 2, 3, 4, 5]
                .map((n) => `<button type="button" class="star-btn active" data-val="${n}">★</button>`)
                .join("")}
            </div>
            <input type="hidden" id="review-rating" value="5" />
          </div>
          <div class="field">
            <label for="review-comment">متن نظر (اختیاری)</label>
            <textarea id="review-comment" maxlength="1000" placeholder="تجربه خود از این محصول را بنویسید..."></textarea>
          </div>
          <div>
            <button type="submit" class="btn btn-primary" id="submit-review-btn">ثبت نظر</button>
          </div>
        </form>
      `
      : `<div class="card muted" style="box-shadow:none">برای ثبت امتیاز و نظر، ابتدا از تب «حساب و آدرس‌ها» وارد شوید.</div>`;

    openModal(
      p.title,
      `
      <div class="stack">
        <div class="meta-row">
          <span class="price-tag">${formatPrice(p.price)}</span>
          <span class="badge ${p.stock > 0 ? "badge-success" : "badge-danger"}">موجودی: ${p.stock}</span>
          <span class="badge badge-neutral">زمان ارسال: ${p.lead_time_days} روز</span>
          <span class="badge badge-neutral">غرفه #${p.booth_id}</span>
        </div>
        <p>${escapeHtml(p.description || "توضیحاتی برای این محصول ثبت نشده است.")}</p>
      </div>
      ${reviewFormHtml}
      <div class="stack">
        <h4 class="section-title" style="margin-bottom:0">نظرات کاربران (${reviews.length})</h4>
        ${reviewsHtml}
      </div>
    `
    );

    const starPicker = document.getElementById("star-picker");
    if (starPicker) {
      const ratingInput = document.getElementById("review-rating");
      const updateStars = (val) => {
        ratingInput.value = val;
        starPicker.querySelectorAll(".star-btn").forEach((btn) => {
          btn.classList.toggle("active", Number(btn.dataset.val) <= val);
        });
      };
      starPicker.querySelectorAll(".star-btn").forEach((btn) => {
        btn.addEventListener("click", () => updateStars(Number(btn.dataset.val)));
      });

      document.getElementById("create-review-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = document.getElementById("submit-review-btn");
        const rating = Number(ratingInput.value);
        const commentRaw = document.getElementById("review-comment").value.trim();
        await withButtonLoading(btn, "در حال ثبت...", async () => {
          try {
            const res = await api.createReview(productId, {
              rating,
              comment: commentRaw || null,
            });
            showToast(res.status, "نظر شما با موفقیت ثبت شد", "success");
            openProductModal(productId);
          } catch (err) {
            showToast(err.status, err.message, "error");
          }
        });
      });
    }
  } catch (err) {
    openModal("خطا", `<p class="muted">${escapeHtml(err.message)}</p>`);
    showToast(err.status, err.message, "error");
  }
}

async function loadMyBoothTab() {
  const container = document.getElementById("my-booth-content");
  if (!state.user) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>ابتدا وارد حساب کاربری شوید</h3>
        <p style="margin-bottom:16px">برای ساخت غرفه و مدیریت محصولات باید وارد حساب خود شوید.</p>
        <button class="btn btn-primary" id="goto-login-from-booth">ورود یا ثبت‌نام</button>
      </div>
    `;
    document.getElementById("goto-login-from-booth").addEventListener("click", () => switchTab("account"));
    return;
  }

  container.innerHTML = `<div class="grid cards-grid">${renderSkeletonGrid(3)}</div>`;
  try {
    const res = await api.getMyBooths();
    const myBooth = res.data[0] || null;

    if (!myBooth) {
      container.innerHTML = `
        <div class="card" style="max-width:620px; margin:0 auto">
          <h2 style="margin-bottom:6px; color:#083344">ساخت غرفه جدید</h2>
          <p class="muted" style="margin-bottom:18px">هر کاربر می‌تواند یک غرفه داشته باشد. اسلاگ پس از ساخت غیرقابل تغییر است.</p>
          <form class="form-grid" id="create-booth-form">
            <div class="field">
              <label for="booth-name">نام غرفه</label>
              <input id="booth-name" required minlength="2" maxlength="150" placeholder="مثلاً: عسل طبیعی سبلان" />
            </div>
            <div class="form-row">
              <div class="field">
                <label for="booth-slug">اسلاگ یکتا (حروف کوچک انگلیسی، عدد و خط تیره)</label>
                <input id="booth-slug" class="ltr" required pattern="^[a-z0-9-]+$" minlength="2" maxlength="150" placeholder="sabalan-honey" />
              </div>
              <div class="field">
                <label for="booth-city">شهر</label>
                <input id="booth-city" required minlength="2" maxlength="100" placeholder="شیراز" />
              </div>
            </div>
            <div class="field">
              <label for="booth-desc">توضیحات غرفه (اختیاری)</label>
              <textarea id="booth-desc" placeholder="معرفی کوتاه درباره غرفه و محصولاتتان..."></textarea>
            </div>
            <div>
              <button type="submit" class="btn btn-primary" id="create-booth-btn">ساخت غرفه</button>
            </div>
          </form>
        </div>
      `;

      document.getElementById("create-booth-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const btn = document.getElementById("create-booth-btn");
        const desc = document.getElementById("booth-desc").value.trim();
        await withButtonLoading(btn, "در حال ساخت...", async () => {
          try {
            const createRes = await api.createBooth({
              name: document.getElementById("booth-name").value.trim(),
              slug: document.getElementById("booth-slug").value.trim(),
              city: document.getElementById("booth-city").value.trim(),
              description: desc || null,
            });
            showToast(createRes.status, "غرفه با موفقیت ساخته شد", "success");
            await syncAuthUser();
            loadMyBoothTab();
          } catch (err) {
            showToast(err.status, err.message, "error");
          }
        });
      });
      return;
    }

    const productsRes = await api.listBoothProducts(myBooth.id, { limit: 100, offset: 0 });
    const products = productsRes.data;

    const productCards = products.length
      ? products
          .map(
            (p) => `
          <div class="card entity-card">
            <div class="stack" style="gap:6px">
              <div class="card-top">
                <h4 class="card-title">${escapeHtml(p.title)}</h4>
                <span class="badge ${p.stock > 0 ? "badge-success" : "badge-danger"}">موجودی: ${p.stock}</span>
              </div>
              <div class="price-tag">${formatPrice(p.price)}</div>
              <div class="muted">ارسال: ${p.lead_time_days} روز • شناسه #${p.id}</div>
            </div>
            <div class="card-actions">
              <div class="card-actions-group">
                <button class="btn btn-soft btn-sm edit-prod-btn" data-id="${p.id}">ویرایش</button>
                <button class="btn btn-ghost btn-sm open-prod-btn" data-id="${p.id}">نظرات</button>
              </div>
              <button class="btn btn-danger btn-sm del-prod-btn" data-id="${p.id}">حذف</button>
            </div>
          </div>
        `
          )
          .join("")
      : `<div class="empty-state" style="grid-column: 1/-1">هنوز محصولی برای غرفه‌تان ثبت نکرده‌اید.</div>`;

    container.innerHTML = `
      <div class="panel-header">
        <div>
          <h2>مدیریت غرفه: ${escapeHtml(myBooth.name)}</h2>
          <div class="meta-row" style="margin-top:6px">
            <span class="badge badge-primary">${escapeHtml(myBooth.city)}</span>
            <span class="badge badge-neutral ltr">/${escapeHtml(myBooth.slug)}</span>
            <span class="badge badge-neutral">شناسه غرفه: ${myBooth.id}</span>
          </div>
        </div>
        <div class="inline-form">
          <button class="btn btn-soft" id="preview-my-booth-btn">نمای عمومی غرفه</button>
          <button class="btn btn-danger" id="delete-my-booth-btn">حذف غرفه</button>
        </div>
      </div>

      <div class="two-col" style="margin-bottom:24px">
        <div class="card">
          <h3 class="section-title">ویرایش اطلاعات غرفه</h3>
          <form class="form-grid" id="update-booth-form">
            <div class="field">
              <label for="edit-booth-name">نام غرفه</label>
              <input id="edit-booth-name" value="${escapeHtml(myBooth.name)}" minlength="2" maxlength="150" />
            </div>
            <div class="form-row">
              <div class="field">
                <label for="edit-booth-city">شهر</label>
                <input id="edit-booth-city" value="${escapeHtml(myBooth.city)}" minlength="2" maxlength="100" />
              </div>
              <div class="field">
                <label>اسلاگ (غیرقابل تغییر)</label>
                <input class="ltr" value="${escapeHtml(myBooth.slug)}" disabled />
              </div>
            </div>
            <div class="field">
              <label for="edit-booth-desc">توضیحات</label>
              <textarea id="edit-booth-desc">${escapeHtml(myBooth.description || "")}</textarea>
            </div>
            <div>
              <button type="submit" class="btn btn-primary" id="update-booth-btn">ذخیره تغییرات غرفه</button>
            </div>
          </form>
        </div>

        <div class="card">
          <h3 class="section-title">افزودن محصول جدید</h3>
          <form class="form-grid" id="create-product-form">
            <div class="field">
              <label for="prod-title">عنوان محصول</label>
              <input id="prod-title" required minlength="2" maxlength="255" placeholder="مثلاً: زعفران ممتاز قائنات" />
            </div>
            <div class="form-row">
              <div class="field">
                <label for="prod-price">قیمت (تومان)</label>
                <input type="number" id="prod-price" required min="0" placeholder="250000" />
              </div>
              <div class="field">
                <label for="prod-stock">موجودی</label>
                <input type="number" id="prod-stock" required min="0" value="10" />
              </div>
              <div class="field">
                <label for="prod-lead">آماده‌سازی (روز)</label>
                <input type="number" id="prod-lead" required min="1" value="1" />
              </div>
            </div>
            <div class="field">
              <label for="prod-desc">توضیحات محصول (اختیاری)</label>
              <textarea id="prod-desc" placeholder="جزئیات وزن، کیفیت و بسته‌بندی..."></textarea>
            </div>
            <div>
              <button type="submit" class="btn btn-primary" id="create-prod-btn">ثبت محصول</button>
            </div>
          </form>
        </div>
      </div>

      <div>
        <h3 class="section-title">محصولات غرفه من (${products.length})</h3>
        <div class="grid cards-grid">${productCards}</div>
      </div>
    `;

    document.getElementById("preview-my-booth-btn").addEventListener("click", () => {
      openBoothDetailModal(myBooth.slug);
    });

    document.getElementById("delete-my-booth-btn").addEventListener("click", async () => {
      if (!confirm("آیا از حذف کامل غرفه و محصولات آن مطمئن هستید؟")) return;
      try {
        const delRes = await api.deleteBooth(myBooth.id);
        showToast(delRes.status, "غرفه با موفقیت حذف شد", "success");
        await syncAuthUser();
        loadMyBoothTab();
      } catch (err) {
        showToast(err.status, err.message, "error");
      }
    });

    document.getElementById("update-booth-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("update-booth-btn");
      const payload = {};
      const name = document.getElementById("edit-booth-name").value.trim();
      const city = document.getElementById("edit-booth-city").value.trim();
      const desc = document.getElementById("edit-booth-desc").value.trim();
      if (name) payload.name = name;
      if (city) payload.city = city;
      if (desc) payload.description = desc;

      await withButtonLoading(btn, "در حال ذخیره...", async () => {
        try {
          const upRes = await api.updateMyBooth(payload);
          showToast(upRes.status, "اطلاعات غرفه بروزرسانی شد", "success");
          loadMyBoothTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });

    document.getElementById("create-product-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("create-prod-btn");
      const desc = document.getElementById("prod-desc").value.trim();
      await withButtonLoading(btn, "در حال ثبت...", async () => {
        try {
          const createRes = await api.createProduct({
            booth_id: myBooth.id,
            title: document.getElementById("prod-title").value.trim(),
            description: desc || null,
            price: Number(document.getElementById("prod-price").value),
            stock: Number(document.getElementById("prod-stock").value),
            lead_time_days: Number(document.getElementById("prod-lead").value),
          });
          showToast(createRes.status, "محصول جدید ثبت شد", "success");
          loadMyBoothTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });

    container.querySelectorAll(".open-prod-btn").forEach((btn) => {
      btn.addEventListener("click", () => openProductModal(Number(btn.dataset.id)));
    });

    container.querySelectorAll(".del-prod-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.id);
        if (!confirm("این محصول حذف شود؟")) return;
        try {
          const delRes = await api.deleteProduct(id);
          showToast(delRes.status, "محصول حذف شد", "success");
          loadMyBoothTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });

    container.querySelectorAll(".edit-prod-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const product = products.find((item) => item.id === Number(btn.dataset.id));
        if (product) openEditProductModal(product);
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="empty-state">${escapeHtml(err.message)}</div>`;
    showToast(err.status, err.message, "error");
  }
}

function openEditProductModal(product) {
  openModal(
    `ویرایش محصول #${product.id}`,
    `
    <form class="form-grid" id="edit-product-form">
      <div class="field">
        <label for="edit-prod-title">عنوان محصول</label>
        <input id="edit-prod-title" value="${escapeHtml(product.title)}" minlength="2" maxlength="255" />
      </div>
      <div class="form-row">
        <div class="field">
          <label for="edit-prod-price">قیمت (تومان)</label>
          <input type="number" id="edit-prod-price" min="0" value="${product.price}" />
        </div>
        <div class="field">
          <label for="edit-prod-stock">موجودی</label>
          <input type="number" id="edit-prod-stock" min="0" value="${product.stock}" />
        </div>
        <div class="field">
          <label for="edit-prod-lead">آماده‌سازی (روز)</label>
          <input type="number" id="edit-prod-lead" min="1" value="${product.lead_time_days}" />
        </div>
      </div>
      <div class="field">
        <label for="edit-prod-desc">توضیحات</label>
        <textarea id="edit-prod-desc">${escapeHtml(product.description || "")}</textarea>
      </div>
      <div class="inline-form">
        <button type="submit" class="btn btn-primary" id="save-edit-prod">ذخیره تغییرات</button>
        <button type="button" class="btn btn-ghost" id="cancel-edit-prod">انصراف</button>
      </div>
    </form>
  `
  );

  document.getElementById("cancel-edit-prod").addEventListener("click", closeModal);
  document.getElementById("edit-product-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("save-edit-prod");
    const payload = {
      title: document.getElementById("edit-prod-title").value.trim(),
      price: Number(document.getElementById("edit-prod-price").value),
      stock: Number(document.getElementById("edit-prod-stock").value),
      lead_time_days: Number(document.getElementById("edit-prod-lead").value),
    };
    const desc = document.getElementById("edit-prod-desc").value.trim();
    if (desc) payload.description = desc;

    await withButtonLoading(btn, "در حال ذخیره...", async () => {
      try {
        const res = await api.updateProduct(product.id, payload);
        showToast(res.status, "محصول بروزرسانی شد", "success");
        closeModal();
        loadMyBoothTab();
      } catch (err) {
        showToast(err.status, err.message, "error");
      }
    });
  });
}

function renderAuthCard(container) {
  const isRegister = state.authMode === "register";

  container.innerHTML = `
    <div class="card login-wrapper">
      <div class="auth-switch" role="tablist">
        <button type="button" class="auth-switch-btn ${!isRegister ? "active" : ""}" data-mode="login">ورود به حساب</button>
        <button type="button" class="auth-switch-btn ${isRegister ? "active" : ""}" data-mode="register">ثبت‌نام جدید</button>
      </div>

      ${
        isRegister
          ? `
        <h2 style="margin-bottom:4px; color:#083344">ساخت حساب کاربری</h2>
        <p class="muted" style="margin-bottom:18px">پسورد با Argon2id هش می‌شود و نشست با جفت توکن Access/Refresh ساخته می‌شود.</p>
        <form class="form-grid" id="register-form">
          <div class="field">
            <label for="reg-name">نام و نام خانوادگی</label>
            <input id="reg-name" required minlength="2" maxlength="100" placeholder="مثلاً: احمد هوشمند" autocomplete="name" />
          </div>
          <div class="field">
            <label for="reg-phone">شماره موبایل (۱۱ رقم با 09)</label>
            <input id="reg-phone" class="ltr" required pattern="^09\\d{9}$" placeholder="09123456789" autocomplete="tel" />
          </div>
          <div class="field">
            <label for="reg-email">ایمیل (اختیاری)</label>
            <input type="email" id="reg-email" class="ltr" placeholder="example@mail.com" autocomplete="email" />
          </div>
          <div class="field">
            <label for="reg-password">رمز عبور (حداقل ۸ کاراکتر)</label>
            <div class="password-wrap">
              <input type="password" id="reg-password" class="ltr" required minlength="8" maxlength="128" placeholder="••••••••" autocomplete="new-password" />
              <button type="button" class="password-toggle" data-target="reg-password">نمایش</button>
            </div>
            <span class="field-hint">ترکیبی از حروف و اعداد انتخاب کنید.</span>
          </div>
          <button type="submit" class="btn btn-primary" id="reg-submit-btn">ثبت‌نام و ورود</button>
        </form>
      `
          : `
        <h2 style="margin-bottom:4px; color:#083344">ورود به حساب</h2>
        <p class="muted" style="margin-bottom:18px">با شماره موبایل و رمز عبور خود وارد شوید.</p>
        <form class="form-grid" id="login-form">
          <div class="field">
            <label for="login-phone">شماره موبایل (۱۱ رقم با 09)</label>
            <input id="login-phone" class="ltr" required pattern="^09\\d{9}$" placeholder="09123456789" autocomplete="tel" />
          </div>
          <div class="field">
            <label for="login-password">رمز عبور</label>
            <div class="password-wrap">
              <input type="password" id="login-password" class="ltr" required minlength="1" maxlength="128" placeholder="••••••••" autocomplete="current-password" />
              <button type="button" class="password-toggle" data-target="login-password">نمایش</button>
            </div>
          </div>
          <button type="submit" class="btn btn-primary" id="login-submit-btn">ورود و دریافت توکن</button>
        </form>
      `
      }
    </div>
  `;

  bindPasswordToggles(container);

  container.querySelectorAll(".auth-switch-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.authMode = btn.dataset.mode;
      renderAuthCard(container);
    });
  });

  if (isRegister) {
    document.getElementById("register-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("reg-submit-btn");
      const emailRaw = document.getElementById("reg-email").value.trim();
      const payload = {
        full_name: document.getElementById("reg-name").value.trim(),
        phone_number: document.getElementById("reg-phone").value.trim(),
        password: document.getElementById("reg-password").value,
        email: emailRaw || null,
      };

      await withButtonLoading(btn, "در حال ثبت‌نام...", async () => {
        try {
          const res = await api.register(payload);
          api.setTokens(res.data.access_token, res.data.refresh_token);
          showToast(res.status, `حساب ${res.data.user.full_name} ساخته شد`, "success");
          await syncAuthUser();
          loadAccountTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });
  } else {
    document.getElementById("login-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("login-submit-btn");
      const phone = document.getElementById("login-phone").value.trim();
      const password = document.getElementById("login-password").value;

      await withButtonLoading(btn, "در حال بررسی...", async () => {
        try {
          const res = await api.login(phone, password);
          api.setTokens(res.data.access_token, res.data.refresh_token);
          showToast(res.status, `خوش آمدید ${res.data.user.full_name}`, "success");
          await syncAuthUser();
          loadAccountTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });
  }
}

async function loadAccountTab() {
  const container = document.getElementById("account-content");
  if (!state.user) {
    renderAuthCard(container);
    return;
  }

  container.innerHTML = `<div class="grid cards-grid">${renderSkeletonGrid(2)}</div>`;
  try {
    const [meRes, addrRes] = await Promise.all([api.getMe(), api.listAddresses()]);
    state.user = meRes.data;
    renderAuthHeader();
    const addresses = addrRes.data;

    const addressesHtml = addresses.length
      ? addresses
          .map(
            (a) => `
          <div class="card entity-card">
            <div class="stack" style="gap:6px">
              <div class="card-top">
                <div class="card-title">${escapeHtml(a.recipient_name)}</div>
                <span class="badge badge-primary">${escapeHtml(a.province)}، ${escapeHtml(a.city)}</span>
              </div>
              <div class="muted">${escapeHtml(a.address_line)} ${a.plaque ? `(پلاک ${escapeHtml(a.plaque)})` : ""}</div>
              <div class="muted ltr" style="font-size:0.82rem">${escapeHtml(a.phone_number)}</div>
            </div>
            <div class="card-actions">
              <button class="btn btn-soft btn-sm edit-addr-btn" data-id="${a.id}">ویرایش</button>
              <button class="btn btn-danger btn-sm del-addr-btn" data-id="${a.id}">حذف</button>
            </div>
          </div>
        `
          )
          .join("")
      : `<div class="empty-state" style="grid-column: 1/-1">هنوز آدرسی ثبت نشده است.</div>`;

    container.innerHTML = `
      <div class="two-col" style="margin-bottom:24px">
        <div class="card">
          <h3 class="section-title">اطلاعات حساب کاربری</h3>
          <div class="meta-row" style="margin-bottom:14px">
            <span class="badge badge-neutral">شناسه کاربر: #${state.user.id}</span>
            <span class="badge ${state.user.has_booth ? "badge-success" : "badge-neutral"}">
              ${state.user.has_booth ? "دارای غرفه" : "بدون غرفه"}
            </span>
            <span class="badge badge-neutral">عضویت: ${formatDate(state.user.created_at)}</span>
          </div>
          <form class="form-grid" id="update-me-form">
            <div class="field">
              <label>شماره موبایل</label>
              <input class="ltr" value="${escapeHtml(state.user.phone_number)}" disabled />
            </div>
            <div class="field">
              <label for="me-full-name">نام و نام خانوادگی</label>
              <input id="me-full-name" value="${escapeHtml(state.user.full_name)}" minlength="2" maxlength="100" />
            </div>
            <div class="field">
              <label for="me-email">ایمیل (اختیاری)</label>
              <input type="email" id="me-email" class="ltr" value="${escapeHtml(state.user.email || "")}" placeholder="example@mail.com" />
            </div>
            <div>
              <button type="submit" class="btn btn-primary" id="update-me-btn">بروزرسانی پروفایل</button>
            </div>
          </form>

          <div class="security-box">
            <div class="meta-row" style="justify-content:space-between">
              <strong style="font-size:0.88rem; color:#083344">امنیت نشست (JWT + Rotation)</strong>
              <span class="badge badge-success">توکن رفرش فعال</span>
            </div>
            <p class="muted" style="font-size:0.82rem">
              در صورت انقضای Access Token، فرانت به‌طور خودکار با <code>/v1/auth/refresh</code> توکن جدید می‌گیرد.
            </p>
            <div>
              <button type="button" class="btn btn-soft btn-sm" id="manual-refresh-btn">تست چرخش توکن (Refresh)</button>
            </div>
          </div>
        </div>

        <div class="card">
          <h3 class="section-title" id="addr-form-title">افزودن آدرس جدید</h3>
          <form class="form-grid" id="address-form">
            <div class="form-row">
              <div class="field">
                <label for="addr-recipient">نام گیرنده</label>
                <input id="addr-recipient" required minlength="2" maxlength="100" />
              </div>
              <div class="field">
                <label for="addr-phone">تلفن گیرنده</label>
                <input id="addr-phone" class="ltr" required minlength="10" maxlength="15" placeholder="09123456789" />
              </div>
            </div>
            <div class="form-row">
              <div class="field">
                <label for="addr-province">استان</label>
                <input id="addr-province" required minlength="2" maxlength="100" placeholder="فارس" />
              </div>
              <div class="field">
                <label for="addr-city">شهر</label>
                <input id="addr-city" required minlength="2" maxlength="100" placeholder="شیراز" />
              </div>
              <div class="field">
                <label for="addr-plaque">پلاک (اختیاری)</label>
                <input id="addr-plaque" maxlength="20" placeholder="12" />
              </div>
            </div>
            <div class="field">
              <label for="addr-line">نشانی دقیق</label>
              <textarea id="addr-line" required minlength="5" placeholder="خیابان، کوچه، واحد..."></textarea>
            </div>
            <div class="inline-form">
              <button type="submit" class="btn btn-primary" id="addr-submit-btn">ثبت آدرس</button>
              <button type="button" class="btn btn-ghost" id="addr-cancel-edit" style="display:none">لغو ویرایش</button>
            </div>
          </form>
        </div>
      </div>

      <div>
        <h3 class="section-title">آدرس‌های ثبت‌شده (${addresses.length})</h3>
        <div class="grid cards-grid">${addressesHtml}</div>
      </div>
    `;

    document.getElementById("update-me-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("update-me-btn");
      const payload = {};
      const fullName = document.getElementById("me-full-name").value.trim();
      const email = document.getElementById("me-email").value.trim();
      if (fullName) payload.full_name = fullName;
      if (email) payload.email = email;

      await withButtonLoading(btn, "در حال ذخیره...", async () => {
        try {
          const res = await api.updateMe(payload);
          showToast(res.status, "پروفایل بروزرسانی شد", "success");
          await syncAuthUser();
          loadAccountTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });

    const manualRefreshBtn = document.getElementById("manual-refresh-btn");
    manualRefreshBtn.addEventListener("click", async () => {
      await withButtonLoading(manualRefreshBtn, "در حال تمدید...", async () => {
        const ok = await api.refreshSession();
        if (ok) {
          showToast(200, "جفت توکن جدید با موفقیت صادر و جایگزین شد", "success");
        } else {
          showToast(401, "توکن رفرش معتبر نبود؛ دوباره وارد شوید", "error");
          state.user = null;
          renderAuthHeader();
          loadAccountTab();
        }
      });
    });

    const resetAddressForm = () => {
      state.editingAddressId = null;
      document.getElementById("address-form").reset();
      document.getElementById("addr-form-title").textContent = "افزودن آدرس جدید";
      document.getElementById("addr-submit-btn").textContent = "ثبت آدرس";
      document.getElementById("addr-cancel-edit").style.display = "none";
    };

    document.getElementById("addr-cancel-edit").addEventListener("click", resetAddressForm);

    document.getElementById("address-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("addr-submit-btn");
      const plaque = document.getElementById("addr-plaque").value.trim();
      const payload = {
        recipient_name: document.getElementById("addr-recipient").value.trim(),
        phone_number: document.getElementById("addr-phone").value.trim(),
        province: document.getElementById("addr-province").value.trim(),
        city: document.getElementById("addr-city").value.trim(),
        address_line: document.getElementById("addr-line").value.trim(),
        plaque: plaque || null,
      };
      await withButtonLoading(btn, "در حال ثبت...", async () => {
        try {
          if (state.editingAddressId) {
            const res = await api.updateAddress(state.editingAddressId, payload);
            showToast(res.status, "آدرس ویرایش شد", "success");
          } else {
            const res = await api.createAddress(payload);
            showToast(res.status, "آدرس جدید ثبت شد", "success");
          }
          resetAddressForm();
          loadAccountTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });

    container.querySelectorAll(".edit-addr-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const addr = addresses.find((a) => a.id === Number(btn.dataset.id));
        if (!addr) return;
        state.editingAddressId = addr.id;
        document.getElementById("addr-form-title").textContent = `ویرایش آدرس #${addr.id}`;
        document.getElementById("addr-submit-btn").textContent = "ذخیره ویرایش";
        document.getElementById("addr-cancel-edit").style.display = "inline-flex";
        document.getElementById("addr-recipient").value = addr.recipient_name;
        document.getElementById("addr-phone").value = addr.phone_number;
        document.getElementById("addr-province").value = addr.province;
        document.getElementById("addr-city").value = addr.city;
        document.getElementById("addr-plaque").value = addr.plaque || "";
        document.getElementById("addr-line").value = addr.address_line;
        document.getElementById("addr-recipient").focus();
      });
    });

    container.querySelectorAll(".del-addr-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.id);
        if (!confirm("این آدرس حذف شود؟")) return;
        try {
          const res = await api.deleteAddress(id);
          showToast(res.status, "آدرس حذف شد", "success");
          loadAccountTab();
        } catch (err) {
          showToast(err.status, err.message, "error");
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="empty-state">${escapeHtml(err.message)}</div>`;
    showToast(err.status, err.message, "error");
  }
}

function bindGlobalEvents() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.getElementById("modal-close").addEventListener("click", closeModal);
  document.getElementById("modal-overlay").addEventListener("click", (e) => {
    if (e.target.id === "modal-overlay") closeModal();
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
  });

  window.addEventListener("auth:expired", () => {
    state.user = null;
    renderAuthHeader();
    if (state.activeTab === "account" || state.activeTab === "my-booth") {
      switchTab(state.activeTab);
    }
  });

  document.getElementById("booth-filter-form").addEventListener("submit", (e) => {
    e.preventDefault();
    state.boothsCity = document.getElementById("booth-city-filter").value.trim();
    state.boothsPage = 0;
    loadBooths();
  });

  document.getElementById("booth-filter-reset").addEventListener("click", () => {
    document.getElementById("booth-city-filter").value = "";
    state.boothsCity = "";
    state.boothsPage = 0;
    loadBooths();
  });

  document.getElementById("booths-prev").addEventListener("click", () => {
    if (state.boothsPage > 0) {
      state.boothsPage -= 1;
      loadBooths();
    }
  });

  document.getElementById("booths-next").addEventListener("click", () => {
    state.boothsPage += 1;
    loadBooths();
  });

  document.getElementById("product-filter-form").addEventListener("submit", (e) => {
    e.preventDefault();
    state.productsFilter = {
      min_price: document.getElementById("filter-min-price").value.trim(),
      max_price: document.getElementById("filter-max-price").value.trim(),
      booth_id: document.getElementById("filter-booth-id").value.trim(),
    };
    state.productsPage = 0;
    loadProducts();
  });

  document.getElementById("product-filter-reset").addEventListener("click", () => {
    document.getElementById("product-filter-form").reset();
    state.productsFilter = { min_price: "", max_price: "", booth_id: "" };
    state.productsPage = 0;
    loadProducts();
  });

  document.getElementById("products-prev").addEventListener("click", () => {
    if (state.productsPage > 0) {
      state.productsPage -= 1;
      loadProducts();
    }
  });

  document.getElementById("products-next").addEventListener("click", () => {
    state.productsPage += 1;
    loadProducts();
  });
}

async function init() {
  bindGlobalEvents();
  await Promise.all([checkHealth(), syncAuthUser()]);
  loadBooths();
}

init();