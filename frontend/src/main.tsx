import React, { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import './style.css'

type Named = { id: number; name: string }
type Room = Named & { capacity: number }
type Slot = { id: number; day: string; period: number; room: number }
type Lesson = { id: number; group: number; teacher: number; subject: number; quantity: number }
type Entry = { id: number; lesson: number; slot: number }
type Data = { teachers: Named[]; groups: Named[]; subjects: Named[]; rooms: Room[]; slots: Slot[]; lessons: Lesson[]; schedule: Entry[] }
type Session = { username: string; is_editor: boolean }
const empty: Data = { teachers: [], groups: [], subjects: [], rooms: [], slots: [], lessons: [], schedule: [] }
const days = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
const labels: Record<string, string> = { teachers: 'Преподаватели', groups: 'Группы', subjects: 'Дисциплины', rooms: 'Аудитории', slots: 'Слоты', lessons: 'Занятия' }
const paths = Object.keys(empty) as (keyof Data)[]
const name = (items: Named[], id: number) => items.find(item => item.id === id)?.name ?? String(id)
const csrf = () => document.cookie.split('; ').find(x => x.startsWith('csrftoken='))?.split('=')[1] ?? ''

async function api(path: string, method = 'GET', body?: object): Promise<any> {
  const response = await fetch('/api/' + path, {
    method, credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf() },
    body: body === undefined ? undefined : JSON.stringify(body)
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error ?? data.detail ?? Object.entries(data).map(([key, value]) => `${key}: ${value}`).join('; ') ?? 'Ошибка запроса')
  return data
}

function App() {
  const [user, setUser] = useState<Session | null>(null)
  const [data, setData] = useState<Data>(empty)
  const [message, setMessage] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [groupFilter, setGroupFilter] = useState('')
  const [teacherFilter, setTeacherFilter] = useState('')
  const [section, setSection] = useState<keyof Data>('teachers')
  const [fields, setFields] = useState<Record<string, string>>({})
  const [editing, setEditing] = useState<number | null>(null)
  const [manualLesson, setManualLesson] = useState('')
  const [manualSlot, setManualSlot] = useState('')
  const [editingEntry, setEditingEntry] = useState<number | null>(null)
  const load = async () => {
    const values = await Promise.all(paths.map(path => api(path + '/')))
    setData(Object.fromEntries(paths.map((path, i) => [path, values[i]])) as Data)
  }
  useEffect(() => {
    api('csrf/').then(() => api('me/')).then((me: Session) => { setUser(me); return load() }).catch(() => {})
  }, [])
  const run = async (action: () => Promise<unknown>, success = '') => {
    try { await action(); await load(); setMessage(success) } catch (error) { setMessage((error as Error).message) }
  }
  const signIn = async (event: React.FormEvent) => {
    event.preventDefault()
    try {
      await api('csrf/')
      const session = await api('login/', 'POST', { username, password })
      setUser(session); setPassword(''); setMessage(''); await load()
    } catch (error) { setMessage((error as Error).message) }
  }
  const signOut = async () => { await api('logout/', 'POST'); setUser(null); setData(empty) }
  const entries = data.schedule.filter(entry => {
    const lesson = data.lessons.find(item => item.id === entry.lesson)
    return lesson && (!groupFilter || lesson.group === Number(groupFilter)) && (!teacherFilter || lesson.teacher === Number(teacherFilter))
  })
  const save = async (event: React.FormEvent) => {
    event.preventDefault()
    const payload: Record<string, string | number> = {}
    const keys = section === 'rooms' ? ['name', 'capacity'] : section === 'slots' ? ['day', 'period', 'room'] : section === 'lessons' ? ['group', 'teacher', 'subject', 'quantity'] : ['name']
    for (const key of keys) payload[key] = ['capacity', 'period', 'room', 'group', 'teacher', 'subject', 'quantity'].includes(key) ? Number(fields[key]) : fields[key]
    await run(async () => {
      await api(`${section}/${editing ? editing + '/' : ''}`, editing ? 'PATCH' : 'POST', payload)
      setEditing(null); setFields({})
    }, 'Сохранено')
  }
  const options = (key: string) => {
    const source = key === 'group' ? data.groups : key === 'teacher' ? data.teachers : key === 'subject' ? data.subjects : data.rooms
    return <select required value={fields[key] ?? ''} onChange={event => setFields({ ...fields, [key]: event.target.value })}><option value="">Выберите</option>{source.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select>
  }
  const startEdit = (item: Record<string, unknown>) => {
    setEditing(Number(item.id)); setFields(Object.fromEntries(Object.entries(item).map(([key, value]) => [key, String(value)])))
  }
  const show = (key: keyof Data, item: any) => {
    if (key === 'slots') return `${item.day}, ${item.period}-я пара, ${name(data.rooms, item.room)}`
    if (key === 'lessons') return `${name(data.groups, item.group)}: ${name(data.subjects, item.subject)}, ${name(data.teachers, item.teacher)} (${item.quantity})`
    if (key === 'rooms') return `${item.name}, мест: ${item.capacity}`
    return item.name
  }

  if (!user) return <main className="login"><h1>Расписание</h1><form onSubmit={signIn}>
    <label>Логин<input value={username} onChange={e => setUsername(e.target.value)} required /></label>
    <label>Пароль<input type="password" value={password} onChange={e => setPassword(e.target.value)} required /></label>
    <button>Войти</button></form><p className="error">{message}</p></main>

  return <main>
    <header><h1>Расписание</h1><div>{user.username} <button onClick={signOut}>Выйти</button></div></header>
    <div className="toolbar">
      <label>Группа <select value={groupFilter} onChange={e => setGroupFilter(e.target.value)}><option value="">Все</option>{data.groups.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label>Преподаватель <select value={teacherFilter} onChange={e => setTeacherFilter(e.target.value)}><option value="">Все</option>{data.teachers.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <button onClick={() => location.href = `/api/export/pdf/?group=${groupFilter}&teacher=${teacherFilter}`}>PDF</button>
      {user.is_editor && <button onClick={() => run(() => api('generate/', 'POST'), 'Расписание составлено')}>Составить расписание</button>}
    </div>
    <div className="table-wrap"><table className="board"><thead><tr><th>День</th>{Array.from({ length: 8 }, (_, i) => <th key={i}>{i + 1}-я</th>)}</tr></thead><tbody>
      {days.map(day => <tr key={day}><th>{day}</th>{Array.from({ length: 8 }, (_, i) => <td key={i}>{entries.filter(entry => { const slot = data.slots.find(s => s.id === entry.slot); return slot?.day === day && slot.period === i + 1 }).map(entry => {
        const lesson = data.lessons.find(l => l.id === entry.lesson)!
        const slot = data.slots.find(s => s.id === entry.slot)!
        return <div className="cell" key={entry.id}><b>{name(data.subjects, lesson.subject)}</b><br />{name(data.groups, lesson.group)}<br />{name(data.teachers, lesson.teacher)}<br />ауд. {name(data.rooms, slot.room)}{user.is_editor && <><button className="tiny" title="Удалить назначение" onClick={() => run(() => api(`schedule/${entry.id}/`, 'DELETE'))}>×</button><button className="tiny" title="Изменить назначение" onClick={() => { setEditingEntry(entry.id); setManualLesson(String(entry.lesson)); setManualSlot(String(entry.slot)); document.getElementById('manual')?.scrollIntoView() }}>✎</button></>}</div>
      })}</td>)}</tr>)}
    </tbody></table></div>
    <p className="message" role="status">{message}</p>
    {user.is_editor && <>
      <section id="manual"><h2>{editingEntry ? 'Изменить назначение' : 'Назначить вручную'}</h2><div className="toolbar">
        <select value={manualLesson} onChange={e => setManualLesson(e.target.value)}><option value="">Занятие</option>{data.lessons.map(item => <option key={item.id} value={item.id}>{show('lessons', item)}</option>)}</select>
        <select value={manualSlot} onChange={e => setManualSlot(e.target.value)}><option value="">Слот</option>{data.slots.map(item => <option key={item.id} value={item.id}>{show('slots', item)}</option>)}</select>
        <button onClick={() => run(async () => { await api(`schedule/${editingEntry ? editingEntry + '/' : ''}`, editingEntry ? 'PATCH' : 'POST', { lesson: Number(manualLesson), slot: Number(manualSlot) }); setEditingEntry(null); setManualLesson(''); setManualSlot('') }, 'Назначено')}>{editingEntry ? 'Сохранить' : 'Добавить'}</button>
        {editingEntry && <button onClick={() => { setEditingEntry(null); setManualLesson(''); setManualSlot('') }}>Отмена</button>}
      </div></section>
      <section><h2>Исходные данные</h2><nav>{(Object.keys(labels) as (keyof Data)[]).map(key => <button className={section === key ? 'selected' : ''} key={key} onClick={() => { setSection(key); setEditing(null); setFields({}) }}>{labels[key]}</button>)}</nav>
        <ul>{(data[section] as any[]).map(item => <li key={item.id}>{show(section, item)} <span><button onClick={() => startEdit(item)}>Изменить</button><button onClick={() => run(() => api(`${section}/${item.id}/`, 'DELETE'))}>Удалить</button></span></li>)}</ul>
        <form className="edit" onSubmit={save}>
          {['teachers', 'groups', 'subjects', 'rooms'].includes(section) && <label>Название<input required value={fields.name ?? ''} onChange={e => setFields({ ...fields, name: e.target.value })} /></label>}
          {section === 'rooms' && <label>Мест<input required type="number" min="1" value={fields.capacity ?? '30'} onChange={e => setFields({ ...fields, capacity: e.target.value })} /></label>}
          {section === 'slots' && <><label>День<select required value={fields.day ?? ''} onChange={e => setFields({ ...fields, day: e.target.value })}><option value="">Выберите</option>{days.map(day => <option key={day}>{day}</option>)}</select></label><label>Пара<input required type="number" min="1" max="8" value={fields.period ?? ''} onChange={e => setFields({ ...fields, period: e.target.value })} /></label><label>Аудитория{options('room')}</label></>}
          {section === 'lessons' && <><label>Группа{options('group')}</label><label>Преподаватель{options('teacher')}</label><label>Дисциплина{options('subject')}</label><label>Количество пар<input required type="number" min="1" max="10" value={fields.quantity ?? '1'} onChange={e => setFields({ ...fields, quantity: e.target.value })} /></label></>}
          <button>{editing ? 'Сохранить' : 'Добавить'}</button>{editing && <button type="button" onClick={() => { setEditing(null); setFields({}) }}>Отмена</button>}
        </form>
      </section>
    </>}
  </main>
}

createRoot(document.getElementById('root')!).render(<App />)
