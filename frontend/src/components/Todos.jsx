import { translateDemoTodo, useT } from '../i18n'

export function Todos({ todos }) {
  const { t, lang } = useT()
  if (todos.length === 0) return null
  return (
    <section className="bg-white border border-zinc-200 rounded-2xl shadow-sm overflow-hidden">
      <div className="px-6 py-4 border-b border-zinc-100">
        <h2 className="font-semibold text-zinc-900 flex items-center gap-2">
          <span>✅</span> {t('todos.title')}
        </h2>
      </div>
      <ul className="divide-y divide-zinc-100">
        {todos.map((todo, i) => (
          <li key={i} className="px-6 py-3 flex items-start gap-3 text-sm">
            <span className="text-zinc-300 mt-0.5">○</span>
            <span className="flex-1 text-zinc-700">{translateDemoTodo(todo.text, lang)}</span>
            <span className="text-xs text-zinc-400">{todo.source}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
