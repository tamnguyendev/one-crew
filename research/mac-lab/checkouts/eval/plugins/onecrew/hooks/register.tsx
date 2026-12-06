/* @jsxRuntime classic */
/* @jsx h */
/* @jsxFrag Fragment */
import type { On, ToolUseSummary } from 'claude-code'

const pane = 'onecrew-trao-doi'
const maxJournalBytes = 3 * 1024 * 1024

type Mark = { at: string; order: number }
type Notice = Mark & { agent: string; status: string; text: string }
type Moment = { key: string; role: string; number: number; give: boolean; text: string; mark?: Mark }
type Run = { role: string; number: number; status: string; give: Moment; replies: Moment[] }

function indexJournal() {
  const starts = new Map<string, Mark>()
  const ends = new Map<string, Mark>()
  const notices = new Map<string, Notice>()
  const handbacks = new Map<string, Map<string, Mark & { text: string }>>()
  let order = 0
  function accept(line: string, session: string) {
    order++
    if (!line.includes('"tool_use"') && !line.includes('"tool_result"') && !line.includes('queued_command')) return
    let row
    try { row = JSON.parse(line) } catch { return }
    if (row.sessionId !== session || row.isSidechain) return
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
      const reports = handbacks.get(origin.senderTaskId) || new Map()
      if (!reports.has(origin.handbackToolUseId)) {
        reports.set(origin.handbackToolUseId, { ...mark, text: origin.handbackReportText })
        handbacks.set(origin.senderTaskId, reports)
      }
    }
    if (row.type !== 'attachment' || a?.type !== 'queued_command' || a.origin?.kind !== 'task-notification' ||
        a.origin?.producer !== 'session-task' || typeof a.prompt !== 'string') return
    const body = a.prompt.trim()
    if (!body.startsWith('<task-notification>')) return
    const header = body.split('<result>', 1)[0]
    const id = /<tool-use-id>([^<]+)<\/tool-use-id>/.exec(header)?.[1]
    const agent = /<task-id>([^<]+)<\/task-id>/.exec(header)?.[1]
    const status = /<status>([^<]+)<\/status>/.exec(header)?.[1]
    const begin = body.indexOf('<result>')
    const end = body.lastIndexOf('</result>')
    const reply = begin >= 0 && end > begin ? body.slice(begin + '<result>'.length, end) : ''
    if (id && agent && status) notices.set(id, { ...mark, agent, status, text: reply?.trim() || '' })
  }
  return { starts, ends, notices, handbacks, accept }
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
    if (!call.isError && notice?.status === 'completed' && !receiptOnly) response = notice.text
    else if (!call.isError && !notice && result?.status === 'completed' && Array.isArray(result.content)) {
      response = result.content.filter(b => b.type === 'text' && typeof b.text === 'string')
        .map(b => b.text!.replace(/<tools-used-before-summary>[\s\S]*?<\/tools-used-before-summary>/g, '').trim())
        .filter(Boolean).join('\n\n')
    }
    const replies: Moment[] = handback ? Array.from(handback, ([key, report]) => ({
      role, number, give: false, key: id + '-' + key, text: report.text, mark: report
    })) : response ? [{ role, number, give: false, key: id + '-reply', text: response, mark: notice || journal.ends.get(id) }] : []
    const status = replies.length ? 'Đã trả' : call.isError ? 'Lỗi khi gọi' :
      receiptOnly ? 'Đã gửi báo cáo · chưa đọc được nội dung' :
      notice && notice.status !== 'completed' ? 'Trạng thái: ' + notice.status : 'Chưa thấy lời trả'
    return { role, number, give, replies, status }
  })
}

function clock(mark?: Mark) {
  const ms = mark?.at ? Date.parse(mark.at) : NaN
  return Number.isFinite(ms) ? new Date(ms + 7 * 3600000).toISOString().slice(11, 19) : '—'
}

function excerpt(message: string, max: number) {
  const flat = message.trim().split(/\n\s*\n/, 1)[0]!.replace(/[\u0060*]/g, '').replace(/\s+/g, ' ').trim()
  return flat.length > max ? flat.slice(0, max - 1).trimEnd() + '…' : flat
}

type Passage = { title: string; body: string; line: number; sourceLine?: string }
type Part = { name: string; items: Passage[] }

