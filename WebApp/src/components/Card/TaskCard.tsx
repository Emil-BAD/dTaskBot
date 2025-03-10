import React, { useState } from 'react'
import { 
  PaperAirplaneIcon,
  CurrencyDollarIcon,
  XMarkIcon
} from '@heroicons/react/24/outline'
import { Task } from '../../types'
import Card from './Card'
import WebApp from '@twa-dev/sdk'
import { createPortal } from 'react-dom'

interface TaskCardProps {
  task: Task
  botUsername: string
}

const TaskCard: React.FC<TaskCardProps> = ({ task, botUsername }) => {
  const [showModal, setShowModal] = useState(false)

  const handleTaskClick = () => {
    setShowModal(true)
  }

  const handleApply = () => {
    WebApp.openTelegramLink(`https://t.me/${botUsername}?start=task${task.id}`)
  }

  const formatNumber = (num: number): string => {
    if (num % 1000 === 0) {
      if (num >= 1000000) {
        return `${num / 1000000}M`
      }
      return `${num / 1000}K`
    }
    if (num >= 1000) {
      return new Intl.NumberFormat('ru-RU').format(num)
    }
    return num.toString()
  }

  const formatBudget = () => {
    if (task.budget_from && task.budget_to) {
      return `${formatNumber(task.budget_from)} - ${formatNumber(task.budget_to)} ₽`
    }
    if (task.budget_from) {
      return `от ${formatNumber(task.budget_from)} ₽`
    }
    if (task.budget_to) {
      return `до ${formatNumber(task.budget_to)} ₽`
    }
    return 'Договорная'
  }

  return (
    <>
      <Card>
        <Card.Content>
          <div className="space-y-3 cursor-pointer" onClick={handleTaskClick}>
            {/* Заголовок, автор и бюджет */}
            <div className="flex justify-between items-start gap-2">
              <div className="min-w-0">
                <h2 className="font-bold text-sm truncate">{task.title}</h2>
                <div className="flex items-center gap-1.5 text-xs text-telegram-hint mt-0.5">
                  <span className="truncate">{task.author.full_name}</span>
                  {task.author.country && (
                    <>
                      <span>•</span>
                      <span>{task.author.country === 'NOTRUSSIA' ? 'Не РФ' : 'РФ'}</span>
                    </>
                  )}
                  {task.author.prof_level && (
                    <>
                      <span>•</span>
                      <span>{task.author.prof_level}</span>
                    </>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-1 text-sm font-medium">
                <CurrencyDollarIcon className="w-4 h-4" />
                {formatBudget()}
              </div>
            </div>

            {/* Теги */}
            {task.tags && task.tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {task.tags.map((tag, i) => (
                  <span
                    key={i}
                    className="px-2 py-1 text-xs rounded-full bg-[#50B3FF]/10 text-[#50B3FF]"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}

            {/* Описание */}
            <p className="text-sm text-telegram-text/80 line-clamp-2">
              {task.description}
            </p>

            {/* Статистика и дата */}
            <div className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-3">
                {task.offers_count !== undefined && (
                  <span className="text-telegram-hint flex items-center gap-1">
                    <PaperAirplaneIcon className="w-4 h-4 rotate-90" />
                    {task.offers_count}
                  </span>
                )}
              </div>
              <span className="text-telegram-hint">
                {new Date(task.created_at).toLocaleDateString('ru-RU')}
              </span>
            </div>
          </div>
        </Card.Content>
      </Card>

      {/* Выносим модальное окно в портал или на верхний уровень DOM */}
      {createPortal(
        showModal && (
          <div 
            className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 transition-opacity"
            onClick={(e) => {
              if (e.target === e.currentTarget) {
                setShowModal(false)
              }
            }}
          >
            <div className="w-full bg-telegram-bg rounded-t-xl overflow-hidden max-h-[85vh] flex flex-col transform transition-transform duration-300 ease-out translate-y-0">
              {/* Индикатор для перетаскивания */}
              <div className="w-full flex justify-center p-2">
                <div className="w-8 h-1 bg-telegram-hint/20 rounded-full" />
              </div>

              {/* Заголовок */}
              <div className="flex justify-between items-start px-4 py-2">
                <h2 className="text-lg font-bold">{task.title}</h2>
                <button 
                  onClick={() => setShowModal(false)}
                  className="p-1 hover:bg-telegram-text/10 rounded-lg transition-colors"
                >
                  <XMarkIcon className="w-5 h-5" />
                </button>
              </div>

              {/* Контент с прокруткой */}
              <div className="overflow-y-auto flex-1">
                <div className="px-4 pb-12 space-y-4">
                  {/* Информация о заказчике */}
                  <div>
                    <h3 className="font-medium mb-1"><b>Заказчик</b></h3>
                    <div className="flex items-center gap-2 text-sm">
                      <span>{task.author.full_name}</span>
                      {task.author.country && (
                        <span className="text-telegram-hint">
                          • {task.author.country === 'NOTRUSSIA' ? 'Не РФ' : 'РФ'}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Бюджет и сроки */}
                  <div className="flex gap-4">
                    <div>
                      <h3 className="font-medium mb-1"><b>Бюджет</b></h3>
                      <div className="text-sm">{formatBudget()}</div>
                    </div>
                    <div>
                      <h3 className="font-medium mb-1"><b>Срок выполнения</b></h3>
                      <div className="text-sm">{task.deadline_days} дней</div>
                    </div>
                  </div>

                  {/* Описание */}
                  <div>
                    <h3 className="font-medium mb-1"><b>Описание</b></h3>
                    <p className="text-sm whitespace-pre-wrap">{task.description}</p>
                  </div>

                  {/* Теги */}
                  {task.tags && task.tags.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {task.tags.map((tag, i) => (
                        <span
                          key={i}
                          className="px-2 py-1 text-xs rounded-full bg-[#50B3FF]/10 text-[#50B3FF]"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Кнопка внизу */}
              <div className="px-4 pb-12 py-3 border-t border-telegram-text/10">
                <button
                  onClick={handleApply}
                  className="w-full py-2 bg-telegram-button text-telegram-buttonText rounded-lg text-sm hover:opacity-90 transition-opacity"
                >
                  Откликнуться
                </button>
              </div>
            </div>
          </div>
        ),
        document.body
      )}
    </>
  )
}

export default TaskCard 