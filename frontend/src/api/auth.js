/**
 * Authentication API calls.
 */

import client from "./client.js";

export async function register({ username, email, password, passwordConfirm, firstName }) {
  const res = await client.post("/auth/register/", {
    username,
    email,
    password,
    password_confirm: passwordConfirm,
    first_name: firstName,
  });
  return res.data;
}

export async function login({ username, password }) {
  const res = await client.post("/auth/login/", { username, password });
  const { access, refresh } = res.data;
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
  return res.data;
}

export async function logout() {
  const refresh = localStorage.getItem("refresh_token");
  try {
    if (refresh && localStorage.getItem("access_token")) {
      await client.post("/auth/logout/", { refresh });
    }
  } catch {
    // Always clear client tokens even if server blacklist call fails/expires
  } finally {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
  }
}

export async function getProfile() {
  const res = await client.get("/auth/me/");
  return res.data;
}

export async function changePassword({ oldPassword, newPassword, newPasswordConfirm }) {
  const refresh = localStorage.getItem("refresh_token");
  const payload = {
    old_password: oldPassword,
    new_password: newPassword,
    new_password_confirm: newPasswordConfirm,
  };
  if (refresh) payload.refresh = refresh;
  const res = await client.post("/auth/password/change/", payload);
  return res.data;
}

export async function requestPasswordReset(email) {
  const res = await client.post("/auth/password/reset/", { email });
  return res.data;
}

export async function confirmPasswordReset({ uid, token, newPassword, newPasswordConfirm }) {
  const res = await client.post("/auth/password/reset/confirm/", {
    uid,
    token,
    new_password: newPassword,
    new_password_confirm: newPasswordConfirm,
  });
  return res.data;
}

export async function exportAccountData() {
  const res = await client.get("/auth/export/");
  return res.data;
}

export async function deleteAccount(password) {
  const res = await client.delete("/auth/account/", { data: { password } });
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  return res.data;
}

export async function submitFeedback({ category, message, page }) {
  const res = await client.post("/auth/feedback/", { category, message, page });
  return res.data;
}

export function isAuthenticated() {
  return !!localStorage.getItem("access_token");
}
