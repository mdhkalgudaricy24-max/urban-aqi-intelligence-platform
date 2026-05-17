// frontend/src/components/AdvisoryChat.jsx
import { useState, useEffect, useRef } from 'react'
import { Send, Bot, User, Loader, Wifi, WifiOff, Cpu } from 'lucide-react'
import { sendAdvisoryMessage, fetchAdvisoryStatus } from '../api/client.js'

// ── Suggested starter prompts ────────────────────────────────────────────────
const SUGGESTED = [
  'What actions should be taken at current AQI levels?',
  'School advisory for children today?',
  'Industrial emission controls for Peenya?',
  'What is causing high AQI near Silk Board?',
  'Emergency protocol for AQI above 300?',
  'How does AQI affect elderly citizens?',
]

// ── Tier badge ────────────────────────────────────────────────────────────────
function TierBadge({ status }) {
  if (!status) return null
  const { active_tier, ollama_available, openai_available } = status

  let bg = 'bg-slate-100 text-slate-600'
  let icon = <Cpu className="w-3 h-3" />

  if (ollama_available) {
    bg   = 'bg-emerald-50 text-emerald-700 border border-emerald-200'
    icon = <Cpu className="w-3 h-3 text-emerald-500" />
  } else if (openai_available) {
    bg   = 'bg-blue-50 text-blue-700 border border-blue-200'
    icon = <Wifi className="w-3 h-3 text-blue-500" />
  } else {
    bg   = 'bg-amber-50 text-amber-700 border border-amber-200'
    icon = <WifiOff className="w-3 h-3 text-amber-500" />
  }

  return (
    <span className={`inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full ${bg}`}>
      {icon}
      {active_tier}
    </span>
  )
}

