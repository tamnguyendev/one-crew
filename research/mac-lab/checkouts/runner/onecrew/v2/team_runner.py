"""Execute approved, sealed research packets in the shared OneCrew ledger."""
import datetime as dt
import json
import shutil
from types import SimpleNamespace
from time import monotonic

from ..control import Control
from ..ledger import LedgerError
from ..locking_core import task_lock
from ..snapshots import Snapshots
from . import research_packet, team_capacity, team_recovery, team_report, team_transport
from .research_packet import digest, require


def dispatch_clause(sha):
    return 'Cho OneCrew thực thi bản phân công SHA-256 ' + sha + ' trong phạm vi hợp đồng này.'


def check(ledger, task_id, packet, measurement=None):
    task = ledger.task(task_id, full=True)
    owned = task['handoff'].get('owned_execution') or {}
    contract = owned.get('contract') or {}
    sha = packet['sha']
    sealed = dispatch_clause(sha) in contract.get('acceptance', [])
    binding = dict(packet_sha256=sha, plan_revision=packet['revision'])
    approved = sealed
    authorized = sealed
    reviews = [r for r in task['requests'] if r['question'].get('action',{}).get('type')=='research.assignment_review']
    for req in task['requests']:
        answer = req['answer'] or {}
        if req['state'] != 'answered' or answer.get('choice') != 'approve' or answer.get('revision') != req['revision']:
            continue
        if answer.get('provenance', {}).get('decided_by') != 'user':
            continue
        action = req['question'].get('action', {})
        params = action.get('parameters', {})
        if not all(params.get(k) == v for k,v in binding.items()):
            continue
        if action['type'] == 'research.assignment_review' and req == reviews[-1]:
            approved = True
        if (action['type'] == 'research.execute' and params.get('execution_authorized') is True
                and params.get('task_revision') == task['revision'] and params.get('model') == owned.get('model')
                and params.get('provider') == owned.get('provider') and params.get('supersedes_packet_only') is True):
            authorized = True
            measurement = params.get("capacity") or measurement
    if reviews:
        latest = reviews[-1]
        params = latest['question']['action']['parameters']
        if latest['state']!='answered' or (latest.get('answer') or {}).get('choice')!='approve' or params.get('packet_sha256')!=sha:
            approved = False
    blockers = []
    # Plans with an owner review can carry additional admission conditions beyond the ordinary work contract.
    needs_measurement = packet['limits'] is not None
    if needs_measurement and measurement is None:
        blockers.append('Chưa có số đo token và tốc độ cho các lô của bản đã duyệt.')
    if measurement is not None:
        remaining = dt.datetime.fromisoformat(task['budget']['deadline'])-dt.datetime.now(dt.timezone.utc)
        with ledger.transaction() as db:
            read_count = db.execute("SELECT count(*) FROM attempts WHERE task_id=? AND status='settled' AND request_key LIKE 'read-%'",
                                    (task_id,)).fetchone()[0]
        team_capacity.validate(measurement, packet, owned.get('model'), remaining.total_seconds(),read_count)
        if len(packet['batches'])+measurement['reserve_calls']>task['budget']['limits']['max_calls']:
            blockers.append('Không đủ số lượt sau khi giữ phần cho tổng hợp và review.')
    if team_capacity.window(owned.get('model'))<=0:
        blockers.append('Thiếu thông số cửa sổ của model đã ghim trên máy chạy.')
    if not approved:
        blockers.append('Chờ duyệt nội dung phân công.')
    if not authorized:
        blockers.append(f'Chưa cấp quyền chạy bản {packet["revision"]}.')
    if owned.get('mode') != 'work' or owned.get('provider') != 'codex' or not owned.get('model') or not shutil.which('codex'):
        blockers.append('Cần job nghiên cứu với Codex CLI và model đã ghim.')
    if task['deadline_expired']:
        blockers.append('Đã hết thời gian của task.')
    budget = task['budget']
    if len(packet['batches'])+2+(len(packet['roles'])-1 if len(packet['batches'])>1 else 0) > budget['limits']['max_calls']:
        blockers.append('Ngân sách không đủ cho các lô, tổng hợp và soát bản cuối.')
    return dict(task=task_id, task_revision=task['revision'], packet_sha256=sha, revision=packet['revision'],
                roles=packet['roles'], pages=len(packet['sources']), batches=len(packet['batches']),
                content_approved=approved, execution_authorized=authorized, model=owned.get('model'), capacity=measurement, blockers=blockers)


