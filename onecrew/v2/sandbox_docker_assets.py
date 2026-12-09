"""Assets of the Docker sandbox backend, kept as string constants (no data folder, so the wheel needs no package-data).

Holds the lead image Dockerfile, the proxy image Dockerfile, the allow-list proxy code and a POSIX sh script that builds both images
on the server. The texts are adapted from the accepted THUSBX measurement; they name no machine and no path of any machine.
This module only provides text. It never runs docker or ssh."""
import base64
import hashlib

PROXY_PATH = '/opt/onecrew/proxy.py'   # where proxy.py lives inside the proxy image
PROXY_PORT = 3128
PROXY_READY = 'READY'                  # proxy.py prints a line starting with this word once it listens
LEAD_USER_HOME = '/tmp'

_BASE = 'ubuntu:24.04@sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b'

# Non-root user: ids are build arguments, 0 is refused, the user gets a passwd/group line with home /tmp.
_USER_LAYER = r'''ARG UID
ARG GID
RUN test "${UID:-0}" -gt 0 && test "${GID:-0}" -gt 0 && \
    echo "lead:x:${UID}:${GID}:onecrew lead:/tmp:/bin/sh" >> /etc/passwd && echo "lead:x:${GID}:" >> /etc/group
'''

# /work owned by the build UID:GID, made as root before USER (WORKDIR alone gives root:root under the legacy builder). A fresh named
# volume first mounted at /work (the -files container's create) takes this folder's owner and mode (docker's copy-up), so the lead can
# write its working folder; docker cp never sets the owner of the folder it copies into (its tar "." entry is skipped).
WORK_LAYER = 'RUN mkdir -p /work && chown "${UID}:${GID}" /work && chmod 0755 /work\n'

LEAD_DOCKERFILE ='# Lead image: pinned Claude Code, node, git, python3, curl. Runs as a non-root user given at build time.\nFROM ' + _BASE + r'''
LABEL onecrew.sbx.image=lead
ARG NODE_VER=v22.23.5
ARG CLAUDE_VER=2.1.333
RUN set -eux; export DEBIAN_FRONTEND=noninteractive; \
    apt-get update; apt-get install -y --no-install-recommends ca-certificates curl git python3 xz-utils; \
    mkdir -p /opt/onecrew-download; cd /opt/onecrew-download; \
    curl -fsSLO "https://nodejs.org/dist/${NODE_VER}/node-${NODE_VER}-linux-x64.tar.xz"; \
    curl -fsSL "https://nodejs.org/dist/${NODE_VER}/SHASUMS256.txt" | grep " node-${NODE_VER}-linux-x64.tar.xz\$" | sha256sum -c -; \
    tar -xJf "node-${NODE_VER}-linux-x64.tar.xz" -C /usr/local --strip-components=1 --exclude='*/CHANGELOG.md' --exclude='*/README.md'; \
    npm install -g --no-fund --no-audit "@anthropic-ai/claude-code@${CLAUDE_VER}"; \
    git config --system safe.directory '*'; \
    node --version; claude --version; git --version; python3 --version; curl --version | head -1
''' + _USER_LAYER + WORK_LAYER + r'''USER ${UID}:${GID}
ENV DISABLE_AUTOUPDATER=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 HOME=/tmp
WORKDIR /work
'''

PROXY_PY = r'''# Allow-list CONNECT proxy. Python standard library only.
# usage: python3 -u proxy.py <port> <host> [<host> ...]
# Accepts only `CONNECT host:443` where host is EXACTLY one of the hosts on the command line (no wildcard, no suffix match).
# Everything else, plain HTTP included, gets 403. An allowed name that resolves to a non-global address is refused, and the tunnel
# goes to the address that was checked, not to a second lookup.
# Log lines: READY <port> allow: <hosts> | <time> ALLOW host:port | <time> DENY <what> | <time> ERROR host:port <Name> | <time> CLOSE host:port <up> <down>
import asyncio
import ipaddress
import re
import socket
import sys
import time

ALLOW = set()
NAME = re.compile(r'^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$')
FORBIDDEN = b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'


def say(*words):
    print(time.strftime('%H:%M:%S'), *words, flush=True)


async def refuse(writer, *what):
    say('DENY', *what)
    writer.write(FORBIDDEN)
    await writer.drain()
    writer.close()


async def pipe(reader, writer, count):
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            count[0] += len(data)
            writer.write(data)
            await writer.drain()
    except (ConnectionError, asyncio.CancelledError, OSError):
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def handle(reader, writer):
    try:
        head = await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'), 30)
    except Exception:
        writer.close()
        return
    first = head.split(b'\r\n', 1)[0].decode('latin-1', 'replace')
    parts = first.split()
    if len(parts) != 3 or parts[0].upper() != 'CONNECT':
        await refuse(writer, first[:200])
        return
    target = parts[1]
    host, _, port = target.rpartition(':')
    host = host.strip('[]').lower().rstrip('.')
    if host not in ALLOW or port != '443':
        await refuse(writer, target[:200])
        return
    try:
        infos = await asyncio.wait_for(asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM), 15)
        addrs = [i[4][0] for i in infos]
        inner = [a for a in addrs if not ipaddress.ip_address(a.split('%')[0]).is_global]
        if inner or not addrs:
            await refuse(writer, target, 'non-global address', ' '.join(inner)[:120])
            return
        last = None
        for addr in dict.fromkeys(addrs):      # every checked address in turn (an IPv6 one may not route on the server)
            try:
                up_r, up_w = await asyncio.wait_for(asyncio.open_connection(addr, 443), 20)
                break
            except Exception as e:
                last = e
        else:
            raise last
    except Exception as e:
        say('ERROR', target, type(e).__name__)
        writer.write(b'HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
        await writer.drain()
        writer.close()
        return
    say('ALLOW', target)
    writer.write(b'HTTP/1.1 200 Connection established\r\n\r\n')
    await writer.drain()
    up, down = [0], [0]
    await asyncio.gather(pipe(reader, up_w, up), pipe(up_r, writer, down))
    say('CLOSE', target, up[0], down[0])


async def main():
    args = sys.argv[1:]
    if len(args) < 2 or not args[0].isdigit():
        raise SystemExit('usage: proxy.py <port> <host> [<host> ...]')
    for h in args[1:]:
        if h != h.lower() or any(c in h for c in '*/:') or any(c.isspace() for c in h) or not NAME.match(h):
            raise SystemExit('invalid host (exact lowercase DNS name required): ' + repr(h))
        ALLOW.add(h)
    port = int(args[0])
    server = await asyncio.start_server(handle, '0.0.0.0', port)
    print('READY', port, 'allow:', ' '.join(sorted(ALLOW)), flush=True)
    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    asyncio.run(main())
'''

