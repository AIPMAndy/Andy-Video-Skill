const search = document.querySelector('#search')
const filters = [...document.querySelectorAll('[data-filter]')]
const cards = [...document.querySelectorAll('.card')]
const reset = document.getElementById('clear')
let category = '-1'
function filter() {
  const term = search.value.trim().toLowerCase()
  let n = 0
  for (const card of cards) {
    const labels = [...card.querySelectorAll('[data-en]')].map((el) => el.dataset.zh + ' ' + el.dataset.en)
    const match =
      (category === '-1' || card.dataset.group === category) &&
      [card.textContent, ...labels].join(' ').toLowerCase().includes(term)
    card.hidden = !match
    if (match) n++
  }
  for (const btn of filters) btn.setAttribute('aria-pressed', String(category === btn.dataset.filter))
  document.getElementById('total').textContent = n + ' / ' + cards.length
  document.getElementById('empty').hidden = n > 0
  reset.hidden = !term && category === '-1'
}
filters.forEach(
  (btn) =>
    (btn.onclick = () => {
      category = btn.dataset.filter
      filter()
    }),
)
search.oninput = filter
reset.onclick = () => {
  category = '-1'
  search.value = ''
  filter()
  search.focus()
}
document.addEventListener('localechange', filter)
filter()
