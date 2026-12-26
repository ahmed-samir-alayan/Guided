const $ = (id) => document.getElementById(id);
const form = $('item-form');

$('log').onclick = () => { form.hidden = false; form.what.focus(); };
$('cancel').onclick = () => { form.reset(); form.hidden = true; $('problem').textContent = ''; };

form.onsubmit = (event) => {
  event.preventDefault();
  const { what, where } = Object.fromEntries(new FormData(form));
  if (!what.trim() || !where.trim()) { $('problem').textContent = 'Fill in both boxes.'; return; }
  $('problem').textContent = '';
  $('save').disabled = true;
  sendItem({ what, where }).then((item) => {
    const row = document.createElement('li');
    row.textContent = `${item.what}, ${item.where}`;
    $('items').prepend(row);
    form.reset();
    form.hidden = true;
  }, () => { $('problem').textContent = 'Not saved. Try again.'; }).finally(() => { $('save').disabled = false; });
};

// Stands in for the server.
function sendItem(item) {
  return new Promise((done) => { setTimeout(() => done(item), 600); });
}
