"""Summarize Android crash evidence without printing raw messages or personal data."""
import re
import sys
from pathlib import Path

ENTRY = re.compile(r'^\S+\s+\S+\s+(\d+)\s+\d+\s+[VDIWEF]\s+([\w.]+)\s*:\s?(.*)$')
IDENT = r'[A-Za-z_$][A-Za-z0-9_$]*'
EXCEPTION = re.compile(rf'^(?:Caused by:\s+)?((?:{IDENT}\.)*{IDENT}(?:Exception|Error))(?=[:\s]|$)')
METHOD = rf'(?:{IDENT}|<init>|<clinit>)'
LOCATION = rf'(?:{IDENT}(?:\.(?:java|kt))?:\d{{1,6}}|Unknown Source|Native Method)'
FRAME = re.compile(rf'^\s*at ((?:{IDENT}\.)*{IDENT}\.{METHOD})\(({LOCATION})\)\s*$')
FAMILIES = {
    'Unable to instantiate application': 'application instantiation',
    'Unable to create application': 'application initialization',
    'Unable to instantiate activity': 'activity instantiation',
    'Unable to start activity': 'activity startup',
    'Unable to get provider': 'provider initialization',
    'Default FirebaseApp is not initialized': 'Firebase default app not initialized',
}
PROCESS = re.compile(r'^Process: (org\.comunidadtelebots\.dev(?::[\w.]+)?), PID: (\d+)\s*$')
PROVIDER = re.compile(
    rf'^java\.lang\.RuntimeException:\s+Unable to get provider ((?:{IDENT}\.)+{IDENT}):'
)
FATAL = re.compile(r'^FATAL EXCEPTION(?::|$)')
PACKAGE_FIELD = re.compile(r'(?:^|[,\[])\s*org\.comunidadtelebots\.dev(?::[\w.]+)?\s*(?=,|\])')


def report(lines):
    findings = []
    pending = {}
    active = set()
    for line in lines:
        match = ENTRY.match(line)
        if not match:
            continue
        pid, tag, body = match.groups()
        if tag in {'am_crash', 'am_anr'} and PACKAGE_FIELD.search(body):
            findings.append('App event: ' + tag)
        if tag != 'AndroidRuntime':
            continue
        if FATAL.match(body):
            pending[pid] = True
            active.discard(pid)
            continue
        p = PROCESS.match(body)
        if p:
            if pending.pop(pid, False) and p[2] == pid:
                active.add(pid)
                findings.append('App fatal exception')
            else:
                active.discard(pid)
            continue
        if body.startswith('Process:'):
            active.discard(pid)
            pending.pop(pid, None)
            continue
        if pid not in active:
            continue
        m = EXCEPTION.match(body)
        if m:
            findings.append('Exception: ' + m[1])
            if re.match(r'^(?:Caused by:\s+)?java\.lang\.IllegalStateException: The Crashlytics build ID is missing\.', body):
                findings.append('Root cause: Crashlytics build ID missing')
            provider = PROVIDER.match(body)
            if provider:
                findings.append('Provider class: ' + provider[1])
            for signal, label in FAMILIES.items():
                if signal in body:
                    findings.append('Failure phase: ' + label)
        m = FRAME.match(body)
        if m:
            owner = 'App frame' if m[1].startswith(('org.telegram.', 'org.comunidadtelebots.')) else 'Stack frame'
            findings.append(f'{owner}: {m[1]} ({m[2]})')
    findings = list(dict.fromkeys(findings))
    if len(findings) > 25:
        signals = [item for item in findings if not item.startswith(('Stack frame:', 'App frame:'))]
        owned = [item for item in findings if item.startswith('App frame:')]
        external = [item for item in findings if item.startswith('Stack frame:')]
        findings = (signals + owned + external)[:25]
    return findings


if __name__ == '__main__':
    records = report(Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace').splitlines())
    if records:
        print('\n'.join(records))
        raise SystemExit(10)
    print('No correlated app crash or ANR in the captured buffers.')