# proxy.py goes INSIDE the proxy Dockerfile (base64 text, checked by its sha256), so the image needs no build context: the build script
# feeds each Dockerfile to `docker build -` on stdin and writes no file and no folder on the server (nothing to remove by path).
_PROXY_B64 = base64.b64encode(PROXY_PY.encode('utf-8')).decode('ascii')
_PROXY_SHA = hashlib.sha256(PROXY_PY.encode('utf-8')).hexdigest()

PROXY_DOCKERFILE = ('# Proxy image: python3 and the allow-list proxy only. Runs as a non-root user given at build time.\nFROM ' + _BASE + r'''
LABEL onecrew.sbx.image=proxy
RUN set -eux; export DEBIAN_FRONTEND=noninteractive; \
    apt-get update; apt-get install -y --no-install-recommends python3 ca-certificates
RUN set -eu; mkdir -p /opt/onecrew; \
    echo ''' + "'" + _PROXY_B64 + "'" + r''' | base64 -d > ''' + PROXY_PATH + r'''; \
    echo "''' + _PROXY_SHA + '  ' + PROXY_PATH + r'''" | sha256sum -c -; chmod 0644 ''' + PROXY_PATH + r'''; \
    python3 -c "import ast,sys; ast.parse(open(sys.argv[1]).read())" ''' + PROXY_PATH + '\n' + _USER_LAYER + r'''USER ${UID}:${GID}
''')

_EOF = 'ONECREW_EOF'
if any(_EOF in _text for _text in (LEAD_DOCKERFILE, PROXY_DOCKERFILE, PROXY_PY)):
    raise ValueError('an asset text contains the heredoc delimiter')

_HEAD = r'''#!/bin/sh
# Builds the OneCrew sandbox images (lead and proxy) as the current docker-group user. Usage: sh -s [min_free_GiB] (default 20).
# Each Dockerfile reaches `docker build -` on stdin (no build context): the script writes no file or folder, so it removes nothing.
# Prints two lines: lead_image_id <id> and proxy_image_id <id>.
set -eu
if [ "$(id -u)" = 0 ]; then echo "refusing to run as root" >&2; exit 1; fi
floor="${1:-20}"
case "$floor" in ''|*[!0-9]*) echo "floor must be a whole number of GiB" >&2; exit 1;; esac
avail="$(df -B1 --output=avail "$HOME" | tail -n 1 | tr -d ' ')"
case "$avail" in ''|*[!0-9]*) echo "cannot read free space of HOME" >&2; exit 1;; esac
if [ "$avail" -lt $((floor * 1073741824)) ]; then echo "stop: less than $floor GiB free in HOME" >&2; exit 1; fi
build_one() {
  built="$(docker build --label onecrew.sbx.image="$1" --build-arg UID="$(id -u)" --build-arg GID="$(id -g)" -q -)"
  id="$(docker image inspect --format '{{.Id}}' "$built")"
  case "$id" in sha256:*) ;; *) echo "unexpected image id for $1" >&2; exit 1;; esac
  rest="${id#sha256:}"
  case "$rest" in *[!0-9a-f]*) echo "unexpected image id for $1" >&2; exit 1;; esac
  [ "${#rest}" = 64 ] || { echo "unexpected image id length for $1" >&2; exit 1; }
  RESULT="$id"
}
'''

_TAIL = r'''echo "lead_image_id $lead_id"
echo "proxy_image_id $proxy_id"
'''


def _build(name, dockerfile):
    """One build: the Dockerfile is the heredoc on the stdin of build_one (docker build -), never a file."""
    return "build_one %s <<'%s'\n%s%s\n%s_id=\"$RESULT\"\n" % (name, _EOF, dockerfile, _EOF, name)


def build_script() -> str:
    """The sh script that builds both images on the server; text only. It writes no file, so it removes nothing."""
    return _HEAD + _build('lead', LEAD_DOCKERFILE) + _build('proxy', PROXY_DOCKERFILE) + _TAIL
