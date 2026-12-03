#!/usr/bin/env python3
"""本机制作日志。仅保存显式传入的脱敏摘要，按适用范围检索用户采纳的经验。"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys


SKILL = Path(__file__).resolve().parents[1]
READ = {'history', 'recall'}
SCHEMA = """CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY, created TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    run TEXT NOT NULL, event TEXT NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL,
    UNIQUE(run, event))"""
PERSONAL = re.compile(r'/Users/|/home/|[A-Z]:\\Users\\|[\w.+-]+@[\w.-]+\.\w+|'
                      r'-----BEGIN [\w ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk-)[\w-]{16,}')


def summary(value):
    value = value.strip()
    if not value or len(value) > 360 or not value.isprintable() or PERSONAL.search(value):
        raise argparse.ArgumentTypeError('请使用单行脱敏摘要，最多 360 字。')
    return value


def identifier(value):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,95}', value):
        raise argparse.ArgumentTypeError('ID 使用小写字母、数字或连字符，最多 96 字。')
    return value


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', type=Path, help='私有目录，默认为 XDG_STATE_HOME/wtt-code-video-studio')
    subs = parser.add_subparsers(dest='kind', required=True)
    for name in ('start', 'record', 'candidate', 'adopt', 'retire', 'history', 'recall'):
        sub = subs.add_parser(name)
        if name != 'recall':
            sub.add_argument('--run', type=identifier, required=name != 'history')
        if name in ('start', 'recall'):
            sub.add_argument('--route', required=True, type=summary)
            sub.add_argument('--series', type=summary)
        if name in ('record', 'candidate'):
            sub.add_argument('--note', type=summary, required=True)
        if name == 'record':
            sub.add_argument('--stage', required=True, type=summary)
            sub.add_argument('--status', required=True, choices=('active', 'waiting', 'blocked', 'delivered'))
            sub.add_argument('--evidence', type=summary)
            sub.add_argument('--event', type=identifier)
            sub.add_argument('--issue', type=identifier, help='阻断交付的问题编号')
            sub.add_argument('--resolution', choices=('open', 'fixed'))
        if name in ('candidate', 'adopt', 'retire'):
            sub.add_argument('--key', type=identifier, required=True)
        if name == 'candidate':
            sub.add_argument('--scope', choices=('series', 'route', 'global'), required=True)
        if name in ('adopt', 'retire'):
            sub.add_argument('--confirmation', type=summary, required=True, help='用户明确采用或撤回的脱敏依据')
        if name == 'recall':
            sub.add_argument('--candidates', action='store_true')
    return parser.parse_args()


def db_path(store):
    base = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state')
    folder = (store or base / 'wtt-code-video-studio').expanduser().resolve()
    if folder.is_relative_to(SKILL) or any((p / '.git').exists() for p in (folder, *folder.parents)):
        raise ValueError('私有日志目录须在 Skill 与 Git 工作区之外。')
    path = folder / 'usage.sqlite3'
    if path.is_symlink():
        raise ValueError('日志文件不能指向软链接。')
    return path


def check_record(db, run, data, retry=False):
    if not data.get('issue') and data['status'] != 'delivered':
        return
    outstanding = set()
    rows = db.execute("SELECT data FROM events WHERE run=? AND kind='record' ORDER BY seq", (run,))
    for (raw,) in rows:
        row = json.loads(raw)
        if row.get('resolution') == 'open':
            outstanding.add(row['issue'])
        elif row.get('resolution') == 'fixed':
            outstanding.discard(row['issue'])
    issue = data.get('issue')
    if issue:
        opening = data['resolution'] == 'open'
        if retry:
            if opening != (issue in outstanding):
                raise ValueError('问题状态在此事件后已改变，请使用新的 --event ID 记录本次处理。')
        elif opening:
            outstanding.add(issue)
        else:
            if issue not in outstanding or not data['evidence']:
                raise ValueError('复验须关联一个未关闭问题，并提供新版证据定位。')
            outstanding.remove(issue)
    if data['status'] == 'delivered' and outstanding:
        raise ValueError('仍有未关闭问题：' + ', '.join(sorted(outstanding)))


def save(db, run, event, kind, data):
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True)
    existing = db.execute('SELECT data FROM events WHERE run=? AND event=?', (run, event)).fetchone()
    if existing and existing[0] != payload:
        raise ValueError('事件 ID 对应的原记录不同，另用新事件 ID 追加修订。')
    if kind == 'record':
        check_record(db, run, data, retry=bool(existing))
    if existing:
        return {'run': run, 'event': event, 'added': False}
    if kind == 'retire':
        rows = db.execute('SELECT run,kind,data FROM events WHERE event IN (?, ?) ORDER BY seq DESC',
                          ('adopt:' + data['key'], 'retire:' + data['key']))
        latest = next(((owner, action) for owner, action, raw in rows
                       if scope_key(json.loads(raw)) == scope_key(data)), None)
        if latest != (run, 'adopt'):
            raise ValueError('只能撤回指定运行当前生效的已采纳经验。')
    db.execute('INSERT INTO events(run,event,kind,data) VALUES(?,?,?,?)', (run, event, kind, payload))
    return {'run': run, 'event': event, 'added': True}


def append(db, args):
    run, kind = args.run, args.kind
    if kind == 'start':
        return save(db, run, 'start', kind, {'route': args.route, 'series': args.series or ''})
    start = db.execute("SELECT data FROM events WHERE run=? AND event='start'", (run,)).fetchone()
    if not start:
        raise ValueError('运行编号不存在，请先 start。')
    context = json.loads(start[0])
    if kind == 'record':
        data = dict(stage=args.stage, status=args.status, note=args.note, evidence=args.evidence or '')
        if bool(args.issue) != bool(args.resolution):
            raise ValueError('--issue 与 --resolution 须一起填写。')
        if args.issue:
            data.update(issue=args.issue, resolution=args.resolution)
        key = args.event or hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    elif kind == 'candidate':
        data = dict(scope=args.scope, key=args.key, note=args.note)
        if args.scope != 'global':
            data['route'] = context['route']
        if args.scope == 'series':
            if not context['series']:
                raise ValueError('此运行没有栏目，不能登记栏目经验。')
            data['series'] = context['series']
        key = args.key
    else:
        candidate = db.execute('SELECT data FROM events WHERE run=? AND event=?',
                               (run, 'candidate:' + args.key)).fetchone()
        if not candidate:
            raise ValueError('找不到此运行中的经验候选。')
        data = dict(json.loads(candidate[0]), confirmation=args.confirmation)
        key = args.key
    return save(db, run, kind + ':' + key, kind, data)


def scope_key(rule):
    return rule['scope'], rule.get('route'), rule.get('series'), rule['key']


def recall(db, args):
    adopted, candidates = {}, {}
    query = "SELECT run,kind,data FROM events WHERE kind IN ('candidate','adopt','retire') ORDER BY seq"
    for run, kind, raw in db.execute(query):
        rule = json.loads(raw)
        if rule.get('route', args.route) != args.route or rule.get('series', args.series) != args.series:
            continue
        identity = scope_key(rule)
        version = (*identity, rule['note'])
        if kind == 'adopt':
            adopted[identity] = dict(rule, run=run)
            candidates.pop(version, None)
        elif kind == 'retire':
            adopted.pop(identity, None)
            candidates.pop(version, None)
        else:
            candidates.setdefault(version, dict(rule, runs=[]))['runs'].append(run)
    result = {'adopted': list(adopted.values())}
    if args.candidates:
        result['candidates'] = [item for version, item in candidates.items()
                                if adopted.get(version[:-1], {}).get('note') != item['note']]
    return result


def execute(args):
    path = db_path(args.store)
    if args.kind in READ:
        if not path.exists():
            if args.kind == 'history':
                return []
            return {'adopted': [], **({'candidates': []} if args.candidates else {})}
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
            if args.kind == 'recall':
                return recall(db, args)
            rows = db.execute('SELECT created,run,event,kind,data FROM events WHERE (? IS NULL OR run=?) '
                              'ORDER BY seq', (args.run, args.run))
            return [dict(created=created, run=run, event=event, kind=kind, **json.loads(data))
                    for created, run, event, kind, data in rows]
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    os.close(fd)
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.execute(SCHEMA)
        db.execute('BEGIN IMMEDIATE')
        return append(db, args)


if __name__ == '__main__':
    try:
        print(json.dumps(execute(arguments()), ensure_ascii=False, indent=2))
    except (OSError, ValueError, sqlite3.Error) as exc:
        sys.exit(f'ERROR: {exc}')
