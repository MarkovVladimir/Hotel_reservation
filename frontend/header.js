import headerHtml from './header.html?raw';
import { apiFetch, clearToken, getToken, isAdmin } from './auth.js';

const mount = document.getElementById('site-header');
let applyNavState = () => {};
if (mount) {
  mount.innerHTML = headerHtml;
  const current = location.pathname.split('/').pop() || 'index.html';
  const navLinks = mount.querySelectorAll('nav a');
  applyNavState = () => {
    const logged = !!getToken();
    const admin = isAdmin();
    navLinks.forEach(a => {
      const pages = (a.dataset.page || '').split(' ');
      a.classList.toggle('active', pages.includes(current));
      a.style.display =
        (pages.includes('login.html') && logged) ||
        (pages.includes('admin-login.html') && logged && !admin) ||
        (pages.includes('account.html') && (!logged || admin))
          ? 'none'
          : '';
    });
  };
  applyNavState();
}

if (getToken()) {
  (async () => {
    const box = document.getElementById('user-box');
    if (!box) return;
    try {
      const resp = await apiFetch(isAdmin() ? '/api/admin/me' : '/api/users/me');
      if (!resp.ok) {
        clearToken();
        applyNavState();
        return;
      }
      const me = await resp.json();
      box.innerHTML = '<span class="user-name"></span><a href="#" id="logout-link">Выйти</a>';
      box.querySelector('.user-name').textContent = `Вы вошли как ${me.name ?? me.email}`;
      box.querySelector('#logout-link').addEventListener('click', event => {
        event.preventDefault();
        clearToken();
        location.href = 'index.html';
      });
    } catch {
    }
  })();
}