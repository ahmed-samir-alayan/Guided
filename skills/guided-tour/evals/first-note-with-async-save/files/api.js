// The real service can be slow and can fail. Add ?fail to the address to make the first save fail.
let willFail = new URLSearchParams(location.search).has('fail');
export async function saveNote(note) {
  await new Promise((done) => { setTimeout(done, 700); });
  if (willFail) { willFail = false; throw new Error('offline'); }
  return note;
}
