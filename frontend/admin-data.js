import { apiFetch } from './auth.js';

const DAY = 86400000;

export let adminHotels = [];
export let adminRoomTypes = [];
export let adminRoomrents = [];
export let adminRoomBlocks = [];

const toDay = iso => new Date(iso + 'T00:00:00');

export async function loadHotels() {
  try {
    const resp = await apiFetch('/api/hotels');
    adminHotels = resp.ok ? await resp.json() : [];
  } catch {
    adminHotels = [];
  }
  return adminHotels;
}

function normalizeRent(r, typesById) {
  const type = typesById.get(r.room_type_id);
  const nights = Math.max(1, Math.round((toDay(r.to_date) - toDay(r.from_date)) / DAY));
  return {
    id: r.id,
    typeId: r.room_type_id,
    guest: r.user_name ?? '—',
    email: r.user_email ?? '',
    room: r.room_type ?? '',
    category: type?.category ?? '',
    from: toDay(r.from_date),
    to: toDay(r.to_date),
    nights,
    total: Number(r.total_price),
    status: r.status,
  };
}

export async function selectHotel(id) {
  try {
    const [typesR, rentsR, blocksR] = await Promise.all([
      apiFetch(`/api/hotels/${id}/room_types`),
      apiFetch(`/api/hotels/${id}/roomrents`),
      apiFetch(`/api/hotels/${id}/room_blocks`),
    ]);
    if ([typesR, rentsR, blocksR].some(r => r.status === 403)) {
      adminRoomTypes = []; adminRoomrents = []; adminRoomBlocks = [];
      return 'noAccess';
    }
    if (!typesR.ok || !rentsR.ok || !blocksR.ok) throw new Error('bad response');
    const [types, rents, blocks] = await Promise.all([typesR.json(), rentsR.json(), blocksR.json()]);

    adminRoomTypes = types.map(t => ({
      id: t.id,
      name: t.name,
      category: t.category ?? '',
      price: Number(t.price),
      maxGuests: t.max_guests,
      quantity: t.quantity,
      isActive: t.is_active,
    }));
    const typesById = new Map(adminRoomTypes.map(t => [t.id, t]));
    adminRoomrents = rents.map(r => normalizeRent(r, typesById));
    adminRoomBlocks = blocks.map(b => ({
      id: b.id,
      typeId: b.room_type_id,
      from: toDay(b.from_date),
      to: toDay(b.to_date),
      reason: b.reason,
    }));
    return 'ok';
  } catch {
    adminRoomTypes = []; adminRoomrents = []; adminRoomBlocks = [];
    return 'error';
  }
}