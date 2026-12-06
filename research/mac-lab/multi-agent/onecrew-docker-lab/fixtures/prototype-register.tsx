/* @jsxRuntime classic */
/* @jsx h */
/* @jsxFrag Fragment */
import type { On, ToolUseSummary } from 'claude-code'

const pane = 'onecrew-trao-doi'
const maxJournalBytes = 3 * 1024 * 1024
const pageSize = 8
type Mark = { at: string; order: number }
type Notice = Mark & { agent: string; status: string; text: string }
type Moment = { key: string; role: string; number: number; give: boolean; text: string; mark?: Mark }
type Run = { role: string; number: number; status: string; give: Moment; reply?: Moment }

function indexJournal(text: string, session: string) {
  const starts = new Map<string, Mark>()
  const ends = new Map<string, Mark>()
  const notices = new Map<string, Notice>()
  const handbacks = new Map<string, Mark & { text: string }>()
  for (const [order, line] of text.split('\n').entries()) {
    if (!line.includes('"tool_use"') && !line.includes('"tool_result"') && !line.includes('queued_command')) continue
    let row
    try { row = JSON.parse(line) } catch { continue }
    if (row.sessionId !== session || row.isSidechain) continue
    const mark = { at: String(row.timestamp || ''), order }
    const blocks = row.message?.content
    if (Array.isArray(blocks) && (row.type === 'assistant' || row.type === 'user')) {
      for (const block of blocks) {
        if (row.type === 'assistant' && block.type === 'tool_use' && ['Agent', 'Task'].includes(block.name)) starts.set(block.id, mark)
        if (row.type === 'user' && block.type === 'tool_result' && row.toolUseResult?.status === 'completed') ends.set(block.tool_use_id, mark)
      }
    }
    const a = row.attachment
    const origin = a?.origin
    if (row.type === 'attachment' && a?.type === 'queued_command' && origin?.kind === 'peer' &&
        origin.handback === true && typeof origin.senderTaskId === 'string' && origin.from === origin.senderTaskId &&
        typeof origin.handbackToolUseId === 'string' && typeof origin.handbackReportText === 'string' &&
        origin.handbackReportText.trim()) {
      handbacks.set(origin.senderTaskId, { ...mark, text: origin.handbackReportText })
    }
    if (row.type !== 'attachment' || a?.type !== 'queued_command' || a.origin?.kind !== 'task-notification' ||
        a.origin?.producer !== 'session-task' || typeof a.prompt !== 'string') continue
    const body = a.prompt.trim()
    if (!body.startsWith('<task-notification>')) continue
    const header = body.split('<result>', 1)[0]
    const id = /<tool-use-id>([^<]+)<\/tool-use-id>/.exec(header)?.[1]
    const agent = /<task-id>([^<]+)<\/task-id>/.exec(header)?.[1]
    const status = /<status>([^<]+)<\/status>/.exec(header)?.[1]
    const begin = body.indexOf('<result>')
    const end = body.lastIndexOf('</result>')
    const reply = begin >= 0 && end > begin ? body.slice(begin + '<result>'.length, end) : ''
    if (id && agent && status) notices.set(id, { ...mark, agent, status, text: reply?.trim() || '' })
  }
  return { starts, ends, notices, handbacks }
}