def execution_request(ledger, status):
    require(status['content_approved'] and not status['execution_authorized'], 'Hồ sơ chưa cần yêu cầu này.')
    require(len(status['blockers']) == 1 and 'Chưa cấp quyền' in status['blockers'][0], ' '.join(status['blockers']))
    return ledger.create_request(status['task'], 'execute-team-'+status['packet_sha256'], {
        'schema_version':1, 'question':f"Cho phép OneCrew chạy bản phân công {status['revision']} trên task hiện tại?",
        'reason':'Nội dung đã được duyệt. Quyền khởi chạy phải gắn với đúng hồ sơ đã xem.',
        'impact':'Thay điều kiện phiên bản phân công cũ bằng bản vừa duyệt. Giữ mục tiêu, phạm vi, model, ngân sách và hạn gốc.',
        'recommendation':'approve', 'options':[{'id':'approve','label':'Cho chạy bản này'},{'id':'hold','label':'Tiếp tục chờ'}],
        'action':{'type':'research.execute','parameters':dict(task_revision=status['task_revision'],
                 packet_sha256=status['packet_sha256'], plan_revision=status['revision'], execution_authorized=True,
                 provider='codex', model=status['model'], capacity=status['capacity'], supersedes_packet_only=True)}})


def resolve_citations(sources, parts, evidence):
    """Check verbatim quotes against the physical lines assigned to this reader."""
    require(isinstance(evidence, list), 'Danh sách trích dẫn không hợp lệ.')
    checked = []
    corrections = []
    for index, item in enumerate(evidence):
        require(isinstance(item, list) and len(item) == 3, 'Trích dẫn phải gồm tệp, dòng và nguyên văn.')
        path, reported, quote = item
        require(isinstance(path, str) and type(reported) is int and reported > 0
                and isinstance(quote, str) and quote.strip() and quote.splitlines() == [quote],
                'Tên tệp, số dòng hoặc nguyên văn không hợp lệ.')
        ranges = [(start, end) for name, start, end in parts if name == path]
        require(ranges, 'Tệp trích dẫn nằm ngoài phần được giao: ' + path)
        lines = sources[path]
        if any(start <= reported <= end for start, end in ranges) and quote in lines[reported - 1]:
            resolved = reported
        else:
            matches = {number for start, end in ranges for number in range(start, end + 1)
                       if quote in lines[number - 1]}
            original = quote
            # Markdown changelog bullets sometimes escape the opening bracket of a label.
            # Recover only the exact source spelling at the start of a bullet.
            if not matches and quote.startswith(('* [', '- [', '+ [')) and ']' in quote[3:]:
                escaped = quote[:2] + '\\' + quote[2:]
                matches = {number for start, end in ranges for number in range(start, end + 1)
                           if lines[number - 1].startswith(escaped)}
                quote = escaped
            if not matches:
                restored = team_recovery.restore_quote(lines, ranges, quote)
                if restored:
                    number, quote = restored
                    matches = {number}
            require(len(matches) == 1,
                    f'{path}:{reported} có {len(matches)} dòng khớp nguyên văn trong phần được giao.')
            resolved = matches.pop()
            change = dict(index=index, reported=reported, resolved=resolved)
            if quote != original:
                change.update(reported_quote=original, source_quote=quote)
            corrections.append(change)
        checked.append([path, resolved, quote])
    return checked, corrections


def parsed(text):
    return team_recovery.decode(text)


