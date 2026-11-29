import { json, listByPrefix, noStore, isAdmin } from '../../lib/shared.js';

function authorised(request, env) { return isAdmin(request, env); }

// GET /api/admin -> pending and approved lists
export async function onRequestGet({ request, env }) {
  const missing = noStore(env); if (missing) { return missing; }
  if (!authorised(request, env)) { return json({ error: 'Wrong key.' }, 401); }
  return json({
    pending: await listByPrefix(env.TESTIMONIALS, 'pending:'),
    approved: await listByPrefix(env.TESTIMONIALS, 'approved:')
  });
}

// POST /api/admin {id, action: approve|reject|remove}
export async function onRequestPost({ request, env }) {
  const missing = noStore(env); if (missing) { return missing; }
  if (!authorised(request, env)) { return json({ error: 'Wrong key.' }, 401); }
  let body; try { body = await request.json(); } catch (e) { return json({ error: 'Invalid request.' }, 400); }
  const id = String(body.id || '').replace(/[^a-z0-9]/gi, '');
  const kv = env.TESTIMONIALS;
  if (body.action === 'approve') {
    const item = await kv.get('pending:' + id, 'json');
    if (!item) { return json({ error: 'Not found.' }, 404); }
    item.approvedAt = new Date().toISOString();
    await kv.put('approved:' + id, JSON.stringify(item));
    await kv.delete('pending:' + id);
  } else if (body.action === 'reject') {
    await kv.delete('pending:' + id);
  } else if (body.action === 'edit') {
    const key = (body.list === 'approved' ? 'approved:' : 'pending:') + id;
    const item = await kv.get(key, 'json');
    if (!item) { return json({ error: 'Not found.' }, 404); }
    const c = (v, max) => String(v == null ? '' : v).replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, max);
    if (body.quote != null) { item.quote = c(body.quote, 3000); }
    if (body.name != null) { item.name = c(body.name, 80); }
    if (body.role != null) { item.role = c(body.role, 200); }
    item.editedAt = new Date().toISOString();
    await kv.put(key, JSON.stringify(item));
  } else if (body.action === 'remove') {
    await kv.delete('approved:' + id);
  } else { return json({ error: 'Unknown action.' }, 400); }
  return json({ ok: true });
}
