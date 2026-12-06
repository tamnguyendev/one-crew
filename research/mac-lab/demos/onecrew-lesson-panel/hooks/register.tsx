/* @jsxRuntime classic */
/* @jsx h */
/* @jsxFrag Fragment */
import type { On, ToolUseSummary } from 'claude-code'

const pane = 'onecrew-handoffs'

type Delivery = { agent: string; state: string; text: string }

function readReceipts(transcript: string, session: string) {
  const found = new Map<string, Delivery>()
  for (const line of transcript.split('\n')) {
    if (!line.includes('queued_command') || !line.includes('task-notification')) continue
    let row
    try { row = JSON.parse(line) } catch { continue }
    const event = row.attachment
    if (row.type !== 'attachment' || row.sessionId !== session || row.isSidechain ||
      event?.type !== 'queued_command' || event.origin?.kind !== 'task-notification' ||
      event.origin?.producer !== 'session-task' || typeof event.prompt !== 'string') continue
    const body = event.prompt.trim()
    if (!body.startsWith('<task-notification>')) continue
    const header = body.split('<result>', 1)[0]
    const call = /<tool-use-id>([^<]+)<\/tool-use-id>/.exec(header)?.[1]
    const agent = /<task-id>([^<]+)<\/task-id>/.exec(header)?.[1]
    const status = /<status>([^<]+)<\/status>/.exec(header)?.[1]
    const text = /<result>([\s\S]*?)<\/result>/.exec(body)?.[1].trim()
    if (call && agent && status && text) {
      found.set(call, { agent, state: status === 'completed' ? 'Đã trả' : status, text })
    }
  }
  return found
}

function publicReply(call: ToolUseSummary, receipts: Map<string, Delivery>) {
  const record = call.result as { status?: string; content?: { type: string; text?: string }[] } | undefined
  if (call.isError) return { state: 'Lỗi', text: call.text || 'Claude Code ghi nhận lỗi.' }
  const received = receipts.get(call.tool_use_id)
  if (received && received.agent === call.agentId) return received
  if (record?.status && record.status !== 'completed') {
    return { state: record.status, text: 'Lần gọi này chưa có lời trả cuối trong kết quả Agent.' }
  }
  const blocks = record?.content
  const clean = (text: string) => text.replace(/<tools-used-before-summary>[\s\S]*?<\/tools-used-before-summary>/g, '').trim()
  if (Array.isArray(blocks)) {
    const text = blocks.filter(b => b.type === 'text' && typeof b.text === 'string')
      .map(b => clean(b.text!)).filter(Boolean).join('\n\n')
    if (text) return { state: 'Đã trả', text }
  }
  if (call.durationMs != null && call.text) return { state: 'Đã trả', text: clean(call.text) }
  return { state: 'Chưa có lời trả', text: 'Kết quả Agent trong phiên chưa chứa lời trả cuối.' }
}

export function register(on: On) {
  let calls: ToolUseSummary[] = []
  let receipts = new Map<string, Delivery>()
  let historyNote = ''
  let selected: string | undefined
  let page: 'giao' | 'tra' = 'giao'

  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'onecrew', description: 'Xem trao đổi main ↔ subagent của phiên này' })
    return next(e)
  })

  on('command.run', { command: 'onecrew' }, async ($, e) => {
    const messages = await $.session.messages()
    calls = messages.flatMap(message => message.toolUses)
      .filter(call => call.tool === 'Agent' || call.tool === 'Task')
    receipts = new Map()
    historyNote = ''
    if (calls.some(call => (call.result as { status?: string } | undefined)?.status === 'async_launched')) {
      const { transcriptPath } = await $.session.info()
      if (transcriptPath) {
        try {
          const { size } = await $.fs.stat(transcriptPath)
          // Read only this session. Keep complete UTF-8 records when the tail starts mid-line.
          const offset = Math.max(0, size - 3 * 1024 * 1024)
          let text = await $.fs.read(transcriptPath, { offset, length: size - offset })
          if (offset > 0) {
            text = text.slice(text.indexOf('\n') + 1)
            historyNote = 'Đã đọc phần 3 MiB gần nhất của nhật ký thông báo nền.'
          }
          receipts = readReceipts(text, await $.session.id())
        } catch { historyNote = 'Không đọc được nhật ký thông báo nền của phiên này.' }
      }
    }
    const name = e.args.trim()
    selected = name ? calls.find(call => call.input.subagent_type === name)?.tool_use_id : undefined
    page = 'giao'
    await $.ui.open({ id: pane, title: 'OneCrew · Trao đổi', focus: true, closeOnEscape: true, rows: 24 })
    $.ui.invalidate('ui.render')
    return {}
  })

  on('ui.render', { component: 'Pane' }, async ($, e, next) => {
    if (e.requestId !== pane) return next(e)
    const { Box, Button, Text } = await $.ui.resolve(e)
    const call = calls.find(item => item.tool_use_id === selected)
    const redraw = () => $.ui.invalidate('ui.render')
    const role = (item: ToolUseSummary) => String(item.input.subagent_type || 'agent')
    const ordinal = (item: ToolUseSummary) => calls.slice(0, calls.indexOf(item) + 1)
      .filter(candidate => role(candidate) === role(item)).length
    if (!call) return (
      <Box flexDirection="column">
        <Text bold>Trao đổi của phiên · {calls.length} lượt giao</Text>
        {calls.length === 0 ? <Text>Chưa thấy lời giao cho subagent trong phiên này.</Text> : null}
        {calls.map((item, index) => (
          <Box key={item.tool_use_id} flexDirection="column" marginTop={1}>
            <Button key={item.tool_use_id} plain hotkey={index < 9 ? String(index+1) : undefined}
              onPress={() => { selected = item.tool_use_id; page = 'giao'; redraw() }}>
              {role(item)} · lượt {ordinal(item)} · {publicReply(item, receipts).state}
            </Button>
            <Text dimColor>{String(item.input.description || '')}</Text>
          </Box>
        ))}
        {historyNote ? <Text dimColor>{historyNote}</Text> : null}
      </Box>
    )
    const agent = role(call)
    const reply = publicReply(call, receipts)
    return (
      <Box flexDirection="column">
        <Text bold>{agent} · lượt {ordinal(call)} · {reply.state}</Text>
        <Text dimColor>{String(call.input.description || '')}</Text>
        <Box flexDirection="row">
          <Button key="give" label="Giao" hotkey="g" onPress={() => { page = 'giao'; redraw() }} />
          <Button key="reply" label="Trả" hotkey="t" onPress={() => { page = 'tra'; redraw() }} />
          <Button key="list" label="Danh sách" hotkey="b" onPress={() => { selected = undefined; redraw() }} />
        </Box>
        <Box flexDirection="column" marginTop={1}>
          <Text bold>{page === 'giao' ? 'main → ' + agent : agent + ' → main'}</Text>
          <Text>{page === 'giao' ? String(call.input.prompt ?? '') : reply.text}</Text>
        </Box>
      </Box>
    )
  })
}