def execute(ledger, task_id, directory):
    with task_lock(ledger,task_id):
        try:
            return _execute(ledger, task_id, directory)
        except (KeyError, ValueError, LedgerError, OSError) as exc:
            with ledger.transaction(write=True) as db:
                ledger._task(db, task_id)
                run = db.execute('SELECT configuration FROM executions WHERE task_id=?',(task_id,)).fetchone()
                if run and json.loads(run[0]).get('adapter')=='research-team-v1':
                    ledger._event(db,task_id,'team.stopped',{'reason':str(exc)})
            raise


def _execute(ledger, task_id, directory):
    packet = research_packet.load(ledger.project, directory)
    with ledger.transaction() as db:
        done = db.execute("SELECT payload FROM events WHERE task_id=? AND kind='team.result' ORDER BY seq DESC LIMIT 1",
                          (task_id,)).fetchone()
    if done:
        outcome = json.loads(done[0])
        require(outcome['packet'] == packet['sha'], 'Kết quả thuộc phiên bản khác.')
        return outcome
    status = check(ledger, task_id, packet)
    require(not status['blockers'], ' '.join(status['blockers']))
    control = Control(ledger)
    config = control.configure(task_id, status['task_revision'], dict(adapter='research-team-v1',
                packet=packet['sha'], provider='codex', model=status['model']))
    store = Snapshots(ledger.state_root)
    handoffs = []

    def persist_warning(task, seq, state):
        with ledger.transaction(write=True) as db:
            ledger._event(db,task,'team.budget_checkpoint',state)
        return seq+1

    def checkpoint():
        from ..effort_watch import check as check_effort
        with ledger.transaction() as db:
            latest = db.execute("SELECT seq,payload FROM events WHERE task_id=? AND kind='team.budget_checkpoint' ORDER BY seq DESC LIMIT 1",
                                (task_id,)).fetchone()
        seq,state = (latest[0],json.loads(latest[1])) if latest else (0,{'phase':'running'})
        _, waiting = check_effort(SimpleNamespace(ledger=ledger,control=control,persist=persist_warning),task_id,seq,state)
        require(not waiting, 'Dừng ở mốc ngân sách. Mở yêu cầu của task để xem quyết định cần trả lời.')

    def ask(key, role, instructions, data, *, marked=False):
        prompt = team_capacity.prompt(instructions,data)
        # UTF-8 byte count is a conservative upper bound on input tokens. Leave room for output.
        require(len(prompt.encode())+24000 <= team_capacity.window(status['model']), 'Đầu vào vượt giới hạn an toàn của lượt. Cần chia lại hồ sơ.')
        ref = store.blob(prompt.encode())
        op = dict(adapter='research-team-v1', role=role, prompt=ref, step=key, model=status['model'])
        if marked:
            op['format'] = 'source-line-ids-v1'
        with ledger.transaction() as db:
            prior = db.execute('SELECT id FROM attempts WHERE task_id=? AND request_key=?',(task_id,key)).fetchone()
        if not prior:
            checkpoint()
        attempt = control.reserve(task_id, config['revision'], key, op)
        if attempt['status'] == 'settled':
            receipt = json.loads(attempt['result'])
        else:
            require(not prior and attempt['status']=='reserved', 'Lượt cũ chưa xác định kết quả; chờ đối soát.')
            remaining = dt.datetime.fromisoformat(ledger.task(task_id)['budget']['deadline'])-dt.datetime.now(dt.timezone.utc)
            control.launched(attempt['id'], attempt['generation'], {'transport':'codex-ephemeral','model':status['model']})
            started = monotonic()
            try:
                result = team_transport.call(status['model'], prompt, max(0.1,remaining.total_seconds()))
                receipt = dict(reply=store.blob(result['answer'].encode()), usage=result['usage'],
                               turns=result['turns'], seconds=round(monotonic()-started,2), error=result.get('error'))
                control.finish(attempt['id'], attempt['generation'], receipt)
            except BaseException as exc:
                control.unknown(attempt['id'], str(exc))
                raise
        require(not receipt.get('error'), receipt.get('error') or '')
        handoffs.append(dict(key=key,role=role,assignment=ref,reply=receipt['reply']))
        return store.read_blob(receipt['reply']).decode()

    files = packet['files']
    replies = {}
    def instructions(role):
        return files[f'.claude/agents/{role}.md']
    multi = len(packet['batches']) > 1
    reading = {}
    limits = status['capacity']
    def can_read(future_calls=0):
        if not limits:
            return True
        budget = ledger.task(task_id)['budget']
        seconds = (dt.datetime.fromisoformat(budget['deadline'])-dt.datetime.now(dt.timezone.utc)).total_seconds()
        return (budget['limits']['max_calls']-budget['used_calls'] > limits['reserve_calls']+future_calls
                and seconds >= limits['reserve_seconds']+limits['seconds_per_batch'])
    for position, batch in enumerate(packet['batches']):
        assignment, data = team_capacity.reader(packet,batch)
        role = batch['role']
        read_key = 'read-'+batch['id']
        with ledger.transaction() as db:
            prior_read = db.execute('SELECT operation FROM attempts WHERE task_id=? AND request_key=?',
                                    (task_id,read_key)).fetchone()
        if not prior_read and not can_read():
            if not multi:
                raise LedgerError('Dừng phần đọc để giữ ngân sách cho bản cuối.')
            replies[batch['id']] = 'Chưa giao lô vì cần giữ ngân sách cho bản cuối.'
            reading[batch['id']] = dict(coverage=[[*part,'thiếu'] for part in batch['parts']],evidence=[])
            continue
        anchors_for_read = {}
        plain_instructions, plain_data = assignment, data
        def mark_source(instructions, payload):
            raw = team_capacity.prompt(instructions,payload)
            room = team_capacity.window(status['model'])-24000-len(raw.encode())
            return team_recovery.marked_reader(instructions,payload,packet,batch,room)
        if multi and (prior_read is None or json.loads(prior_read[0]).get('format')=='source-line-ids-v1'):
            assignment, data, anchors_for_read = mark_source(assignment,data)
        reply = ask(read_key, role, assignment, data, marked=bool(anchors_for_read))
        if multi:
            from . import team_supplement
            # A checked correction is a separate blob bound to the original saved reply.
            with ledger.transaction() as db:
                correction = db.execute(
                    "SELECT payload FROM events WHERE task_id=? AND kind='research.handoff_corrected' "
                    "AND json_extract(payload,'$.batch')=? AND json_extract(payload,'$.packet')=? "
                    "AND json_extract(payload,'$.original')=? ORDER BY seq DESC LIMIT 1",
                    (task_id, batch['id'], packet['sha'], handoffs[-1]['reply']),
                ).fetchone()
            supplement = team_supplement.lookup(ledger, task_id, store, packet, batch, reply)
            if correction and not supplement:
                record = json.loads(correction[0])
                reply = store.read_blob(record['corrected']).decode()
                require(digest(reply.encode()) == record['corrected'], 'Sai mã nội dung bản đính chính.')
                handoffs[-1].update(original_reply=record['original'], reply=record['corrected'])
            if supplement:
                reply, receipt = supplement
                handoffs.append(receipt)
            reader_handoff = handoffs[-1]
            repair_round = 0
            while True:
                try:
                    read, evidence, corrections = team_recovery.checked_reader(
                        reply, packet, batch, resolve_citations, anchors_for_read)
                    break
                except (ValueError, LedgerError) as error:
                    repair_round += 1
                    repair_key = f"repair-{batch['id']}-{repair_round}"
                    with ledger.transaction() as db:
                        previous = db.execute('SELECT operation FROM attempts WHERE task_id=? AND request_key=?',
                                              (task_id,repair_key)).fetchone()
                    if not previous and not can_read(len(packet['batches'])-position-1):
                        read, evidence, corrections = team_recovery.partial_reader(
                            reply,packet,batch,resolve_citations,anchors_for_read,error)
                        break
                    if previous and not json.loads(previous[0]).get('format'):
                        repair_instructions, repair_data = team_recovery.repair_assignment(packet,batch,reply,error)
                        anchors_for_read = {}
                    else:
                        repair_instructions = plain_instructions + ('\nSửa lời bàn giao trước. Kiểm lại từng căn cứ, '
                            'chỉ đưa vào các nhận xét có nguồn; đọc đủ các khoảng. '+str(error))
                        repair_data = dict(plain_data,previous=reply)
                        repair_instructions, repair_data, anchors_for_read = mark_source(repair_instructions,repair_data)
                    reply = ask(repair_key, role, repair_instructions, repair_data, marked=bool(anchors_for_read))
            if repair_round and handoffs[-1]['key'].startswith('repair-'):
                reader_handoff.setdefault('original_reply', reader_handoff['reply'])
                reader_handoff.update(reply=handoffs[-1]['reply'], repair=handoffs[-1]['key'])
            reading[batch['id']] = dict(coverage=read['coverage'], evidence=evidence)
            if corrections:
                reading[batch['id']]['line_corrections'] = corrections
            reply = read['answer']
        replies[batch['id']] = reply
    # Keep an exact quotation from each used reply addressable even when a long run needs per-role synthesis.
    materials = replies
    if multi:
        materials = {}
        for role in packet['roles']:
            keys = [b['id'] for b in packet['batches'] if b['role']==role]
            if not keys:
                continue
            summary = ask('group-'+role, 'lead',
                          files['CLAUDE.md']+'\nGộp bàn giao của vai này bằng tiếng Việt. Giữ ID lô, dòng nguồn, phần thiếu và trích nguyên văn các câu có thể dùng trong kết luận.',
                          {k:dict(reply=replies[k],evidence=reading[k]) for k in keys})
            materials[role] = summary
    lead_format = ('\nTrả một JSON object có report (báo cáo tiếng Việt cho chủ việc), '
                   'citations (danh sách {point,batch,quote}: point là đoạn nguyên văn trong report, '
                   'quote là trích nguyên văn từ lời trả của batch). Với lô không dùng, ghi lý do ở unused (object id: lý do).')
    with ledger.transaction() as db:
        saved_synthesis = db.execute('SELECT operation FROM attempts WHERE task_id=? AND request_key=?',
                                     (task_id,'synthesis')).fetchone()
    # Keep the previous contract for already-saved synthesis/review requests.
    new_report = multi and (not saved_synthesis or
        'source_index' in store.read_blob(json.loads(saved_synthesis[0])['prompt']).decode().partition(team_capacity.DATA)[2])
    if new_report:
        anchors = {}
        for key, entry in reading.items():
            for i, (path,line,quote) in enumerate(entry['evidence'],1):
                anchors[f'{key}#{i}'] = (key,path,line,quote)
            if not entry['evidence']:
                anchors[f'{key}#0'] = (key,None,None,replies[key][:240])
        urls = {src['path']:src.get('url') for src in json.loads(files['sources.json'])}
        pages = team_report.coverage(reading)
        summary_data = dict(context=files['onecrew-context.md'],handbacks=materials,
                            source_index={k:v[1:] for k,v in anchors.items()},
                            coverage=dict(full=sum(pages.values()),total=len(pages),
                                          incomplete=[p for p,ok in pages.items() if not ok]))
        spec = (files['CLAUDE.md']+'\nTrả JSON {sections:[{text,uses}],unused:{}}. '
                'text dùng Markdown dễ đọc, không in mã lô. uses là các mã nguồn trong source_index hỗ trợ đoạn. '
                'Nếu thiếu dù chỉ một phần, ghi rõ đề xuất tạm cùng số trang đủ và phần chưa đọc hoặc chưa kiểm. '
                'Các đoạn có thể chứa tiêu đề, bảng so sánh, ví dụ màn hình ghi DỮ LIỆU MINH HỌA. '
                'Trả lời đủ các phần mục 8 của kế hoạch và ghi giới hạn, điều cần kiểm chứng trên bản lab. '
                'Nêu cách xem lời giao, trả lời và phần được dùng. Kiểm phần unused: mọi lô chưa được dùng '
                'bởi bất kỳ đoạn nào cần một mục với lý do; không liệt kê các lô đã dùng. '
                'Runner tự nối phụ lục trang và dòng trước khi chốt bản cho reviewer.')
        repair = 0
        while True:
            key = 'synthesis' if not repair else f'synthesis-repair-{repair}'
            with ledger.transaction() as db:
                recorded = db.execute('SELECT operation FROM attempts WHERE task_id=? AND request_key=?',
                                      (task_id,key)).fetchone()
            if recorded:
                # Historic requests retain the exact approved packet, role and prompt on replay.
                old_prompt = store.read_blob(json.loads(recorded[0])['prompt']).decode()
                lead_spec, _, body = old_prompt.partition(team_capacity.DATA)
                lead_input = json.loads(body)
            else:
                lead_spec = spec + (
                    '\nĐây là bước tổng hợp cuối. Dữ kiện công việc hiện tại nằm trong execution_state; '
                    'mục 0 của CLAUDE.md là lịch sử trước phê duyệt, không phải trạng thái hiện tại. '
                    'Viết đề xuất cho chủ việc ngay, dựa trên bàn giao thực tế. Dùng bố cục dễ đọc, '
                    'so sánh ít nhất hai phương án và chọn một, nêu rõ phần nào cần thử trên lab. '
                    'Với unused, dùng mã lô Bxx, không dùng mã nguồn Bxx#i. Được dùng khóa * với '
                    'một lý do chung chính xác cho mọi lô còn lại ngoài báo cáo. Runner sẽ điền '
                    'đúng lý do bạn chọn cho từng lô còn lại. Ví dụ cấu trúc: '
                    '{"sections":[{"text":"...","uses":["B01#1"]}],"unused":{"*":"lý do bằng tiếng Việt"}}.')
                state = dict(stage='Đã duyệt và chạy, đang tổng hợp đề xuất từ các bàn giao',
                             returned=sum(h['key'].startswith('read-') for h in handoffs),
                             batches=len(packet['batches']),complete_pages=sum(pages.values()),
                             total_pages=len(pages))
                lead_input = team_report.fit_source_index(lead_spec, dict(summary_data,execution_state=state),
                                                          team_capacity.window(status['model'])-24000)
            raw = ask(key,'lead',lead_spec,lead_input)
            try:
                lead, citations = team_report.sections(raw,anchors,replies)
                if any(h['key'].startswith('read-') for h in handoffs):
                    from re import search
                    heading = lead['sections'][0]['text'][:560].lower()
                    require(not search(r'(?:trạng thái[\s:#*–—-]*|(?:nghiên cứu|task|bản 2) (?:vẫn |này )?)chưa (?:được )?(?:chạy|thực thi)',heading),
                            'Báo cáo đang dùng trạng thái cũ: xem execution_state và coverage.')
                break
            except ValueError as error:
                budget = ledger.task(task_id)['budget']
                require(budget['limits']['max_calls']-budget['used_calls'] > 1,
                        'Không còn lượt sửa tổng hợp sau khi giữ lượt review: '+str(error))
                repair += 1
                summary_data = dict(summary_data,previous=raw,error=str(error))
        lead['citations'] = citations
        lead['report'] = '\n\n'.join(x['text'] for x in lead['sections'])+'\n\n'+team_report.appendix(
            lead['sections'],anchors,urls,reading,lead['unused'])
        lead['report'] += '\n\n'+team_report.provenance(handoffs,packet['batches'],store.root/'blobs')
    elif multi:
        anchors = {}
        for key,read in reading.items():
            for i,(_,_,quote) in enumerate(read['evidence']):
                anchors[f'{key}#{i+1}'] = (key,quote)
            if not read['evidence']:
                anchors[f'{key}#0'] = (key,replies[key][:240])
        lead = parsed(ask('synthesis','lead',files['CLAUDE.md']+
            '\nTrả JSON {sections:[{text,uses}],unused:{}}. Mỗi text là một đoạn báo cáo bằng tiếng Việt. '
            'uses chỉ gồm các khóa chính xác trong anchors hỗ trợ đoạn đó, kể cả khi phải dùng căn cứ của hai lô để cộng. '
            'Đoạn suy luận ghi rõ. Với lô không dùng ghi mã lô và lý do trong unused. Không in mã lô trong text.',
            dict(context=files['onecrew-context.md'],handbacks=materials,anchors={k:v[1] for k,v in anchors.items()})))
        sections = lead['sections']
        require(isinstance(sections,list) and sections and all(isinstance(x['text'],str) and x['text'].strip()
                and isinstance(x['uses'],list) and all(k in anchors for k in x['uses']) for x in sections),
                'Đoạn báo cáo hoặc liên kết đến nguồn không hợp lệ.')
        lead['report'] = '\n\n'.join(s['text'] for s in sections)
        lead['citations'] = [dict(point=s['text'],batch=anchors[k][0],quote=anchors[k][1]) for s in sections for k in s['uses']]
    else:
        lead = parsed(ask('synthesis', 'lead', files['CLAUDE.md']+lead_format, dict(context=files['onecrew-context.md'],handbacks=materials)))
    report = lead['report']
    require(isinstance(report,str) and report.strip() and isinstance(lead['citations'],list) and lead['citations'],
            'Thiếu báo cáo hoặc liên kết với lời trả.')
    used = set()
    for item in lead['citations']:
        key = item['batch']
        require(key in replies and item['quote'].strip() and (item['quote'] in replies[key] or any(e[2]==item['quote'] for e in reading.get(key,{}).get('evidence',[])))
                and item['point'].strip() and item['point'] in report, 'Không đối chiếu được kết luận với lời trả.')
        used.add(key)
    unused = lead.get('unused', {})
    require(isinstance(unused,dict) and set(unused) == set(replies)-used and all(isinstance(x,str) and x.strip() for x in unused.values()),
            'Thiếu lý do bỏ qua bàn giao.')
    final = store.blob(report.encode())
    reviewer = packet['reviewer']
    if new_report:
        review_data = dict(sha256=final,report=report,handbacks=materials,
                           coverage={k:v['coverage'] for k,v in reading.items()},
                           sources={k:anchors[k][1:] for section in lead['sections'] for k in section['uses']},
                           compared=files['onecrew-context.md'],
                           expected_ranges={b['id']:b['parts'] for b in packet['batches']},
                           source_pages=sorted(packet['sources']),
                           assignments={b['id']:b['role'] for b in packet['batches']})
    else:
        review_data = dict(sha256=final,report=report,citations=lead['citations'],handbacks=materials,reading=reading)
    review = parsed(ask('review',reviewer,instructions(reviewer)+'\nTrả JSON {sha256,verdict,note}; verdict là PASS hoặc BLOCK.',
                        review_data))
    require(review['sha256']==final and review['verdict'] in ('PASS','BLOCK') and isinstance(review['note'],str)
            and review['note'].strip(),'Review không xác định được phán quyết cho bản cuối.')
    outcome = dict(packet=packet['sha'],report=final,review=review,citations=lead['citations'],unused=unused,
                   handoffs=handoffs, reading=reading, partial=any(row[3]!='đủ' for read in reading.values() for row in read['coverage']))
    with ledger.transaction(write=True) as db:
        row = db.execute("UPDATE executions SET status=? WHERE task_id=? AND status='queued' AND cancel_requested=0",
                         ('completed' if review['verdict']=='PASS' and not outcome['partial'] else 'failed',task_id))
        require(row.rowcount == 1, 'Task đã dừng trước khi bàn giao.')
        ledger._event(db,task_id,'team.result',outcome)
    return outcome


