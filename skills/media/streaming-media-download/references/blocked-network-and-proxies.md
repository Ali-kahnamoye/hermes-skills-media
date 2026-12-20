# Blocked networks, proxies and the Great Firewall of Iran

## Diagnose in one minute

```bash
nslookup www.youtube.com          # 10.10.34.35 in the answer = national DNS sinkhole
curl -o /dev/null -w '%{http_code} %{time_total}\n' --max-time 12 https://www.youtube.com
```

- `000` in ~0.17-0.25s = an RST from a middlebox (SNI/IP filtering). It is not a timeout and not a
  DNS problem: the TCP handshake dies immediately.
- `000` in ~10-12s = no route at all (interface down, dead proxy).

## What does NOT work (do not burn time re-testing)

- **DoH + real IP + `--resolve`**: `https://1.1.1.1/dns-query` answers fine and returns genuine
  addresses, and every one of them is reset by SNI. DNS-side fixes cannot beat SNI filtering.
- **A browser-extension VPN** (Windscribe/Browsec/ZenMate style): it proxies only its own browser.
  Evidence from the unpacked Firefox XPI: `browser.proxy.onRequest` returns `{type:"https", host,
  port}` per request, and sweeping every listening local port for a SOCKS5 greeting or an HTTP
  `CONNECT` to youtube.com finds nothing. There is no socket for another process to use.
  Safe to tell the user plainly: extensions cannot share their tunnel, by design.
- **`Host`/SNI tricks, `youtube-nocookie`, `m.youtube.com`, `youtu.be`**: same reset.

## What works

Any real listener: HTTP CONNECT or SOCKS5.

| Client | Typical port |
|---|---|
| Windscribe desktop, Proxy mode | 4433 / 4443 |
| v2rayN / xray mixed | 10808 / 10809 |
| clash | 7890 (http) / 7891 (socks) |
| sing-box | 2080 / 2081 |

Detection rules that survive real machines:

- Probe with a 0.6-1.0s socket timeout. A full CONNECT to every candidate with a 2.5s timeout makes a
  `/health` endpoint take 20+ seconds; run the scan on a background thread, cache the result ~60s,
  return the last known value immediately.
- Verify, do not guess: `CONNECT www.youtube.com:443` must return `HTTP/1.x 200`, or the SOCKS5
  greeting must return `\x05\x00`. Include `Proxy-Authorization: Basic …` when the URL carries
  `user:pass@`.
- Accept credentials in the URL (`socks5://user:pass@host:port`) and expose a test button: the user
  can paste Windscribe's proxy credentials and find out in one click instead of one failed download.

## Browser-driven fallback (only if the user refuses a system proxy)

Driving Firefox itself (CDP/`-remote-debugging-port`, page-context `fetch` with `Range` POSTed to a
local HTTP endpoint) keeps the transfer inside the extension's tunnel, but it is research-grade: it
needs a deciphering story for signed URLs, only reaches progressive formats in practice, and is far
slower than yt-dlp. Propose it, do not silently ship it.
