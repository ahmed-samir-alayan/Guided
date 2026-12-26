export const bus = new EventTarget();
let uploads = 0;

// Fires upload-start, then upload-ok or upload-failed, each with the same detail.id.
export async function upload(notes) {
  const id = ++uploads;
  const tell = (type) => bus.dispatchEvent(new CustomEvent(type, { detail: { id } }));
  tell('upload-start');
  const response = await fetch('/api/notes', { method: 'POST', body: JSON.stringify(notes) }).catch(() => null);
  tell(response?.ok ? 'upload-ok' : 'upload-failed');
}