function project(calls: ToolUseSummary[], journal: ReturnType<typeof indexJournal>) {
  const counts = new Map<string, number>()
  return calls.map((call): Run => {
    const id = call.tool_use_id
    const role = String(call.input.subagent_type || 'agent')
    const number = (counts.get(role) || 0) + 1
    counts.set(role, number)
    const give = { role, number, give: true, key: id + '-give', text: String(call.input.prompt || ''), mark: journal.starts.get(id) }
    const result = call.result as { status?: string; content?: { type: string; text?: string }[] } | undefined
    const candidate = journal.notices.get(id)
    const notice = candidate && candidate.agent === call.agentId ? candidate : undefined
    const handback = call.agentId ? journal.handbacks.get(call.agentId) : undefined
    const receiptOnly = notice?.text?.trim().startsWith("This agent's report was delivered to you as a message from ") &&
      notice.text.includes('SubagentHandback call')
    let response = ''
    if (!call.isError && handback) response = handback.text
    else if (!call.isError && notice?.status === 'completed' && !receiptOnly) response = notice.text
    else if (!call.isError && !notice && result?.status === 'completed' && Array.isArray(result.content)) {
      response = result.content.filter(b => b.type === 'text' && typeof b.text === 'string')
        .map(b => b.text!.replace(/<tools-used-before-summary>[\s\S]*?<\/tools-used-before-summary>/g, '').trim())
        .filter(Boolean).join('\n\n')
    }
    const reply = response ? { role, number, give: false, key: id + '-reply', text: response, mark: handback || notice || journal.ends.get(id) } : undefined
    const status = reply ? 'Đã trả' : call.isError ? 'Lỗi khi gọi' :
      receiptOnly ? 'Đã gửi báo cáo · chưa đọc được nội dung' :
      notice && notice.status !== 'completed' ? 'Trạng thái: ' + notice.status : 'Chưa thấy lời trả'
    return { role, number, give, reply, status }
  })
}

function clock(mark?: Mark) {
  const ms = mark?.at ? Date.parse(mark.at) : NaN
  return Number.isFinite(ms) ? new Date(ms + 7 * 3600000).toISOString().slice(11, 19) : '—'
}

function excerpt(message: string, max: number) {
  const flat = message.trim().split(/\n\s*\n/, 1)[0].replace(/[\u0060*]/g, '').replace(/\s+/g, ' ').trim()
  return flat.length > max ? flat.slice(0, max - 1).trimEnd() + '…' : flat
}

