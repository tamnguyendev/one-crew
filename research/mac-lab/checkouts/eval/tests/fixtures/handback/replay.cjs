// Replays the installed prototype's command and view hooks with an offline host.
// Usage: node replay.cjs [path/to/register.tsx]
// Exit 0: expected history. Exit 1: history differs. Exit 2: replay could not run.
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const { createHash } = require('node:crypto')
const { execFileSync } = require('node:child_process')

const fixturePath = path.join(__dirname, 'reviewer-two-reports.json')
const pluginPath = process.argv[2] || path.join(__dirname, '../../../plugins/onecrew/hooks/register.tsx')

function readFixture() {
  return JSON.parse(fs.readFileSync(fixturePath, 'utf8'))
}

function findCompiler() {
  const directories = [__dirname, path.dirname(pluginPath)]
  function resolveCompiler() {
    for (const name of ['typescript', 'ts-morph']) {
      let entry
      try { entry = require.resolve(name, { paths: directories }) }
      catch (err) { if (err.code === 'MODULE_NOT_FOUND') continue; throw err }
      const library = require(entry)
      return name === 'typescript' ? library : library.ts
    }
  }
  let compiler = resolveCompiler()
  if (compiler) return compiler
  const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm'
  const globalModules = execFileSync(npm, ['root', '-g'], { encoding: 'utf8' }).trim()
  directories.push(path.dirname(globalModules))
  compiler = resolveCompiler()
  if (!compiler) throw Error('This replay needs TypeScript or ts-morph installed locally or globally.')
  return compiler
}

function createView(compiled, fixture) {
  const exported = {}
  const hooks = {}
  let paneId
  const element = (type, props, ...children) => ({ type, props: props || {}, children: children.flat(Infinity) })
  vm.runInNewContext(compiled, { exports: exported, h: element, TextDecoder, atob, Uint8Array }, { filename: 'register.js' })
  exported.register((name, ...args) => { hooks[name] = args.at(-1) })

  return async function show(rows) {
    // Derive the SDK's Agent call summary from the dispatch and its recorded launch result.
    const call = rows[0].message.content[0]
    const launch = rows.find(r => r.toolUseResult?.agentId &&
      r.message?.content?.some(b => b.type === 'tool_result' && b.tool_use_id === call.id))
    if (!launch) throw Error('Missing Agent launch result for ' + call.id)
    const summary = { tool_use_id: call.id, tool: call.name, input: call.input,
      agentId: launch.toolUseResult.agentId, result: launch.toolUseResult }
    const journal = Buffer.from(rows.map(row => JSON.stringify(row)).join('\n') + '\n')
    const host = {
      session: { id: () => fixture.sessionId, info: () => ({ transcriptPath: 'demo.jsonl' }),
        messages: () => [{ toolUses: [summary] }] },
      fs: { list: () => [], stat: () => ({ size: journal.length }),
        read: (_file, { as, offset, length }) => {
          const bytes = journal.subarray(offset, offset + length)
          return as === 'bytes' ? {base64: bytes.toString('base64')} : bytes.toString('utf8')
        } },
      ui: { open: options => { paneId = options.id }, invalidate() {},
        resolve: () => ({ Box: 'Box', Button: 'Button', Text: 'Text' }) }
    }
    await hooks['command.run'](host, { command: 'onecrew', args: fixture.role })
    const tree = await hooks['ui.render'](host, {
      component: 'Pane', requestId: paneId, props: { placement: 'full', bodyColumns: 100 }
    }, () => null)
    return visibleExchanges(tree)
  }
}

function visibleExchanges(tree) {
  const exchanges = []
  function visit(node) {
    if (!node || typeof node !== 'object') return
    const button = node.children.find(child => child?.type === 'Button' && child.props.label?.includes(' → '))
    const body = node.children.find(child => child?.type === 'Text')
    if (button && body) {
      const direction = button.props.label.match(/(\S+) → (\S+)/u)
      exchanges.push({ from: direction[1], to: direction[2], text: body.children.join('') })
    }
    node.children.forEach(visit)
  }
  visit(tree)
  return exchanges
}

async function main() {
  const fixture = readFixture()
  const src = fs.readFileSync(pluginPath, 'utf8')
  const ts = findCompiler()
  const compiled = ts.transpileModule(src, { fileName: 'register.tsx', compilerOptions: {
    target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.React, jsxFactory: 'h'
  } }).outputText
  const firstReply = fixture.expectedHistory[1].sourceId
  const firstReportAt = fixture.journal.findIndex(row => row.attachment?.origin?.handbackToolUseId === firstReply)
  if (firstReportAt < 0) throw Error('First report missing from the input journal.')
  const view = createView(compiled, fixture)
  const before = await view(fixture.journal.slice(0, firstReportAt + 1))
  const after = await view(fixture.journal)
  const saved = readFixture()
  const reopened = await createView(compiled, saved)(saved.journal)
  const expected = fixture.expectedHistory.map(({ from, to, text }) => ({ from, to, text }))
  const comparisons = [
    ['First report received', before, expected.slice(0, 2)],
    ['Second report received', after, expected],
    ['Fresh plugin instance, fixture reopened', reopened, expected],
    ['Duplicated delivery and forwarding receipt', await view([...fixture.journal,...fixture.journal.slice(firstReportAt)]), expected]
  ]
  console.log('Reader SHA-256:', createHash('sha256').update(src).digest('hex'))
  for (const [stage, actual, wanted] of comparisons) {
    const matches = JSON.stringify(actual) === JSON.stringify(wanted)
    console.log('\n%s | %s | %d/%d expected timeline entries', matches ? 'PASS' : 'FAIL', stage, actual.length, wanted.length)
    for (const row of actual) console.log('  %s → %s  %s', row.from, row.to, row.text)
    if (!matches) process.exitCode = 1
  }
}

main().catch(err => { console.error(err.message); process.exitCode = 2 })
