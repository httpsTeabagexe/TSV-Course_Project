const el = id => document.getElementById(id)
const card = el('card')
const filters = el('filters')
const saveButton = el('save')
const statuses = ['Запланирован', 'В работе', 'Завершён']
let editing = null
let cardSession = 0
let listGeneration = 0
let openGeneration = 0
let reportGeneration = 0
const savingSessions = new Set()

for (const form of [card, filters]) {
  for (const status of statuses) form.elements.status.add(new Option(status, status))
}

async function api(path, options) {
  const response = await fetch(path, options)
  if (response.status === 204) return
  const data = await response.json()
  if (!response.ok) {
    const detail = data.detail
    const error = Error(Array.isArray(detail) ? detail.map(i => i.loc.join('.') + ' — ' + i.msg).join('; ') : detail)
    error.status = response.status
    throw error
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

function syncSaveButton() {
  saveButton.disabled = savingSessions.has(cardSession)
}

function showCard(project) {
  cardSession++
  card.reset()
  el('links').replaceChildren()
  editing = project ? {id: project.id, version: project.version} : null
  el('heading').textContent = editing ? 'Редактирование проекта' : 'Новый проект'
  if (project) {
    for (const field of ['title', 'description', 'status']) card.elements[field].value = project[field]
    card.elements.technologies.value = project.technologies.join('\n')
    project.links.forEach(linkRow)
  }
  syncSaveButton()
  card.elements.title.focus()
}

function edit(project) {
  openGeneration++
  showCard(project)
}

async function openProject(id) {
  const version = ++openGeneration
  try {
    const project = await api('/projects/' + id)
    if (version !== openGeneration) return
    showCard(project)
  } catch (error) {
    if (version !== openGeneration) return
    throw error
  }
}

async function list() {
  const version = ++listGeneration
  const query = new URLSearchParams(new FormData(filters))
  if (!query.get('status')) query.delete('status')
  let projects
  try {
    projects = await api('/projects?' + query)
  } catch (error) {
    if (version !== listGeneration) return
    throw error
  }
  if (version !== listGeneration) return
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
    entry.append(button('Изменить', () => run(() => openProject(p.id))),
      button('Удалить', () => run(async () => {
        if (!confirm('Удалить проект «' + p.title + '»?')) return
        await api('/projects/' + p.id, {method: 'DELETE'})
        if (editing?.id === p.id) edit(null)
        await reload()
      })))
    el('list').append(entry)
  }
}

async function report() {
  const version = ++reportGeneration
  let counts
  try {
    counts = await api('/report')
  } catch (error) {
    if (version !== reportGeneration) return
    throw error
  }
  if (version !== reportGeneration) return
  el('counts').textContent = statuses.map(s => s + ': ' + counts[s]).join(' · ')
}

async function reload() { await Promise.all([list(), report()]) }
filters.onsubmit = event => { event.preventDefault(); run(list) }
card.onsubmit = event => {
  event.preventDefault()
  if (savingSessions.has(cardSession)) return
  const session = cardSession
  const openVersion = openGeneration
  const target = editing
  const data = Object.fromEntries(new FormData(card))
  delete data.name
  delete data.url
  data.technologies = data.technologies.split(/[\r\n\v\f\x85\u2028\u2029]+/).map(t => t.trim()).filter(Boolean)
  data.links = Array.from(el('links').children, row => ({
    name: row.querySelector('[name=name]').value, url: row.querySelector('[name=url]').value
  }))
  if (target) data.version = target.version
  savingSessions.add(session)
  syncSaveButton()
  run(async () => {
    try {
      await api(target ? '/projects/' + target.id : '/projects', {
        method: target ? 'PUT' : 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)
      })
    } catch (error) {
      if (error.status === 409) reload().catch(() => {})
      throw error
    } finally {
      savingSessions.delete(session)
      syncSaveButton()
    }
    if (session === cardSession && openVersion === openGeneration) edit(null)
    await reload()
  })
}
el('clear').onclick = () => edit(null)
el('add').onclick = () => linkRow()
el('refresh').onclick = () => run(report)
run(reload)
