import { saveNote } from './api.js';

const $ = (s) => document.querySelector(s);
document.querySelectorAll('[data-pane]').forEach((tab) => {
  tab.onclick = () => ['log', 'archive'].forEach((id) => { document.getElementById(id).hidden = id !== tab.dataset.pane; });
});
$('#add').onclick = () => { $('#note-form').hidden = false; $('#note-form').text.focus(); };
$('#note-form').onsubmit = async (event) => {
  event.preventDefault();
  const form = event.target;
  $('#form-error').textContent = '';
  try {
    const note = await saveNote({ plant: form.plant.value, text: form.text.value });
    const item = document.createElement('li');
    item.textContent = `${note.plant}: ${note.text}`;
    $('#notes').prepend(item);
    form.reset();
    form.hidden = true;
  } catch {
    $('#form-error').textContent = 'Not saved. Check the connection and try again.';
  }
};
