/* Made by Eng. Ahmed Samir. MIT License.
 * Looks at the page as it is drawn now and returns what a careful reviewer would report.
 * It changes nothing. Run it in any browser tool: evaluate the file, then call guidedPageCheck().
 * walk.py runs it for you at each width.
 * Returns {width, fail: [text], look: [text]}.
 */
function guidedPageCheck(options) {
  'use strict'
  const { max = 8 } = options || {}
  const fail = [], look = []
  const root = document.documentElement
  const width = window.innerWidth
  const NATIVE = /[\u0370-\u04ff\u0530-\u07ff\u0900-\u0dff\u0e00-\u0eff\u1100-\u11ff\u1200-\u137f\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]/

  const nameOf = (el) => {
    const id = el.id ? `#${el.id}` : ''
    const cls = typeof el.className === 'string' && el.className.trim() ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : ''
    const text = (el.innerText || el.value || '').replace(/\s+/g, ' ').trim().slice(0, 40)
    return `${el.tagName.toLowerCase()}${id}${cls}${text ? ` "${text}"` : ''}`
  }
  const drawn = (el) => {
    const box = el.getBoundingClientRect()
    if (!box.width || !box.height) return false
    return el.checkVisibility ? el.checkVisibility({ opacityProperty: true, visibilityProperty: true }) : getComputedStyle(el).visibility !== 'hidden'
  }
  const readerOnly = (el) => {
    const box = el.getBoundingClientRect()
    return box.width <= 2 || box.height <= 2 || box.right < -500 || box.bottom < -500
  }
  const note = (list, title, rows) => {
    const unique = [...new Set(rows)]
    if (unique.length) list.push(`${title}: ${unique.slice(0, max).join('; ')}${unique.length > max ? ` +${unique.length - max} more` : ''}`)
  }
  const all = [...document.body.querySelectorAll('*')].filter((el) => !/^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT)$/.test(el.tagName)).slice(0, 6000).filter(drawn)

  // 1. Wider than the screen, and what causes it.
  const scroller = (el) => {
    for (let up = el.parentElement; up && up !== document.body && up !== root; up = up.parentElement) {
      if (/(auto|scroll|hidden|clip)/.test(getComputedStyle(up).overflowX)) return up
    }
    return null
  }
  const over = Math.round(document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth)
  if (over > 1) {
    const wide = all.filter((el) => {
      const box = el.getBoundingClientRect()
      return (box.right > root.clientWidth + 1 || box.left < -1) && !readerOnly(el) && !scroller(el)
    })
    const inner = wide.filter((el) => ![...el.children].some((child) => wide.includes(child) && child.getBoundingClientRect().width >= el.getBoundingClientRect().width - 1))
    const outer = wide.find((el) => el.tagName === 'TABLE') || inner[0] || wide[0]
    fail.push(`the page is ${over}px wider than the ${width}px screen, because of ${outer ? nameOf(outer) : 'an element that was not found'}`)
  }
  const cut = all.filter((el) => {
    const style = getComputedStyle(el)
    return /(hidden|clip)/.test(style.overflowX) && el.scrollWidth > el.clientWidth + 2 && (el.innerText || '').trim() && !readerOnly(el) && !el.title &&
      ![...el.children].some((child) => /(auto|scroll)/.test(getComputedStyle(child).overflowX))
  })
  note(look, 'text or content is cut off', cut.map(nameOf))

  // 2. Values that were never meant for a person.
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  const texts = []
  for (let node = walker.nextNode(); node && texts.length < 8000; node = walker.nextNode()) {
    const text = node.data.replace(/\s+/g, ' ').trim(), el = node.parentElement
    if (text && el && !/^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT|CODE|PRE|TEXTAREA)$/.test(el.tagName) && drawn(el)) texts.push({ text, el })
  }
  note(fail, 'raw value on screen', texts.filter(({ text }) => /\bundefined\b|\bNaN\b|\[object \w+\]|Invalid Date|\{\{[^}]*\}\}|\$\{[^}]*\}|^null$|: null\b|\bnull\s*$/.test(text) ||
    /^[a-z][\w-]*(\.[a-z][\w-]*){1,}$/i.test(text) && !/\.(com|org|net|io|dev|app|js|ts|css|html|json|md|pdf|csv|png|jpe?g|test)$/i.test(text) && !/^\d/.test(text) && /[a-z]\.[a-z]/.test(text))
    .map(({ text }) => `"${text.slice(0, 50)}"`))

  note(look, 'date or code split over two lines', texts.filter(({ text, el }) => {
    if (!/^(?=.*\d)[\w./:-]{3,16}$/.test(text) || el.childNodes.length !== 1) return false
    const range = document.createRange()
    range.selectNodeContents(el)
    return new Set([...range.getClientRects()].map((box) => Math.round(box.top))).size > 1
  }).map(({ text }) => text))

  // 3. Language and direction.
  const native = texts.filter(({ text }) => NATIVE.test(text))
  const latin = texts.filter(({ text }) => !NATIVE.test(text) && /[A-Za-z]{2}/.test(text))
  const right = native.filter(({ text }) => /[\u0590-\u08ff]/.test(text))
  const lang = root.lang.toLowerCase()
  if (!lang) look.push('the page has no lang attribute')
  if (right.length > latin.length && getComputedStyle(document.body).direction !== 'rtl') fail.push('most text reads from right to left, but the page direction is left to right')
  if (native.length >= 5 && native.length > latin.length * 1.5) {
    if (/^en/.test(lang)) look.push(`the page says lang="${root.lang}", but most text is in another script`)
    note(look, 'Latin text on this page', latin.filter(({ el, text }) => !el.closest('[lang="en"],[translate="no"],code') && !/^[\w.+-]+@|^https?:|^[A-Z0-9 ._/:#-]+$|^[A-Z]{1,4}-?\d+/.test(text)).map(({ text }) => `"${text.slice(0, 40)}"`))
  }

  // 4. Controls a person must be able to name and hit.
  const labelOf = (el) => (el.getAttribute('aria-label') || (el.getAttribute('aria-labelledby') || '').split(/\s+/).map((id) => document.getElementById(id)?.textContent || '').join(' ') ||
    [...(el.labels || [])].map((l) => l.textContent).join(' ') || el.innerText || el.title || el.placeholder || (/^(submit|button|reset)$/.test(el.type) ? el.value : '') ||
    [...el.querySelectorAll('img[alt],svg title')].map((x) => x.alt || x.textContent).join(' ') || '').trim()
  const controls = all.filter((el) => el.matches('button,a[href],input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=tab],[role=checkbox],[role=switch],[role=menuitem]'))
  note(fail, 'control without a name', controls.filter((el) => !labelOf(el)).map(nameOf))
  note(look, 'field named only by its placeholder', controls.filter((el) => el.placeholder && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby') && !(el.labels || []).length).map(nameOf))
  note(look, 'target smaller than 24 by 24', controls.filter((el) => {
    const box = el.getBoundingClientRect()
    if (box.width >= 24 && box.height >= 24 || readerOnly(el) || (el.labels || []).length) return false
    if (el.tagName === 'A' && getComputedStyle(el).display === 'inline') return false
    const x = box.left + box.width / 2, y = box.top + box.height / 2
    return controls.some((other) => {
      if (other === el || other.contains(el) || el.contains(other)) return false
      const b = other.getBoundingClientRect()
      const dx = Math.max(b.left - x, 0, x - b.right), dy = Math.max(b.top - y, 0, y - b.bottom)
      return Math.hypot(dx, dy) < 12
    })
  }).map(nameOf))
  note(look, 'picture without alt text', all.filter((el) => el.tagName === 'IMG' && !el.hasAttribute('alt')).map((el) => el.src.split('/').pop().slice(0, 40)))
  note(look, 'picture that did not load', all.filter((el) => el.tagName === 'IMG' && el.complete && !el.naturalWidth && el.src).map((el) => el.src.split('/').pop().slice(0, 40)))
  const ids = {}
  document.querySelectorAll('[id]').forEach((el) => { ids[el.id] = (ids[el.id] || 0) + 1 })
  note(fail, 'one id used twice', Object.keys(ids).filter((id) => id && ids[id] > 1))

  // 5. Text that is hard to read.
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = 1
  const pen = canvas.getContext('2d', { willReadFrequently: true })
  const seen = {}
  const rgba = (color) => {
    if (!seen[color]) {
      pen.clearRect(0, 0, 1, 1)
      pen.fillStyle = color
      pen.fillRect(0, 0, 1, 1)
      const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data
      seen[color] = [r, g, b, a / 255]
    }
    return seen[color]
  }
  const behind = (el) => {
    const layers = []
    for (let up = el; up; up = up.parentElement) {
      const style = getComputedStyle(up)
      if (style.backgroundImage !== 'none' || +style.opacity < 1) return null
      const color = rgba(style.backgroundColor)
      if (color[3] > 0) layers.push(color)
      if (color[3] === 1) break
    }
    return layers.reverse().reduce((under, [r, g, b, a]) => [r * a + under[0] * (1 - a), g * a + under[1] * (1 - a), b * a + under[2] * (1 - a)], [255, 255, 255])
  }
  const light = ([r, g, b]) => [r, g, b].map((v) => v / 255).map((v) => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0)
  const weak = []
  for (const { text, el } of texts.slice(0, 1500)) {
    const style = getComputedStyle(el), back = behind(el)
    if (!back || el.closest('[disabled],[aria-disabled=true]') || readerOnly(el)) continue
    const [r, g, b, a] = rgba(style.color)
    const front = [r * a + back[0] * (1 - a), g * a + back[1] * (1 - a), b * a + back[2] * (1 - a)]
    const [hi, lo] = [light(front), light(back)].sort((x, y) => y - x)
    const ratio = (hi + 0.05) / (lo + 0.05), size = parseFloat(style.fontSize)
    const needed = size >= 24 || size >= 18.66 && +style.fontWeight >= 700 ? 3 : 4.5
    if (ratio < needed - 0.05) weak.push(`"${text.slice(0, 30)}" ${ratio.toFixed(1)}:1, needs ${needed}`)
  }
  note(look, 'low contrast', weak)

  return { width, fail, look }
}
if (typeof module !== 'undefined') module.exports = { guidedPageCheck }