// ── Simple markdown → HTML (bold, inline code, line breaks) ──────────────────
function RenderMarkdown({ text }) {
  const html = text
    .replace(/\*\*(.+?)\*\*/g,   '<strong>$1</strong>')
    .replace(/`(.+?)`/g,         '<code class="bg-slate-100 px-1 rounded text-[11px] font-mono">$1</code>')
    .replace(/^#{1,3} (.+)$/gm,  '<p class="font-semibold text-slate-800 mt-2">$1</p>')
    .replace(/\n\n/g,             '<br/><br/>')
    .replace(/\n/g,               '<br/>')
    // Table rows
    .replace(/\|(.+)\|/g, (m, content) => {
      const cols = content.split('|').map(c => `<td class="px-2 py-0.5">${c.trim()}</td>`).join('')
      return `<tr>${cols}</tr>`
    })
  return (
    <div
      className="text-xs text-slate-700 leading-relaxed"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}

// ── Message bubble ────────────────────────────────────────────────────────────
function MessageBubble({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex gap-2 ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* Avatar */}
      <div
        className={`w-7 h-7 rounded-full shrink-0 flex items-center justify-center
                    ${isUser ? 'bg-blue-500' : 'bg-emerald-600'}`}
      >
        {isUser
          ? <User className="w-3.5 h-3.5 text-white" />
          : <Bot  className="w-3.5 h-3.5 text-white" />
        }
      </div>

      {/* Bubble */}
      <div
        className={`max-w-[85%] rounded-xl px-3 py-2 shadow-sm
          ${isUser
            ? 'bg-blue-500 text-white rounded-tr-sm'
            : 'bg-slate-50 border border-slate-200 rounded-tl-sm'
          }`}
      >
        {isUser ? (
          <p className="text-xs text-white">{msg.content}</p>
        ) : (
          <>
            <RenderMarkdown text={msg.content} />
            {msg.mode && (
              <p className="text-[9px] text-slate-400 mt-1.5">
                via {msg.mode}
                {msg.context_aqi && ` · AQI ${msg.context_aqi?.toFixed(1)}`}
              </p>
            )}
          </>
        )}
      </div>
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────
export default function AdvisoryChat({ activeSensor }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        '👋 I\'m your **CPCB Air Quality Policy Advisor**.\n\n' +
        'Ask me about:\n• Current AQI actions\n• School/elderly advisories\n' +
        '• Industrial controls\n• Emergency protocols\n• Forecast interpretation\n\n' +
        'I have access to real-time sensor data from all Bengaluru stations.',
    },
  ])
  const [input,      setInput]      = useState('')
  const [sending,    setSending]    = useState(false)
  const [aiStatus,   setAiStatus]   = useState(null)
  const [showSuggested, setShowSuggested] = useState(true)

  const bottomRef = useRef(null)

  // Fetch AI tier status on mount
  useEffect(() => {
    fetchAdvisoryStatus()
      .then(r  => setAiStatus(r.data))
      .catch(() => {})
  }, [])

  // Auto-scroll to bottom on new message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const sendMessage = async (text) => {
    const query = (text ?? input).trim()
    if (!query) return

    setInput('')
    setShowSuggested(false)
    setMessages(prev => [...prev, { role: 'user', content: query }])
    setSending(true)

    try {
      const res  = await sendAdvisoryMessage(query, activeSensor)
      const data = res.data
      setMessages(prev => [
        ...prev,
        {
          role:        'assistant',
          content:     data.response,
          mode:        data.mode,
          context_aqi: data.context_aqi,
        },
      ])
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          role:    'assistant',
          content: '⚠ Sorry, the advisory service is currently unavailable. Ensure the backend is running at http://127.0.0.1:8000.',
        },
      ])
    } finally {
      setSending(false)
    }
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  return (
    <>
      {/* Header */}
      <div className="px-4 py-3 border-b border-slate-100 shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 bg-emerald-600 rounded-full flex items-center justify-center">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <div>
              <p className="text-xs font-semibold text-slate-800">AQI Policy Advisor</p>
              <p className="text-[10px] text-slate-400">CPCB + AI Powered</p>
            </div>
          </div>
          <TierBadge status={aiStatus} />
        </div>
      </div>

      {/* Messages area */}
      <div className="flex-1 overflow-y-auto px-3 py-3 space-y-3">
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} />
        ))}

        {/* Suggested prompts */}
        {showSuggested && (
          <div className="space-y-1.5 pt-1">
            <p className="text-[10px] text-slate-400 px-1">Suggested queries:</p>
            {SUGGESTED.slice(0, 4).map((s, i) => (
              <button
                key={i}
                onClick={() => sendMessage(s)}
                className="w-full text-left text-[11px] text-blue-600 hover:text-blue-800
                           bg-blue-50 hover:bg-blue-100 border border-blue-100
                           rounded-lg px-3 py-1.5 transition-colors"
              >
                {s}
              </button>
            ))}
          </div>
        )}

        {/* Typing indicator */}
        {sending && (
          <div className="flex gap-2 items-start">
            <div className="w-7 h-7 rounded-full bg-emerald-600 flex items-center justify-center shrink-0">
              <Bot className="w-3.5 h-3.5 text-white" />
            </div>
            <div className="bg-slate-100 rounded-xl rounded-tl-sm px-4 py-3 flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0ms]" />
              <div className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:150ms]" />
              <div className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:300ms]" />
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input bar */}
      <div className="px-3 pb-3 pt-2 border-t border-slate-100 shrink-0">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            rows={2}
            placeholder="Ask about air quality policy…"
            className="flex-1 resize-none text-xs border border-slate-200 rounded-xl px-3 py-2
                       text-slate-700 placeholder-slate-400 focus:outline-none
                       focus:ring-2 focus:ring-emerald-300 focus:border-emerald-300"
            disabled={sending}
          />
          <button
            onClick={() => sendMessage()}
            disabled={sending || !input.trim()}
            className="w-9 h-9 self-end mb-0.5 bg-emerald-600 hover:bg-emerald-500
                       disabled:bg-slate-200 rounded-xl flex items-center justify-center
                       transition-colors shrink-0"
          >
            {sending
              ? <Loader className="w-4 h-4 text-slate-400 animate-spin" />
              : <Send  className="w-4 h-4 text-white" />
            }
          </button>
        </div>
        {aiStatus && (
          <p className="text-[9px] text-slate-400 mt-1.5 text-center">
            {aiStatus.ollama_available
              ? `🟢 Ollama running · model: ${aiStatus.ollama_model}`
              : aiStatus.openai_available
                ? '🔵 OpenAI GPT-4o active'
                : '🟡 Rule-based CPCB mode · start Ollama for AI responses'
            }
          </p>
        )}
      </div>
    </>
  )
}
