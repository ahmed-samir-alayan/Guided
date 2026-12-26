const $ = (id) => document.getElementById(id);
const tools = ['Ladder · A1', 'Hand drill · B2', 'Wheelbarrow · yard'];
const draw = () => $('tools').replaceChildren(...tools.map((t) => Object.assign(document.createElement('li'), { textContent: t })));
$('new').onclick = () => { $('form').hidden = false; $('form').elements.name.focus(); };
$('cancel').onclick = () => { $('form').hidden = true; };
$('form').onsubmit = (e) => {
  e.preventDefault();
  const { name, shelf } = e.target.elements;
  setTimeout(() => { tools.push(`${name.value} · ${shelf.value}`); e.target.reset(); e.target.hidden = true; draw(); }, 500);
};
draw();
