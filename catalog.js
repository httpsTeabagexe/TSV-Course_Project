const el = id => document.getElementById(id)
const card = el('card')
const filters = el('filters')
const statuses = ['Запланирован', 'В работе', 'Завершён']
let editing = null

for (const form of [card, filters]) {
  for (const status of statuses) form.elements.status.add(new Option(status, status))
}

async function api(path, options) {
  const response = await fetch(path, options)
  if (response.status === 204) return
  const data = await response.json()
  if (!response.ok) {
    const detail = data.detail
    throw Error(Array.isArray(detail) ? detail.map(i => i.loc.join('.') + ' — ' + i.msg).join('; ') : detail)
  }
  return data
}

function run(action) {
  el('errors').textContent = ''
  action().catch(error => { el('errors').textContent = error.message })
}

function node(tag, text) {
  const element = document.createElement(tag)
  element.textContent = text
  return element
}

function button(text, action) {
  const control = node('button', text)
  control.type = 'button'
  control.onclick = action
  return control
}

function linkRow(link = {name: '', url: ''}) {
  const row = document.createElement('div')
  for (const [key, label] of [['name', 'Имя ссылки'], ['url', 'Адрес ссылки']]) {
    const input = document.createElement('input')
    input.name = key
    input.placeholder = label
    input.setAttribute('aria-label', label)
    input.required = true
    input.value = link[key]
    if (key === 'url') input.type = 'url'
    row.append(input)
  }
  row.append(button('Убрать', () => row.remove()))
  el('links').append(row)
}

function edit(project) {
  card.reset()
  el('links').replaceChildren()
  editing = project?.id ?? null
  el('heading').textContent = editing ? 'Редактирование проекта' : 'Новый проект'
  if (project) {
    for (const field of ['title', 'description', 'status']) card.elements[field].value = project[field]
    card.elements.technologies.value = project.technologies.join('\n')
    project.links.forEach(linkRow)
  }
  card.elements.title.focus()
}

let generation = 0
async function list() {
  const version = ++generation
  const query = new URLSearchParams(new FormData(filters))
  if (!query.get('status')) query.delete('status')
  const projects = await api('/projects?' + query)
  if (version !== generation) return
  el('list').replaceChildren()
  if (!projects.length) el('list').append(node('p', 'Проектов нет'))
  for (const p of projects) {
    const entry = document.createElement('article')
    entry.append(node('h3', p.title), node('p', p.description), node('p', p.status), node('p', p.technologies.join(', ')))
    for (const link of p.links) {
      const anchor = node('a', link.name)
      anchor.href = link.url
      entry.append(anchor, ' ')
    }
    entry.append(button('Изменить', () => run(async () => edit(await api('/projects/' + p.id)))),
      button('Удалить', () => run(async () => {
        if (!confirm('Удалить проект «' + p.title + '»?')) return
        await api('/projects/' + p.id, {method: 'DELETE'})
        if (editing === p.id) edit(null)
        await reload()
      })))
    el('list').append(entry)
  }
}

async function report() {
  const counts = await api('/report')
  el('counts').textContent = statuses.map(s => s + ': ' + counts[s]).join(' · ')
}

async function reload() { await Promise.all([list(), report()]) }
filters.onsubmit = event => { event.preventDefault(); run(list) }
card.onsubmit = event => {
  event.preventDefault()
  run(async () => {
    const data = Object.fromEntries(new FormData(card))
    delete data.name
    delete data.url
    data.technologies = data.technologies.split('\n').map(t => t.trim()).filter(Boolean)
    data.links = Array.from(el('links').children, row => ({
      name: row.querySelector('[name=name]').value, url: row.querySelector('[name=url]').value
    }))
    await api(editing ? '/projects/' + editing : '/projects', {
      method: editing ? 'PUT' : 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
    })
    edit(null)
    await reload()
  })
}
el('clear').onclick = () => edit(null)
el('add').onclick = () => linkRow()
el('refresh').onclick = () => run(report)
run(reload)