export function register(on: On) {
  let session = ''
  let runs: Run[] = []
  let activeRole = ''
  let page = 0
  let opened = new Set<string>()
  let note = ''

  function select(role: string) {
    activeRole = role
    opened = new Set()
    page = 0
    const matching = runs.filter(run => run.role === role)
    const latest = matching[matching.length - 1]
    if (latest) {
      opened.add(latest.give.key)
      if (latest.reply) opened.add(latest.reply.key)
      const messages = matching.reduce((n, run) => n + (run.reply ? 2 : 1), 0)
      page = Math.floor((messages - 1) / pageSize)
    }
  }

  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'onecrew', description: 'Xem lời giao và lời trả của subagent trong phiên' })
    return next(e)
  })
  on('command.run', { command: 'onecrew' }, async ($, e) => {
    session = await $.session.id()
    const messages = await $.session.messages()
    const calls = messages.flatMap(m => m.toolUses).filter(t => t.tool === 'Agent' || t.tool === 'Task')
    const { transcriptPath } = await $.session.info()
    let raw = ''
    note = ''
    if (transcriptPath) {
      try {
        const { size } = await $.fs.stat(transcriptPath)
        const offset = Math.max(0, size - maxJournalBytes)
        if (size) raw = await $.fs.read(transcriptPath, { offset, length: size - offset })
        if (offset) {
          raw = raw.slice(raw.indexOf('\n') + 1)
          note = 'Giờ và lời trả nền được đọc trong 3 MiB nhật ký gần nhất.'
        }
      } catch { note = 'Không đọc được nhật ký thời gian và lời trả nền.' }
    } else note = 'Phiên này chưa có đường dẫn nhật ký.'
    runs = project(calls, indexJournal(raw, session))
    const name = e.args.trim()
    select(runs.some(run => run.role === name) ? name : '')
    await $.ui.open({ id: pane, title: 'OneCrew · Trao đổi', placement: 'full', focus: true, closeOnEscape: true, rows: 26, columns: 72 })
    $.ui.invalidate('ui.render')
    return {}
  })

  on('ui.render', { component: 'Pane' }, async ($, e, next) => {
    if (e.requestId !== pane) return next(e)
    const { Box, Button, Text } = await $.ui.resolve(e)
    const refresh = () => $.ui.invalidate('ui.render')
    const roles = Array.from(new Set(runs.map(run => run.role)))
    const subset = runs.filter(run => !activeRole || run.role === activeRole)
    const events = subset.flatMap(run => run.reply ? [run.give, run.reply] : [run.give])
    if (!activeRole) events.sort((a, b) =>
      (Date.parse(a.mark?.at || '') || 0) - (Date.parse(b.mark?.at || '') || 0) ||
      (a.mark?.order ?? -1) - (b.mark?.order ?? -1))
    const pages = Math.max(1, Math.ceil(events.length / pageSize))
    const width = e.props.bodyColumns
    const compact = e.props.placement === 'inline' && (e.props.scroll?.bodyRows ?? 6) < 18
    const visible = events.slice(page * pageSize, (page + 1) * pageSize)
    const filters = ['', ...roles]
    return (
      <Box flexDirection="column">
        <Text bold>{'OneCrew · Trao đổi · ' + (activeRole || 'Cả phiên') + (compact ? ' · ' + subset.length + ' lượt' : '')}</Text>
        {!compact ? <Text dimColor>{'Phiên ' + session.slice(0, 8) + ' · ' + subset.length + ' lượt giao · UTC+7'}</Text> : null}
        <Box flexDirection={width >= 36 && filters.length <= 4 ? 'row' : 'column'} gap={1} marginTop={compact ? 0 : 1}>
          {filters.map((role, i) => <Button key={'filter-' + (role || 'all')} plain hotkey={i < 10 ? String(i) : undefined}
            label={role || 'Cả phiên'} onPress={() => { select(role); refresh() }} />)}
        </Box>
        {!events.length ? <Text>Chưa có lời giao cho subagent trong phiên này.</Text> : null}
        {visible.map((m, i) => {
          const isOpen = opened.has(m.key)
          const run = subset.find(r => r.give.key === m.key || r.reply?.key === m.key)!
          const direction = m.give ? 'main → ' + m.role : m.role + ' → main'
          const extra = !run.reply && m.give ? ' · ' + run.status : ''
          const label = clock(m.mark) + '  ' + direction + ' · lượt ' + m.number + extra + (isOpen ? '  ▾' : '  ▸')
          const room = width - label.length - 6
          return <Box key={m.key} flexDirection="column" marginTop={compact ? 0 : 1}>
            <Button key={'event-' + m.key} plain hotkey={String.fromCharCode(97 + i)}
              label={label + (compact && room >= 12 ? ' ' + excerpt(m.text, room) : '')}
              onPress={() => { if (opened.has(m.key)) opened.delete(m.key); else opened.add(m.key); refresh() }} />
            {!compact ? <Text dimColor={!isOpen}>{isOpen ? m.text : excerpt(m.text, Math.max(30, (width - 3) * 2))}</Text> : null}
          </Box>
        })}
        {compact ? visible.filter(m => opened.has(m.key)).map(m => (
          <Box key={'body-' + m.key} flexDirection="column" marginTop={1}>
            <Text bold>{m.give ? 'main → ' + m.role : m.role + ' → main'}</Text>
            <Text>{m.text}</Text>
          </Box>
        )) : null}
        {pages > 1 ? <Box flexDirection="row" gap={1}>
          {page > 0 ? <Button key="prev" plain label="Trước" hotkey="[" onPress={() => { page--; refresh() }} /> : null}
          <Text>{(page + 1) + '/' + pages}</Text>
          {page + 1 < pages ? <Button key="next" plain label="Sau" hotkey="]" onPress={() => { page++; refresh() }} /> : null}
        </Box> : null}
        {events.length ? <Box marginTop={1}><Text dimColor>Chọn dòng để mở hoặc thu nguyên văn.</Text></Box> : null}
        {note ? <Text dimColor>{note}</Text> : null}
      </Box>
    )
  })
}
