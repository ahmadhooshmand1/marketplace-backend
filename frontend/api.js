const API_BASE = "http://127.0.0.1:8000";
const ACCESS_TOKEN_KEY = "marketplace_access_token";
const REFRESH_TOKEN_KEY = "marketplace_refresh_token";

// Single-flight lock so concurrent 401s never trigger refresh token reuse detection
let activeRefreshPromise = null;

function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

function setTokens(accessToken, refreshToken) {
  if (accessToken) {
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  } else {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
  }

  if (refreshToken !== undefined) {
    if (refreshToken) {
      localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    } else {
      localStorage.removeItem(REFRESH_TOKEN_KEY);
    }
  }
}

function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

function hasSession() {
  return Boolean(getAccessToken() || getRefreshToken());
}

function formatApiError(data, status, fallback, retryAfter = null) {
  if (status === 429) {
    const waitText = retryAfter ? ` (${retryAfter} ثانیه دیگر تلاش کنید)` : "";
    return `تعداد درخواست‌ها بیش از حد مجاز است${waitText}.`;
  }
  if (status === 403 && (!data || typeof data.detail !== "string")) {
    return "شما اجازه انجام این عملیات را ندارید.";
  }
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : "field";
        return `${field}: ${item.msg}`;
      })
      .join(" | ");
  }
  return fallback;
}

async function refreshSession() {
  if (activeRefreshPromise) {
    return activeRefreshPromise;
  }

  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    clearTokens();
    return false;
  }

  activeRefreshPromise = (async () => {
    try {
      const response = await fetch(`${API_BASE}/v1/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      if (!response.ok) {
        clearTokens();
        return false;
      }

      const data = await response.json();
      setTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      return false;
    } finally {
      activeRefreshPromise = null;
    }
  })();

  return activeRefreshPromise;
}

async function request(path, options = {}) {
  const {
    method = "GET",
    body = null,
    auth = false,
    query = null,
    _retried = false,
  } = options;

  let url = `${API_BASE}${path}`;

  if (query) {
    const params = new URLSearchParams();
    Object.entries(query).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== "") {
        params.append(key, String(value));
      }
    });
    const qs = params.toString();
    if (qs) url += `?${qs}`;
  }

  const headers = {};
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }
  if (auth) {
    const token = getAccessToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw { status: 0, message: "ارتباط با سرور برقرار نشد (مطمئن شوید uvicorn روشن است)" };
  }

  // Transparently rotate & retry once on 401 when refresh token exists
  if (response.status === 401 && auth && !_retried && getRefreshToken()) {
    const refreshed = await refreshSession();
    if (refreshed) {
      return request(path, { ...options, _retried: true });
    }
  }

  if (response.status === 204) {
    return { status: 204, data: null };
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 401 && auth) {
      clearTokens();
      window.dispatchEvent(new CustomEvent("auth:expired"));
    }
    const retryAfter = response.headers.get("Retry-After");
    throw {
      status: response.status,
      message: formatApiError(data, response.status, `خطای سرور (${response.status})`, retryAfter),
    };
  }

  return { status: response.status, data };
}

const api = {
  getAccessToken,
  getRefreshToken,
  setTokens,
  clearTokens,
  hasSession,
  refreshSession,

  health: () => request("/health"),

  register: (payload) =>
    request("/v1/auth/register", { method: "POST", body: payload }),

  login: (phone_number, password) =>
    request("/v1/auth/login", { method: "POST", body: { phone_number, password } }),

  logout: async () => {
    const refresh_token = getRefreshToken();
    try {
      if (refresh_token) {
        return await request("/v1/auth/logout", {
          method: "POST",
          body: { refresh_token },
        });
      }
      return { status: 200, data: { detail: "Logged out locally." } };
    } finally {
      clearTokens();
    }
  },

  getMe: () => request("/v1/users/me", { auth: true }),

  updateMe: (payload) =>
    request("/v1/users/me", { method: "PATCH", body: payload, auth: true }),

  listAddresses: () => request("/v1/users/me/addresses", { auth: true }),

  createAddress: (payload) =>
    request("/v1/users/me/addresses", { method: "POST", body: payload, auth: true }),

  updateAddress: (id, payload) =>
    request(`/v1/users/me/addresses/${id}`, { method: "PATCH", body: payload, auth: true }),

  deleteAddress: (id) =>
    request(`/v1/users/me/addresses/${id}`, { method: "DELETE", auth: true }),

  listBooths: (query) => request("/v1/booths", { query }),

  getMyBooths: () => request("/v1/booths/me", { auth: true }),

  getBoothBySlug: (slug) => request(`/v1/booths/${encodeURIComponent(slug)}`),

  createBooth: (payload) =>
    request("/v1/booths", { method: "POST", body: payload, auth: true }),

  updateMyBooth: (payload) =>
    request("/v1/booths/me", { method: "PATCH", body: payload, auth: true }),

  deleteBooth: (boothId) =>
    request(`/v1/booths/${boothId}`, { method: "DELETE", auth: true }),

  listBoothProducts: (boothId, query) =>
    request(`/v1/booths/${boothId}/products`, { query }),

  listProducts: (query) => request("/v1/products", { query }),

  getProduct: (id) => request(`/v1/products/${id}`),

  createProduct: (payload) =>
    request("/v1/products", { method: "POST", body: payload, auth: true }),

  updateProduct: (id, payload) =>
    request(`/v1/products/${id}`, { method: "PATCH", body: payload, auth: true }),

  deleteProduct: (id) =>
    request(`/v1/products/${id}`, { method: "DELETE", auth: true }),

  listReviews: (productId, query) =>
    request(`/v1/products/${productId}/reviews`, { query }),

  createReview: (productId, payload) =>
    request(`/v1/products/${productId}/reviews`, {
      method: "POST",
      body: payload,
      auth: true,
    }),
};