// Keep the original line and its position alongside the display version.
function readParts(document: string): Part[] {
  const lines = document.split('\n')
  const parts: Part[] = [{ name: 'Mở đầu', items: [] }]
  let part = parts[0]!
  let headers: string[] = []
  const cells = (row: string) => row.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(cell => cell.trim().replace(/\\\|/g, '|'))
  const plain = (value: string) => value.replace(/\*\*([^*]+)\*\*/g, '$1').replace(/`([^`]+)`/g, '$1')
  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i]!
    if (/^##+ /.test(raw)) {
      part = { name: raw.replace(/^#+ /, ''), items: [] }
      parts.push(part)
      headers = []
      continue
    }
    if (raw.startsWith('|') && /^\s*\|?\s*:?-{2,}/.test(lines[i+1] || '')) {
      headers = cells(raw)
      i++
      continue
    }
    if (headers.length && raw.startsWith('|')) {
      const values = cells(raw)
      const rowId = headers[0]!.toLowerCase() === 'mã'
      const body = values.map((v, j) => (j === 0 && rowId) || !v ? '' : (headers[j] || 'Cột ' + (j+1)) + ' · ' + plain(v)).filter(Boolean).join('\n\n')
      const lineCol = headers.findIndex(h => h.toLowerCase() === 'dòng')
      part.items.push({ title: rowId ? values[0]! : 'Dòng ' + (i+1), body, line: i+1, sourceLine: values[lineCol] })
      continue
    }
    headers = []
    if (!raw.trim()) continue
    const start = i
    while (i+1 < lines.length && lines[i+1]!.trim() && !/^(?:#|\||[-*] |\d+[.)] )/.test(lines[i+1]!)) i++
    const paragraph = lines.slice(start,i+1).join('\n')
    part.items.push({ title: '', body: plain(paragraph), line: start+1 })
  }
  return parts.filter(group => group.items.length)
}

async function sha256(text: string) {
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2, '0')).join('')
}

export function register(on: On) {
  let session = ''
  let runs: Run[] = []
  let activeRole = ''
  let liveHome = true
  let liveGoal = ''
  let liveFinal = ''
  let packetText = ''
  let assignmentGoal = ''
  let coding: { final: string; status: string; revision: string; events: { from: string; to: string; direction: string; text: string }[] } | undefined
  let opened = new Set<string>()
  let note = ''
  type Archived = {
    task_id: string; attempt: string; session_id: string; status: string; cleanup: string
    trace: { events: { role?: string; from: string; to: string; direction: string; text: string; call_id: string }[] }
    lead_reply?: string; edits?: Record<string,string[]>; parent?: string[]; parent_digest?: string; diff?: string; diff_sha256?: string
    inherited_trace?: Archived['trace']
    files: Record<string, { text: string; sha256: string; origin: string; run: string[] }>
    reviews: { model: string; thread: string; digest: string; text: string }[]
  }
  let earlierReviews: Archived['reviews'] = []
  let archive: Archived | undefined
  let chapter = 12
  type View = 'overview' | 'source' | 'home' | 'documents' | 'team' | 'agent' | 'document' | 'raw' | 'review' | 'diff' | 'lead' | 'citation' | 'exchange' | 'history'
  let view: View = 'home'
  let previous: View[] = []
  let doc = ''
  let selectedId = ''
  let sourceQuote = ''
  let sourceTitle = ''
  const parsed = new Map<string, Part[]>()


  function select(role: string) {
    activeRole = role
    opened = new Set()
    const matching = runs.filter(run => run.role === role)
    const latest = matching[matching.length - 1]
    if (latest) {
      opened.add(latest.give.key)
      latest.replies.forEach(reply => opened.add(reply.key))
    }
  }

  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'onecrew', description: 'Đọc kết quả cuối, xem phân công và lời trả. Dùng /onecrew plan để xem kế hoạch.' })
    return next(e)
  })
  on('command.run', { command: 'onecrew' }, async ($, e) => {
    archive = undefined
    const filename = 'onecrew-history.json'
    let entries = await $.fs.list('.')
    let prefix = ''
    assignmentGoal = ''
    coding = undefined
    packetText = ''
    if (/^plan(?:\s|$)/.test(e.args.trim())) {
      const request = e.args.trim().slice(4).trim()
      let root = request || '.'
      try {
        if (!request && !entries.some(file => file.name === 'team-plan.json')) {
          const lookup = await $.process.run(['python3','-I','-B',$.plugin.root+'/hooks/project_result.py',await $.session.cwd(),'plan'])
          if (lookup.exitCode) throw Error(lookup.stderr)
          const saved = JSON.parse(lookup.stdout)
          if (saved.directory) root = saved.directory
          else if (saved.plan) {
            packetText = saved.plan+' · bản '+saved.revision+' được lập trước khi có tệp phân công để duyệt.'
          }
        }
        const create = /^propose\s+([a-zA-Z0-9_-]+)\s+(.+)$/.exec(request)
        if (create) {
          const cwd = await $.session.cwd()
          const path = create[2]!.startsWith('/') ? create[2]! : cwd+'/'+create[2]
          const cli = $.plugin.root + '/../../onecrew_cli.py'
          let store: string[] = []
          const state = $.plugin.root+'/../../../ledger'
          try { if ((await $.fs.list(state)).some(file=>file.name==='ledger.sqlite3')) store = ['--state-root',state] } catch {}
          const result = await $.process.run(['python3','-B',cli,'--project',cwd,...store,'plan','propose',create[1]!,'--file',path,'--author','claude','--reuse-existing'])
          if (result.exitCode !== 0) throw Error(result.stderr || result.stdout)
          const proposal = JSON.parse(result.stdout)
          if (!proposal.team_packet) throw Error('Plan đã trình. Runner của plan này chưa xuất phân công agent.')
          root = proposal.team_packet
        }
        const packet = JSON.parse(await $.fs.read(root+'/team-plan.json'))
        packetText = 'Phân công · '+packet.selector+' · bản '+packet.revision+'\nNhóm · '+packet.roles.join(', ')+'\n\nLead\n' + await $.fs.read(root+'/CLAUDE.md')
        for (const role of packet.roles) {
          if (!/^[a-z][a-z0-9-]{0,39}$/.test(role)) throw Error('Tên agent không hợp lệ.')
          packetText += '\n\n' + role + '\n' + await $.fs.read(root+'/.claude/agents/'+role+'.md')
        }
      } catch (error) {
        packetText = packetText || (request ? 'Chưa mở được bản phân công. '+String(error) :
          'Để trình phân công trước khi chạy, nhập /onecrew plan propose TÊN ĐƯỜNG_DẪN_PLAN_JSON. Để đọc bản đã trình, nhập /onecrew plan ĐƯỜNG_DẪN_TEAM_PACKET.')
      }
      await $.ui.open({ id: pane, title: 'OneCrew · Phân công trước khi chạy', focus: true })
      $.ui.invalidate('ui.render')
      return {}
    }
    if (!e.args.trim() && !entries.some(file => [filename,'onecrew-receipt.json'].includes(file.name))) {
      const lookup = await $.process.run(['python3','-I','-B',$.plugin.root+'/hooks/project_result.py',await $.session.cwd()])
      if (lookup.exitCode) throw Error('Không đọc được sổ kết quả của dự án. '+lookup.stderr)
      const saved = JSON.parse(lookup.stdout)
      assignmentGoal = saved.goal || ''
      if (saved.coding) {
        coding = saved.coding
        view = 'home'
        await $.ui.open({ id:pane, title:'OneCrew · Kết quả', focus:true, closeOnEscape:true, rows:30, columns:96 })
        $.ui.invalidate('ui.render')
        return {}
      }
      if (saved.directory) {
        prefix = saved.directory + '/'
        entries = await $.fs.list(saved.directory)
      } else if (saved.task) {
        const states: Record<string,string> = {queued:'đang chờ chạy',running:'đang chạy',failed:'chạy lỗi',completed:'đã kết thúc'}
        packetText = assignmentGoal+'\n\nTrạng thái · '+(states[saved.state] || saved.state)+'\nChưa có hồ sơ kết quả cuối để mở.'
        await $.ui.open({ id: pane, title: 'OneCrew · Việc gần nhất', focus: true })
        $.ui.invalidate('ui.render')
        return {}
      }
    }
    if (entries.some(file => file.name === 'onecrew-receipt.json') && entries.some(file => file.name === 'report.json')) {
      const receipt = JSON.parse(await $.fs.read(prefix+'onecrew-receipt.json'))
      const raw = await $.fs.read(prefix+'report.json')
      const report = JSON.parse(raw)
      if (report.kind === 'native') {
        const hash = await sha256(raw)
        if (receipt.request_id !== report.run_id || !receipt.summary?.endsWith('SHA-256: '+hash) ||
            !receipt.provenance?.reference?.endsWith('/'+report.task_id+'/'+report.run_id+'/report.json')) throw Error('Hồ sơ khác biên nhận của lượt chạy.')
        coding = { final: report.native.final, events: report.native.trace.events, status: report.status, revision: report.revision }
        view = 'home'
        await $.ui.open({ id: pane, title: 'OneCrew · Kết quả', focus: true, closeOnEscape: true, rows: 30, columns: 96 })
        $.ui.invalidate('ui.render')
        return {}
      }
    }
    if (entries.some(entry => entry.name === filename)) {
      earlierReviews = []
      const loadArchive = async (prefix: string) => {
        const data = JSON.parse(await $.fs.read(prefix + filename)) as Archived
        if (!['PASS','REVIEW_BLOCKED'].includes(data.status) || data.cleanup !== 'removed' || !data.files['trich_12.md']) {
          throw new Error('Hồ sơ xuất chưa hoàn tất.')
        }
        const names = ['trich_12.md','trich_13.md','trich_14.md','trich_15.md','00_TONG_QUAN.md','16_dinh_chinh.md','NV.md']
        for (const name of names) {
          const f = data.files[name]
          const origin = data.parent && name.startsWith('trich_') ? data.parent : [data.task_id,data.attempt,data.session_id]
          if (!f || origin.some((id,i) => f.run[i] !== id)) throw new Error('Sai lượt chạy: ' + name)
          const contents = await $.fs.read(prefix + name)
          if (contents !== f.text || await sha256(contents) !== f.sha256) throw new Error('Tệp khác biên nhận: ' + name)
        }
        const review = data.reviews[data.reviews.length-1]
        const pair = ['00_TONG_QUAN.md','16_dinh_chinh.md'].map(n => n + '\0' + data.files[n]!.text + '\0').join('')
        if (!review || review.digest !== await sha256(pair) || review.text !== data.files['NV.md']!.text) throw new Error('Review khác bản cuối.')
        const verdicts = [...review.text.matchAll(/^Phán quyết: (KHÔNG CHẶN|CHẶN)[ \t]*$/gm)]
        if (verdicts.length !== 1 || verdicts[0]![1] !== (data.status === 'PASS' ? 'KHÔNG CHẶN' : 'CHẶN') ||
            !review.text.split('\n').includes('Bản tài liệu: '+review.digest)) throw Error('Phán quyết khác biên nhận của bản cuối.')
        if (data.parent && (!data.diff || await sha256(data.diff) !== data.diff_sha256 || await $.fs.read(prefix + 'changes.diff') !== data.diff)) throw new Error('Diff khác biên nhận.')
        return data
      }
      let data = await loadArchive(prefix)
      if (entries.some(entry => entry.name === 'onecrew-final')) {
        const final = await loadArchive(prefix+'onecrew-final/')
        const parent = [data.task_id, data.attempt, data.session_id]
        if (JSON.stringify(final.parent) !== JSON.stringify(parent) ||
            final.parent_digest !== data.reviews[data.reviews.length-1]!.digest ||
            [12,13,14,15].some(n => final.files['trich_'+n+'.md']!.sha256 !== data.files['trich_'+n+'.md']!.sha256) ||
            JSON.stringify(final.inherited_trace) !== JSON.stringify(data.trace)) throw new Error('Bản sửa không khớp hồ sơ gốc.')
        earlierReviews = data.reviews
        data = final
      }
      archive = data
      chapter = 12
      view = 'home'
      previous = []
      selectedId = ''
      doc = 'trich_12.md'
      parsed.clear()
      const query = e.args.trim().toUpperCase()
      if (query) {
        for (const n of [12,13,14,15]) {
          const filename = 'trich_'+n+'.md'
          const parts = readParts(data.files[filename]!.text)
          const group = parts.findIndex(part => part.items.some(item => item.title.toUpperCase() === query))
          if (group < 0) continue
          parsed.set(filename, parts)
          chapter = n
          doc = filename
          selectedId = query
          previous = ['home']
          view = 'citation'
          break
        }
      }
      await $.ui.open({ id: pane, title: 'OneCrew · Hồ sơ Docker', focus: true, closeOnEscape: true, rows: 30, columns: 100 })
      $.ui.invalidate('ui.render')
      return {}
    }
    session = await $.session.id()
    const messages = await $.session.messages()
    const userTurn = messages.map(m => m.role === 'user' && !!m.text?.trim() && !m.toolResults?.length &&
      !/^\s*(?:<|\/onecrew(?:\s|$))/.test(m.text)).lastIndexOf(true)
    const lastTurn = userTurn < 0 ? messages : messages.slice(userTurn + 1)
    liveGoal = userTurn < 0 ? '' : messages[userTurn]!.text
    const lastAssistant = lastTurn.filter(m => m.role === 'assistant').pop()
    liveFinal = lastAssistant && !lastAssistant.toolUses.length ? lastAssistant.text : ''
    liveHome = !e.args.trim()
    const calls = (liveHome ? lastTurn : messages).flatMap(m => m.toolUses).filter(t => t.tool === 'Agent' || t.tool === 'Task')
    const { transcriptPath } = await $.session.info()
    const journal = indexJournal()
    note = ''
    if (transcriptPath) {
      try {
        const { size } = await $.fs.stat(transcriptPath)
        const decoder = new TextDecoder()
        let pending = new Uint8Array(0)
        for (let offset = 0; offset < size; offset += maxJournalBytes) {
          const length = Math.min(maxJournalBytes, size-offset)
          const chunk = await $.fs.read(transcriptPath, { as: 'bytes', offset, length })
          const bytes = Uint8Array.from(atob(chunk.base64), character => character.charCodeAt(0))
          const buffer = new Uint8Array(pending.length + bytes.length)
          buffer.set(pending)
          buffer.set(bytes, pending.length)
          const boundary = buffer.lastIndexOf(10) + 1
          decoder.decode(buffer.subarray(0, boundary)).split('\n').forEach(line => journal.accept(line, session))
          pending = buffer.slice(boundary)
        }
        if (pending.length) journal.accept(decoder.decode(pending), session)
      } catch { note = 'Không đọc được nhật ký thời gian và lời trả nền.' }
    } else note = 'Phiên này chưa có đường dẫn nhật ký.'
    runs = project(calls, journal)
    const name = e.args.trim()
    select(runs.some(run => run.role === name) ? name : '')
    await $.ui.open({ id: pane, title: 'OneCrew · Trao đổi', focus: true, closeOnEscape: true, rows: 26, columns: 72 })
    $.ui.invalidate('ui.render')
    return {}
  })

  on('ui.render', { component: 'Pane' }, async ($, e, next) => {
    if (e.requestId !== pane) return next(e)
    const { Box, Button, Text } = await $.ui.resolve(e)
    const refresh = () => $.ui.invalidate('ui.render')
    if (packetText) return <Box flexDirection="column"><Text>{packetText}</Text></Box>
    if (coding) {
      const data = coding
      const details = view === 'team'
      const body = details ? data.events.map(m => m.from+' → '+m.to+'\n'+m.text).join('\n\n') : data.final.replace(/\*\*|`/g,'')
      return <Box flexDirection="column"><Text bold>{details ? 'Lead giao gì và nhận lại gì' : 'Kết quả cuối · '+data.status}</Text>
        <Text dimColor>{'Bản mã nguồn '+data.revision.slice(0,12)+' · Biên nhận Docker của lab'}</Text>
        <Button plain hotkey={details ? 'b' : 't'} label={details ? 'Quay lại kết quả' : 'Đọc phân công và báo cáo gốc'} onPress={() => { view = details ? 'home' : 'team'; refresh() }}/>
        <Box marginTop={1}><Text>{body}</Text></Box></Box>
    }
    if (archive) {
      const run = archive
      const name = 'trich_' + chapter + '.md'
      const events = (run.inherited_trace || run.trace).events.filter(event => event.call_id === run.files[name]!.origin)
      const message = (direction: string) => events.filter(event => event.direction === direction).map(event => event.text).join('\n\n')
      const reply = message('reply')
      const same = events.some(event => event.direction === 'reply' && event.text === run.files[name]!.text)
      const headline = (title: string) => <Text bold>{title}</Text>
      const navigate = (destination: View) => {
        previous.push(view)
        view = destination
        refresh()
      }
      const back = <Button key="back" plain hotkey="b" label="Quay lại" onPress={() => {
        view = previous.pop() || 'home'
        refresh()
      }} />
      const openFile = (filename: string) => {
        doc = filename
        navigate('document')
      }
      const result = run.status === 'PASS' ? 'Đạt' : 'CHẶN'
      if (run.parent && view === 'home') {
        const review = run.reviews[run.reviews.length-1]!
        const findings = review.text.split(/\n\s*\n/).filter(p => /^\d+[.)] /.test(p))
        const clean = (line: string) => line.replace(/^\d+[.)]\s+/, '').replace(/^\*\*[^*]+\*\*\s*/, '')
          .replace(/\*\*|`/g,'').replace(/\s*\[[^\]]+\.md:\d+\]/g,'').trim()
        return <Box flexDirection="column">
          {headline(run.status === 'PASS' ? 'Reviewer đã duyệt bản sau sửa' : 'Bản sửa vẫn bị reviewer chặn')}
          <Text>{assignmentGoal || 'Lead dùng lại bốn bản trích để sửa bản tổng quan và bảng đối chiếu.'}</Text>
          <Text dimColor>{'Bản được soát · '+review.digest.slice(0,12)}</Text>
          <Box flexDirection="column" marginY={1}>{findings.map((p,i) =>
            <Box key={String(i)} flexDirection="column" marginBottom={1}><Text>{(i+1)+'. '+clean(p)}</Text>
              <Button plain hotkey={String(i+1)} label="Xem căn cứ" onPress={() => {
                sourceQuote=p; sourceTitle='Căn cứ của reviewer · điểm '+(i+1); navigate('source')
              }}/></Box>)}</Box>
          <Box gap={2}><Button plain hotkey="d" label="Đọc kết quả tổng hợp" onPress={()=>navigate('overview')}/>
            <Button plain hotkey="s" label="Xem phần đã sửa" onPress={()=>navigate('diff')}/>
            <Button plain hotkey="t" label="Xem trao đổi của nhóm" onPress={()=>navigate('team')}/></Box>
        </Box>
      }
      if (view === 'home' || view === 'overview') {
        const overview = run.files['00_TONG_QUAN.md']!.text
        const sections = readParts(overview)
        const conclusions = sections.filter(section => /^([23])\. /.test(section.name))
          .map(section => ({section: section.name, item: section.items.find(item => item.body.includes('.md:')) || section.items[0]!}))
        const title = overview.split('\n').find(line => line.startsWith('# '))?.slice(2) || 'Tài liệu tổng hợp'
        const count = /^- Tổng:\s*(\d+) mục/m.exec(run.files['16_dinh_chinh.md']!.text)?.[1]
        return <Box flexDirection="column">
          {headline(title)}
          <Text>{assignmentGoal || (run.parent ? 'Lượt sửa tiếp theo dùng lại bốn bản trích để xử lý các điểm reviewer đã chặn.' : 'Tổng hợp bốn chương và đối chiếu với bản tổng quan trước.')}</Text>
          <Box flexDirection="column" marginY={1}>
            {conclusions.map(({section,item},i) => <Box flexDirection="column" key={section} marginBottom={1}>
              <Text bold>{section.replace(/^\d+\. /,'')}</Text>
              <Text>{item.body.replace(/^- /,'').replace(/\s*\[[^\]]+\.md:\d+\]/g,'')}</Text>
              <Button plain hotkey={String(i+1)} label="Xem nguồn" onPress={() => { sourceTitle='Nguồn của kết luận · dòng '+item.line; sourceQuote=overview.split('\n')[item.line-1] || ''; navigate('source') }}/>
            </Box>)}
            <Text>{'Đã lập bản tổng quan và bảng đối chiếu'+(count ? ' gồm '+count+' mục.' : '.')}</Text>
            <Text bold>{run.status === 'PASS' ? (run.parent ? 'Reviewer đã duyệt bản sau sửa' : 'Reviewer đã duyệt bản này') : 'Bản đang xem còn bị reviewer CHẶN'}</Text>
          </Box>
          <Box marginTop={1} gap={3}>
            {view === 'overview' ? back : null}
            <Button key="documents" plain hotkey="d" label="Đọc tài liệu" onPress={() => navigate('documents')} />
            <Button key="team" plain hotkey="t" label="Xem trao đổi của nhóm" onPress={() => navigate('team')} />
          </Box>
        </Box>
      }
      if (view === 'documents' || view === 'team') {
        const documents = view === 'documents'
        const options = documents ? [
          { value: '00_TONG_QUAN.md', label: 'Bản tổng quan' },
          { value: '16_dinh_chinh.md', label: 'Những điểm khác với bản tổng quan cũ' },
          { value: 'review', label: 'Review của bản đang xem' },
        ] : [12,13,14,15].map(n => ({ value: String(n), label: 'Chương '+n+' · Lời giao và lời trả' }))
        if (documents && (earlierReviews.length || run.reviews.length > 1)) options.push({ value: 'history', label: 'Các vòng review trước' })
        if (run.parent && documents) options.push({ value: 'diff', label: 'Các thay đổi sau review' })
        if (run.parent && !documents) options.push({ value: 'lead', label: 'Lời trả của lead' })
        return <Box flexDirection="column">
          {headline(documents ? 'Tài liệu của lượt này' : 'Trao đổi của nhóm')}
          <Text dimColor>Nhấn số bên cạnh mục muốn xem.</Text>
          <Box flexDirection="column" marginY={1}>
            {options.map(({ value, label }, i) => <Button key={value} plain hotkey={String(i+1)} label={label} onPress={() => {
              if (value === 'review' || value === 'history' || value === 'diff' || value === 'lead') navigate(value)
              else if (documents) openFile(value)
              else { chapter = Number(value); navigate('agent') }
            }} />)}
          </Box>
          {back}
        </Box>
      }
      const hint = <Text dimColor>Cuộn để đọc tiếp · ↑ ↓</Text>
      const partsFor = (filename: string) => {
        if (!parsed.has(filename)) parsed.set(filename,readParts(run.files[filename]!.text))
        return parsed.get(filename)!
      }
      const reader = (title: string, content: string, action?: JSX.Element) =>
        <Box flexDirection="column">{headline(title)}{hint}
          <Box flexDirection="row" gap={2}>{back}{action}</Box>
          <Box marginTop={1}><Text>{content}</Text></Box>
        </Box>
      if (view === 'source') {
        const statement = sourceQuote
        const linked = [12,13,14,15].flatMap(n => {
          const fname = 'trich_'+n+'.md'
          const rows = partsFor(fname).flatMap(p => p.items)
          const refs = Array.from(statement.matchAll(/\[(\d+)_[^\]]+?:(\d+)\]/g)).filter(m => Number(m[1]) === n)
          const matches = rows.filter(row => refs.some(m => m[2] === row.sourceLine))
          return matches.length ? [{ n, matches }] : []
        })
        return <Box flexDirection="column">{headline(sourceTitle)}{back}
          <Text>{statement}</Text><Text dimColor>{linked.length ? 'Các bản bàn giao cùng trích dòng nguồn' : 'Chưa xác định được bản bàn giao của agent cùng trích dòng này.'}</Text>
          {linked.map(({n,matches}) => <Button key={String(n)} plain label={'Reader '+n+' · '+matches.map(m=>m.title).join(', ')} onPress={() => {chapter=n; navigate('agent')}}/>)}</Box>
      }
      if (view === 'agent') {
        const handoff = partsFor(name).flatMap(group => group.items)
        const corrections = partsFor('16_dinh_chinh.md').flatMap(group => group.items)
        const passages: string[] = []
        for (const row of corrections.filter(item => item.title.startsWith('Đ-'+chapter+'-'))) {
          const line = /Nguồn · \[\d+_[^\]]+?:(\d+)\]/.exec(row.body)?.[1]
          if (!line) continue
          const candidates = handoff.filter(item => item.sourceLine === line)
          const entry = candidates.find(item => item.title.startsWith('A-')) || candidates[0]
          if (!entry) continue
          const field = (label: string) => row.body.split('\n\n').find(s => s.startsWith(label+' · '))?.slice(label.length+3)
          const detail = [row.title+' · '+entry.title+' (chương '+chapter+', dòng '+line+')',
            field('Chương bổ sung ghi'), field('Trạng thái'), field('Ở trang tổng quan mới / ghi chú')].filter(Boolean)
          passages.push(detail.join('\n'))
        }
        const cited = new Map(handoff.filter(item => item.sourceLine).map(item => [item.sourceLine, item]))
        const inOverview: string[] = []
        let section = ''
        for (const [index, text] of run.files['00_TONG_QUAN.md']!.text.split('\n').entries()) {
          if (text.startsWith('## ')) section = text.slice(3)
          const links = Array.from(text.matchAll(/\[(\d+)_[^\]]+?:(\d+)\]/g))
            .filter(match => Number(match[1]) === chapter && cited.has(match[2]))
          if (links.length) {
            const sources = links.map(match => 'dòng '+match[2]+' ('+cited.get(match[2])!.title+')')
            inOverview.push('Mục '+section+' · dòng '+(index+1)+' của bản tổng quan\n'+
              text.replace(/\*\*|`/g,'')+'\nBản trích cùng dẫn '+sources.join(', '))
          }
        }
        const actions = <Box gap={2}>
          <Button key="exchange" plain hotkey="g" label="Lời giao và lời trả gốc" onPress={() => navigate('exchange')}/>
          <Button key="open-reply" plain hotkey="f" label="Đọc tệp bàn giao" onPress={() => openFile(name)}/>
        </Box>
        return reader('Lead giao cho reader-'+chapter, 'Việc được giao\n'+excerpt(message('assignment'),350)+
          '\n\nAgent bàn giao\n'+name+(same ? ' · trùng toàn văn lời trả.' : '.')+
          '\n\nĐối chiếu với kết quả cuối\n'+passages.length+' mục trong bảng đối chiếu dẫn cùng dòng nguồn với bản trích của agent. Mỗi mục bên dưới ghi nội dung và cách hai tài liệu xử lý.'+
          '\n\n'+passages.join('\n\n')+'\n\nCác đoạn trong bản tổng quan cùng dẫn dòng nguồn\n\n'+
          (inOverview.join('\n\n') || 'Chưa tìm thấy đoạn dẫn cùng dòng nguồn.'),actions)
      }
      if (view === 'exchange') {
        return reader('Trao đổi gốc · reader-'+chapter,'Lead → Agent\n'+message('assignment')+'\n\nAgent → Lead\n'+reply)
      }
      if (view === 'review') return reader('Review hai tài liệu · '+result,run.reviews[run.reviews.length-1]!.text)
      if (view === 'history') {
        const notes = [...earlierReviews,...run.reviews.slice(0,-1)]
        return reader('Lịch sử review trước bản đang xem', notes.map((r,i) => 'Vòng '+(i+1)+'\n'+r.text).reverse().join('\n\n────────\n\n'))
      }
      if (view === 'diff') return reader('Các thay đổi trên hai tài liệu',run.diff || 'Chưa có diff.')
      if (view === 'lead') return reader('Lời trả của lead',run.lead_reply || 'Chưa có lời trả.')
      if (view === 'raw') return reader(doc+' · Nguyên văn',run.files[doc]!.text)

      const correctionFile = '16_dinh_chinh.md'
      // A shared reference proves the same source was cited, not why it was used.
      const references = new Map<string,string[]>()
      if (doc === name) {
        const lines = run.files[correctionFile]!.text.split('\n')
        for (const part of partsFor(correctionFile)) {
          for (const item of part.items) {
            for (const match of (lines[item.line-1] || '').matchAll(/\[(\d+)_[^\]]+?:(\d+)\]/g)) {
              const key = match[1]+':'+match[2]
              const targets = references.get(key) || []
              targets.push(item.title || 'Dòng '+item.line)
              references.set(key,targets)
            }
          }
        }
      }
      const entryText = (item: Passage) => {
        const targets = references.get(chapter+':'+item.sourceLine)
        return [item.title,item.body,targets?.length ? 'Cùng dẫn nguồn trong bản đính chính · '+targets.join(', ') : '']
          .filter(Boolean).join('\n')
      }
      if (view === 'citation') {
        const item = partsFor(doc).flatMap(group => group.items).find(item => item.title.toUpperCase() === selectedId)!
        const ids = references.get(chapter+':'+item.sourceLine) || []
        const matches = partsFor(correctionFile).flatMap(group => group.items).filter(entry => ids.includes(entry.title))
        return reader(doc, [entryText(item), ...matches.map(entry => correctionFile+' · '+entry.title+'\n'+entry.body)].join('\n\n'),
          <Button key="document" plain hotkey="f" label="Đọc cả tài liệu" onPress={() => navigate('document')}/>)
      }
      const content = partsFor(doc).map(group => (group.name === 'Mở đầu' ? '' : group.name+'\n\n')+
        group.items.map(entryText).join('\n\n')).join('\n\n')
      const title = doc === correctionFile ? 'Đối chiếu bản cũ với thông tin các chương bổ sung' : doc
      return reader(title,content,<Button key="original" plain hotkey="v" label="Xem nguyên văn" onPress={() => navigate('raw')}/>)
    }
    const roles = Array.from(new Set(runs.map(run => run.role)))
    if (liveHome) return <Box flexDirection="column"><Text bold>Kết quả của việc vừa giao</Text>
      {liveGoal ? <Text dimColor>{excerpt(liveGoal,300)}</Text> : null}
      <Text>{liveFinal || 'Chưa thấy lời kết của lead cho việc này.'}</Text>
      {runs.length ? <Button plain hotkey="t" label="Xem phân công và lời trả" onPress={() => {liveHome=false; refresh()}}/> : null}</Box>
    const subset = runs.filter(run => !activeRole || run.role === activeRole)
    const events = subset.flatMap(run => [run.give,...run.replies])
    if (!activeRole) events.sort((a, b) =>
      (Date.parse(a.mark?.at || '') || 0) - (Date.parse(b.mark?.at || '') || 0) ||
      (a.mark?.order ?? -1) - (b.mark?.order ?? -1))
    const width = e.props.bodyColumns
    const compact = e.props.placement === 'inline' && (e.props.scroll?.bodyRows ?? 6) < 18
    const visible = events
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
          const run = subset.find(r => r.give.key === m.key || r.replies.some(reply => reply.key === m.key))!
          const direction = m.give ? 'main → ' + m.role : m.role + ' → main'
          const extra = !run.replies.length && m.give ? ' · ' + run.status : ''
          const label = clock(m.mark) + '  ' + direction + ' · lượt ' + m.number + extra + (isOpen ? '  ▾' : '  ▸')
          const room = width - label.length - 6
          return <Box key={m.key} flexDirection="column" marginTop={compact ? 0 : 1}>
            <Button key={'event-' + m.key} plain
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
        <Button plain hotkey="b" label="Quay lại kết quả" onPress={() => {liveHome=true; refresh()}}/>
        {events.length ? <Box marginTop={1}><Text dimColor>Chọn dòng để mở hoặc thu nguyên văn.</Text></Box> : null}
        {note ? <Text dimColor>{note}</Text> : null}
      </Box>
    )
  })
}