def selected_packet(ledger, task_id):
    """Resolve the latest reviewed revision, including a reviewed packet awaiting release."""
    task = ledger.task(task_id, full=True)
    accepted = (task['handoff'].get('owned_execution') or {}).get('contract') or {}
    clauses = list(accepted.get('acceptance') or [])
    reviews = [r for r in task['requests'] if r['question'].get('action',{}).get('type')=='research.assignment_review']
    if reviews:
        params = reviews[-1]['question']['action']['parameters']
        path = 'revisions/v'+str(int(params['plan_revision']))
        raw = research_packet.member(ledger.project,path+'/team-plan.json').read_bytes()
        require(digest(raw)==params['packet_sha256'], 'Hồ sơ tại dự án khác bản đã trình.')
        return path
    prefix = 'Cho OneCrew thực thi bản phân công SHA-256 '
    if not any(c.startswith(prefix) for c in clauses):
        return None
    for path in (ledger.project/'revisions').glob('*/team-plan.json'):
        relative = path.relative_to(ledger.project).as_posix()
        raw = research_packet.member(ledger.project,relative).read_bytes()
        if dispatch_clause(digest(raw)) in clauses:
            return str(path.parent.relative_to(ledger.project))
    raise LedgerError('Không tìm được bản phân công khớp quyền thực thi.')


