const $ = (id) => document.getElementById(id);
const shop = JSON.parse(localStorage.getItem('shop') || '{"name":"","products":[],"labels":0}');
const save = () => { localStorage.setItem('shop', JSON.stringify(shop)); render(); };
function render() {
  $('shop-name').textContent = shop.name || 'My shop';
  $('products').replaceChildren(...shop.products.map((p) => Object.assign(document.createElement('li'), { textContent: p })));
  $('label-note').textContent = shop.labels ? `${shop.labels} printed` : '';
}
$('save-name').onclick = () => { shop.name = $('name').value.trim(); save(); };
$('add-product').onclick = () => { if ($('product').value.trim()) { shop.products.push($('product').value.trim()); $('product').value = ''; save(); } };
$('print-label').onclick = () => { shop.labels += 1; save(); };
render();
