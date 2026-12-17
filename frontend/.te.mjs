
    import { apiFetch, getToken, isAdmin } from './auth.js';

    const stars = n => "★".repeat(n) + "☆".repeat(5 - n);
    const fmtDate = s => new Date(s).toLocaleDateString("ru-RU");
    const DAY = 86400000;

    let selectedFrom = null, selectedTo = null;
    const roomsCache = {};

    async function loadHotels() {
      const box = document.getElementById("hotels");
      try {
        const resp = await fetch("/api/hotels");
        if (!resp.ok) throw new Error();
        const hotels = await resp.json();
        if (!hotels.length) {
          box.textContent = "Отелей пока нет.";
          return;
        }
        const cards = await Promise.all(hotels.map(async h => {
          try {
            const card = await (await fetch(`/api/hotels/${h.id}`)).json();
            roomsCache[card.id] = card.room_types;
            return card;
          } catch {
            return h;
          }
        }));
        box.innerHTML = cards.map(h => `
          <div class="hotel-card" data-hotel="${h.id}">
            <div class="hotel-top">
              <div class="hotel-photo">${h.main_photo_url ? `<img src="${h.main_photo_url}" alt="">` : "фото отеля"}</div>
              <div class="hotel-info">
                <div class="hotel-name">${h.name}</div>
                <div class="stars">${stars(h.stars)}</div>
                <div class="hotel-desc">${h.description ?? ""}</div>
              </div>
            </div>
            <div class="hotel-actions">
              <button class="btn btn-outline" onclick="toggleRooms(this)">Подробнее</button>
            </div>
            <div class="rooms"></div>
          </div>`).join("");
      } catch {
        box.textContent = "Не удалось загрузить отели. Проверьте, что бекенд запущен.";
      }
    }

    function renderRooms(list) {
      const groups = new Map();
      for (const rt of list) {
        if (!groups.has(rt.category)) groups.set(rt.category, []);
        groups.get(rt.category).push(rt);
      }
      let html = "";
      for (const [catName, group] of groups) {
        html += `<div class="category-title">${catName}</div>`;
        for (const rt of group) {
          const avail = selectedFrom
            ? `<button class="btn btn-sm" onclick="book(${rt.id})">Забронировать</button>`
            : "";
          html += `
            <div class="room-row">
              <div class="room-photo">${rt.photo_url ? `<img src="${rt.photo_url}" alt="">` : "фото номера"}</div>
              <div class="room-main">
                <div class="room-name">${rt.name}</div>
                <div class="room-meta">${rt.description ?? ""} · до ${rt.max_guests} гостя(ей) · номеров: ${rt.quantity}</div>
              </div>
              <div class="room-price">${rt.price.toLocaleString("ru-RU")} ₽/ночь</div>
              <div class="room-avail">${avail}</div>
            </div>`;
        }
      }
      return html;
    }

    async function toggleRooms(btn) {
      const card = btn.closest(".hotel-card");
      const rooms = card.querySelector(".rooms");
      const open = rooms.classList.toggle("open");
      btn.textContent = open ? "Свернуть" : "Подробнее";
      if (!open || rooms.innerHTML) return;
      rooms.textContent = "Загрузка…";
      try {
        const resp = await fetch(`/api/hotels/${card.dataset.hotel}`);
        if (!resp.ok) throw new Error();
        const hotel = await resp.json();
        roomsCache[hotel.id] = hotel.room_types;
        rooms.innerHTML = renderRooms(hotel.room_types);
      } catch {
        rooms.textContent = "Не удалось загрузить номера.";
      }
    }

    async function book(roomTypeId) {
      if (!getToken()) {
        location.href = "login.html";
        return;
      }
      if (isAdmin()) {
        alert("Вы вошли как администратор. Бронировать могут только гостевые аккаунты — выйдите и войдите как гость.");
        return;
      }
      try {
        const resp = await apiFetch("/api/roomrents", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ room_type_id: roomTypeId, from_date: selectedFrom, to_date: selectedTo }),
        });
        if (resp.ok) {
          alert("Бронь создана! Ждите подтверждения от отеля.");
          return;
        }
        if (resp.status === 409) {
          alert("Этот номер занят в выбранные даты.");
          return;
        }
        const body = await resp.json().catch(() => ({}));
        alert(typeof body.detail === "string" ? body.detail : "Не удалось создать бронь.");
      } catch {
        alert("Бекенд недоступен.");
      }
    }

    const fromInput = document.getElementById("date-from");
    const toInput = document.getElementById("date-to");
    const todayStr = new Date().toISOString().slice(0, 10);
    fromInput.min = todayStr;
    toInput.min = todayStr;
    fromInput.addEventListener("change", () => {
      toInput.min = fromInput.value || todayStr;
      if (toInput.value && toInput.value < fromInput.value) toInput.value = "";
    });

    function showDates(form, event) {
      event.preventDefault();
      selectedFrom = fromInput.value;
      selectedTo = toInput.value;
      const nights = Math.round((new Date(selectedTo) - new Date(selectedFrom)) / DAY);
      document.getElementById("search-result").textContent =
        `${fmtDate(selectedFrom)} — ${fmtDate(selectedTo)}, ночей: ${nights}. Нажмите «Забронировать» — занятость проверит система.`;
      for (const card of document.querySelectorAll(".hotel-card")) {
        const rooms = card.querySelector(".rooms");
        if (rooms.classList.contains("open")) rooms.innerHTML = renderRooms(roomsCache[card.dataset.hotel] ?? []);
      }
      return false;
    }

    window.toggleRooms = toggleRooms;
    window.book = book;
    window.showDates = showDates;

    loadHotels();