def start_job(ledger, task_id, directory, foreground=False):
    import subprocess
    import sys
    from pathlib import Path
    packet = research_packet.load(ledger.project,directory)
    with ledger.transaction() as db:
        saved = db.execute("SELECT payload FROM events WHERE task_id=? AND kind='team.result' ORDER BY seq DESC LIMIT 1",(task_id,)).fetchone()
    if saved:
        result = json.loads(saved[0])
        require(result['packet']==packet['sha'], 'Hồ sơ đã đổi.')
        return {'task':task_id,'status':'completed' if result['review']['verdict']=='PASS' and not result.get('partial') else 'blocked',
                'report':Snapshots(ledger.state_root).read_blob(result['report']).decode(),'review':result['review']['note']}
    status = check(ledger,task_id,packet)
    require(not status['blockers'], ' '.join(status['blockers']))
    if foreground:
        return execute(ledger,task_id,directory)
    argv = [sys.executable,'-B','-m','onecrew','--project',str(ledger.project),'--state-root',str(ledger.state_root),
            'engine','team-run',task_id,'--packet',directory]
    log = ledger.state_root/'team-runs'/(task_id+'.log')
    log.parent.mkdir(exist_ok=True)
    with log.open('ab') as writer:
        process = subprocess.Popen(argv,cwd=Path(__file__).resolve().parents[2],stdin=subprocess.DEVNULL,
                                   stdout=writer,stderr=writer,start_new_session=True)
    return {'task':task_id,'status':'submitted','pid':process.pid,'log':str(log)}


def job_output(ledger, task_id, details=False):
    with ledger.transaction() as db:
        ledger._task(db,task_id)
        row = db.execute("SELECT kind,payload FROM events WHERE task_id=? AND kind IN ('team.result','team.stopped') ORDER BY seq DESC LIMIT 1",
                         (task_id,)).fetchone()
    if row and row[0]=='team.result':
        record = json.loads(row[1])
        passed = record['review']['verdict']=='PASS' and not record.get('partial')
        return dict(task=task_id,status='completed' if passed else 'blocked',
                    report=Snapshots(ledger.state_root).read_blob(record['report']).decode(),review=record['review']['note'],
                    **({'evidence':record} if details else {}))
    if row:
        return dict(task=task_id,status='blocked',reason=json.loads(row[1])['reason'])
    return dict(task=task_id,status=ledger.task(task_id)['execution'],message='Chưa có bản cuối.')
