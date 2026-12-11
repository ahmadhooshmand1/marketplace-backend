const API_BASE = "http://127.0.0.1:8000";
const TOKEN_KEY = "marketplace_access_token";

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

function formatApiError(data, fallback) {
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

async function request(path, options = {}) {
  const { method = "GET", body = null, auth = false, query = null } = options;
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
    const token = getToken();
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
      setToken(null);
    }
    throw {
      status: response.status,
      message: formatApiError(data, `خطای سرور (${response.status})`),
    };
  }

  return { status: response.status, data };
}

const api = {
  getToken,
  setToken,

  health: () => request("/health"),

  login: (phone_number) =>
    request("/v1/auth/login", { method: "POST", body: { phone_number } }),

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
