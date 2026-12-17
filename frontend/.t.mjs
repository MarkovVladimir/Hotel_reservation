
    import { adminHotels, adminRoomTypes, adminRoomrents, selectHotel } from './admin-data.js';
    import { renderAll } from './admin-charts.js';
    import { apiFetch, clearToken, isAdmin } from './auth.js';

    const tabs = document.querySelectorAll('#tabs .tab');
    tabs.forEach(btn => btn.addEventListener('click', () => {
      tabs.forEach(b => b.classList.toggle('active', b === btn));
      for (const name of ['dashboard', 'hotel', 'room', 'edit', 'hoteledit']) {
        document.getElementById('tab-' + name).hidden = btn.dataset.tab !== name;
      }
    }));
    if (!isAdmin()) {
      document.getElementById('tab-btn-hotel').hidden = true;
      document.getElementById('tab-btn-room').hidden = true;
      document.getElementById('tab-btn-edit').hidden = true;
      document.getElementById('tab-btn-hoteledit').hidden = true;
    }

    const setMsg = (el, text, ok) => {
      el.textContent = text;
      el.className = ok ? 'form-ok' : 'form-error';
    };

    const fillSelect = async (id, url) => {
      try {
        const resp = await apiFetch(url);
        if (!resp.ok) return;
        const items = await resp.json();
        document.getElementById(id).innerHTML =
          items.map(i => `<option value="${i.id}">${i.name}</option>`).join('');
      } catch { }
    };

    fillSelect('rt-hotel', '/api/hotels');
    fillSelect('rt-category', '/api/categories');

    document.getElementById('hotel-form').addEventListener('submit', async event => {
      event.preventDefault();
      const msg = document.getElementById('hotel-msg');
      const data = new FormData(event.target);
      if (!data.get('photo')?.name) data.delete('photo');
      try {
        const resp = await apiFetch('/api/hotels', { method: 'POST', body: data });
        const body = await resp.json();
        if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Ошибка создания отеля');
        setMsg(msg, `Отель «${body.name}» создан (id ${body.id})`, true);
        event.target.reset();
        fillSelect('rt-hotel', '/api/hotels');
      } catch (e) {
        setMsg(msg, e.message, false);
      }
    });

    document.getElementById('roomtype-form').addEventListener('submit', async event => {
      event.preventDefault();
      const msg = document.getElementById('rt-msg');
      const data = new FormData(event.target);
      if (!data.get('photo')?.name) data.delete('photo');
      const hotelId = data.get('hotel_id');
      try {
        const resp = await apiFetch(`/api/hotels/${hotelId}/room_types`, { method: 'POST', body: data });
        const body = await resp.json();
        if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Ошибка создания номера');
        setMsg(msg, `Номер «${body.name}» создан (id ${body.id})`, true);
        event.target.reset();
      } catch (e) {
        setMsg(msg, e.message, false);
      }
    });

    const etHotel = document.getElementById('et-hotel');
    const etType = document.getElementById('et-roomtype');
    let editTypes = [];

    Promise.all([
      fillSelect('et-hotel', '/api/hotels'),
      fillSelect('et-category', '/api/categories'),
    ]).then(loadEditTypes);

    async function loadEditTypes() {
      editTypes = [];
      etType.innerHTML = '<option value="">— загрузка… —</option>';
      try {
        const resp = await apiFetch(`/api/hotels/${etHotel.value}/room_types`);
        if (!resp.ok) throw new Error();
        editTypes = await resp.json();
        etType.innerHTML = editTypes.map(rt => `<option value="${rt.id}">${rt.name}</option>`).join('');
        fillEditForm();
      } catch {
        etType.innerHTML = '<option value="">— нет доступа к отелю или ошибка —</option>';
      }
    }

    function fillEditForm() {
      const rt = editTypes.find(t => t.id === Number(etType.value));
      if (!rt) return;
      document.getElementById('et-name').value = rt.name;
      document.getElementById('et-price').value = rt.price;
      document.getElementById('et-guests').value = rt.max_guests;
      document.getElementById('et-quantity').value = rt.quantity;
      document.getElementById('et-desc').value = rt.description ?? '';
      document.getElementById('et-category').value = String(rt.category_id);
      document.getElementById('et-active').value = String(rt.is_active);
      document.getElementById('et-photo-preview').innerHTML =
        rt.photo_url ? `<img src="${rt.photo_url}" alt="Текущее фото номера">` : '';
    }

    etHotel.addEventListener('change', loadEditTypes);
    etType.addEventListener('change', fillEditForm);

    document.getElementById('edit-form').addEventListener('submit', async event => {
      event.preventDefault();
      const msg = document.getElementById('et-msg');
      const data = new FormData(event.target);
      if (!data.get('photo')?.name) data.delete('photo');
      try {
        const resp = await apiFetch(`/api/room_types/${etType.value}`, { method: 'PATCH', body: data });
        const body = await resp.json();
        if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Ошибка сохранения');
        setMsg(msg, `Номер «${body.name}» обновлён`, true);
        const savedId = etType.value;
        await loadEditTypes();
        if (editTypes.some(t => t.id === Number(savedId))) {
          etType.value = savedId;
          fillEditForm();
        }
      } catch (e) {
        setMsg(msg, e.message, false);
      }
    });

    const heHotel = document.getElementById('he-hotel');

    async function loadHotelEdit() {
      if (!heHotel.value) return;
      try {
        const resp = await apiFetch(`/api/hotels/${heHotel.value}`);
        if (!resp.ok) return;
        const hotel = await resp.json();
        document.getElementById('he-name').value = hotel.name;
        document.getElementById('he-stars').value = String(hotel.stars);
        document.getElementById('he-desc').value = hotel.description ?? '';
        document.getElementById('he-photo-preview').innerHTML =
          hotel.main_photo_url ? `<img src="${hotel.main_photo_url}" alt="Текущее фото отеля">` : '';
      } catch { }
    }

    async function refreshHotelSelects() {
      const keep = heHotel.value;
      await Promise.all(['rt-hotel', 'he-hotel', 'et-hotel'].map(id => fillSelect(id, '/api/hotels')));
      if (keep && [...heHotel.options].some(o => o.value === keep)) heHotel.value = keep;
      await loadEditTypes();
    }

    fillSelect('he-hotel', '/api/hotels').then(loadHotelEdit);
    heHotel.addEventListener('change', loadHotelEdit);

    document.getElementById('hoteledit-form').addEventListener('submit', async event => {
      event.preventDefault();
      const msg = document.getElementById('he-msg');
      const data = new FormData(event.target);
      if (!data.get('photo')?.name) data.delete('photo');
      try {
        const resp = await apiFetch(`/api/hotels/${heHotel.value}`, { method: 'PATCH', body: data });
        const body = await resp.json();
        if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Ошибка сохранения');
        setMsg(msg, `Отель «${body.name}» обновлён`, true);
        await refreshHotelSelects();
        await loadHotelEdit();
      } catch (e) {
        setMsg(msg, e.message, false);
      }
    });

    document.getElementById('he-delete').addEventListener('click', async () => {
      const msg = document.getElementById('he-msg');
      if (!heHotel.value) return;
      const name = heHotel.options[heHotel.selectedIndex]?.textContent ?? '';
      if (!confirm(`Удалить отель «${name}» со всеми номерами и бронями? Это необратимо.`)) return;
      try {
        const resp = await apiFetch(`/api/hotels/${heHotel.value}`, { method: 'DELETE' });
        const body = await resp.json();
        if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Ошибка удаления');
        setMsg(msg, `Отель «${name}» удалён`, true);
        await refreshHotelSelects();
        await loadHotelEdit();
      } catch (e) {
        setMsg(msg, e.message, false);
      }
    });

    document.getElementById('et-delete').addEventListener('click', async () => {
      const msg = document.getElementById('et-msg');
      if (!etType.value) return;
      const name = editTypes.find(t => t.id === Number(etType.value))?.name ?? '';
      if (!confirm(`Удалить номер «${name}»? Если на него есть брони — удаление будет отклонено.`)) return;
      try {
        const resp = await apiFetch(`/api/room_types/${etType.value}`, { method: 'DELETE' });
        const body = await resp.json();
        if (!resp.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Ошибка удаления');
        setMsg(msg, `Номер «${name}» удалён`, true);
        await loadEditTypes();
      } catch (e) {
        setMsg(msg, e.message, false);
      }
    });

    document.querySelector('.admin-bar a').addEventListener('click', clearToken);


    const fmt = n => n.toLocaleString("ru-RU");
    const fmtDate = s => new Date(s).toLocaleDateString("ru-RU");
    const statusNames = { pending: "Ожидает", confirmed: "Подтверждена", cancelled: "Отменена", completed: "Завершена" };

    const switcher = document.getElementById("hotel-switcher");
    switcher.innerHTML = adminHotels.map(h => `<option value="${h.id}">${h.name}</option>`).join("");

    function switchHotel(id) {
      selectHotel(id);
      renderStats();
      renderRents();
      renderTypes();
      renderAll();
    }

    function renderStats() {
      const pending = adminRoomrents.filter(r => r.status === "pending").length;
      const confirmed = adminRoomrents.filter(r => r.status === "confirmed").length;
      const revenue = adminRoomrents
        .filter(r => r.status === "confirmed" || r.status === "completed")
        .reduce((s, r) => s + r.total, 0);
      const rooms = adminRoomTypes.filter(t => t.isActive).length;
      document.getElementById("stat-pending").textContent = pending;
      document.getElementById("stat-confirmed").textContent = confirmed;
      document.getElementById("stat-revenue").textContent = fmt(revenue) + " ₽";
      document.getElementById("stat-rooms").textContent = rooms;
    }

    function renderRents() {
      document.getElementById("rents-body").innerHTML = adminRoomrents.map(r => `
        <tr>
          <td>${r.id}</td>
          <td>${r.guest}<br><span class="room-meta">${r.email}</span></td>
          <td>${r.room}<br><span class="room-meta">${r.category}</span></td>
          <td>${fmtDate(r.from)}</td>
          <td>${fmtDate(r.to)}</td>
          <td class="num">${r.nights}</td>
          <td class="num">${fmt(r.total)} ₽</td>
          <td><span class="badge badge-${r.status}">${statusNames[r.status]}</span></td>
          <td>${r.status === "pending" ? `
            <button class="btn btn-sm" onclick="setStatus(${r.id}, 'confirmed')">Подтвердить</button>
            <button class="btn btn-sm btn-danger" onclick="setStatus(${r.id}, 'cancelled')">Отклонить</button>` : "—"}</td>
        </tr>`).join("");
    }

    function setStatus(id, status) {
      const rent = adminRoomrents.find(r => r.id === id);
      rent.status = status;
      renderRents();
      renderStats();
    }

    function renderTypes() {
      document.getElementById("types-body").innerHTML = adminRoomTypes.map(t => `
        <tr>
          <td>${t.id}</td>
          <td>${t.name}</td>
          <td>${t.category}</td>
          <td class="num">${fmt(t.price)} ₽</td>
          <td class="num">до ${t.maxGuests}</td>
          <td class="num">${t.quantity}</td>
          <td><span class="badge ${t.isActive ? "badge-on" : "badge-off"}">${t.isActive ? "Активен" : "Выключен"}</span></td>
          <td><button class="btn btn-sm btn-outline" onclick="alert('Демо: редактирование номера')">Изменить</button></td>
        </tr>`).join("");
    }

    window.switchHotel = switchHotel;
    window.setStatus = setStatus;

    renderStats();
    renderRents();
    renderTypes();
  